#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""并行 Apriori 频繁项集挖掘（PySpark RDD 实现，运行在 Hadoop YARN 伪分布式环境）。

并行思路：
  * 数据集被切分为多个分区，每个分区在独立 executor 上处理；
  * 第 1 轮：每条交易把它的商品映射为 (商品,1)，reduceByKey 汇总得到支持度；
  * 第 k 轮：driver 端用与单机版相同的规则生成候选并广播（broadcast）到所有
    executor；每条交易用 itertools.combinations 枚举自己包含的 k 元子集，
    只把"命中候选集"的子集映射为 (子集,1)，reduceByKey 做整数求和，过滤后
    得到本轮频繁项集；
  * 没有新的频繁项集或达到 maxK 时停止，driver 端汇总、排序、写出结果。

支持度是整数计数，输出又按确定规则排序，因此与单机版结果逐字节一致。

输入与输出同 apriori_serial.py：
  输入：每行 "交易号<TAB>商品1 商品2 ..."
  输出：每行 "商品1,商品2<TAB>支持度计数"

用法：
  spark-submit --master yarn src/apriori_spark.py <输入路径> <minSupport> <输出文件> [maxK]
"""
import itertools
import sys
import time
from operator import add

from pyspark import SparkContext

MAX_CANDIDATES = 200000   # 候选过多时直接报错，避免 driver/executor 内存耗尽


def parse(line):
    line = line.strip()
    if not line:
        return None
    parts = line.split("\t")
    items = parts[1].split() if len(parts) > 1 else []
    if not items:
        return None
    return tuple(sorted(set(items)))


def candidates_from(prev_frequent, k):
    """由 k-1 频繁项集生成 k 项候选（前缀连接 + 向下闭包剪枝），返回 set[tuple]。"""
    prev = [tuple(sorted(s)) for s in prev_frequent]
    prev_set = set(prev)
    joined = set()
    prev.sort()
    for i in range(len(prev)):
        for j in range(i + 1, len(prev)):
            a, b = prev[i], prev[j]
            if a[: k - 2] != b[: k - 2]:
                continue
            joined.add(tuple(sorted(set(a) | set(b))))
    candidates = set()
    for cand in joined:
        if all(tuple(sorted(sub)) in prev_set
               for sub in itertools.combinations(cand, k - 1)):
            candidates.add(cand)
    return candidates


def main():
    if len(sys.argv) < 4:
        print("用法: apriori_spark.py <输入路径> <minSupport> <输出文件> [maxK]", file=sys.stderr)
        sys.exit(1)
    input_path, min_support, output_path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    max_k = int(sys.argv[4]) if len(sys.argv) > 4 else 6

    sc = SparkContext(appName="Apriori-Spark")
    start = time.time()

    transactions = (sc.textFile(input_path)
                    .map(parse)
                    .filter(lambda x: x is not None)
                    .cache())
    n = transactions.count()
    if n == 0:
        print("错误：输入为空", file=sys.stderr)
        sys.exit(2)
    if not 0 < min_support <= n:
        print("错误：minSupport 必须在 1..%d 之间" % n, file=sys.stderr)
        sys.exit(2)

    def explode(transaction, cand_set, k):
        # 交易侧枚举 k 元子集，只保留候选集合中的项集
        out = []
        for comb in itertools.combinations(transaction, k):
            if comb in cand_set:
                out.append((comb, 1))
        return out

    all_frequent = {}
    k = 1
    while k <= max_k:
        if k == 1:
            pairs = transactions.flatMap(lambda t: [((item,), 1) for item in t])
        else:
            cand = candidates_from([s for s in all_frequent if len(s) == k - 1], k)
            if not cand:
                break
            if len(cand) > MAX_CANDIDATES:
                print("错误：第 %d 轮候选数 %d 超过上限 %d" % (k, len(cand), MAX_CANDIDATES),
                      file=sys.stderr)
                sys.exit(3)
            cand_set = sc.broadcast(cand)
            pairs = transactions.flatMap(lambda t: explode(t, cand_set.value, k))

        frequent = (pairs.reduceByKey(add)
                    .filter(lambda kv: kv[1] >= min_support)
                    .collect())
        if not frequent:
            break
        for itemset, count in frequent:
            all_frequent[itemset] = count
        print("[spark] k=%d 频繁项集 %d 个" % (k, len(frequent)), file=sys.stderr)
        k += 1

    lines = []
    for itemset, count in all_frequent.items():
        key = tuple(sorted(itemset))
        lines.append((len(key), key, count))
    lines.sort(key=lambda x: (x[0], x[1]))
    with open(output_path, "w", encoding="utf-8") as f:
        for size, key, count in lines:
            f.write("%s\t%d\n" % (",".join(key), count))

    elapsed = time.time() - start
    print("[spark] 交易数=%d 最小支持度=%d 频繁项集总数=%d 最大项集大小=%d 耗时=%.2fs"
          % (n, min_support, len(lines), max((s for s, _, _ in lines), default=0), elapsed),
          file=sys.stderr)
    sc.stop()


if __name__ == "__main__":
    main()
