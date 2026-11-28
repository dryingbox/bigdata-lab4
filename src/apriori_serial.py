#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""非并行（单机）Apriori 频繁项集挖掘。

输入：每行 "交易号<TAB>商品1 商品2 ..."（商品名小写、空格分隔）。
算法：经典 Apriori
  1) 扫描数据集统计 1 项集支持度，保留 >= minSupport 的频繁项集；
  2) 由 k-1 频繁项集两两做前缀连接生成 k 项候选，并利用向下闭包性质剪枝
     （候选的任意 k-1 子集必须频繁，否则直接丢弃）；
  3) 对每个候选扫描一遍数据集统计支持度，保留频繁项集；
  4) 重复直到没有新频繁项集或达到 maxK。

输出：每行 "商品1,商品2<TAB>支持度计数"，按项集大小、再按字典序排序。
支持度使用整数计数，保证与并行版结果可以逐字节比对。

用法：python3 src/apriori_serial.py <输入文件> <minSupport> <输出文件> [maxK]
"""
import itertools
import sys
import time


def load_transactions(path):
    transactions = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split("\t")
            items = parts[1].split() if len(parts) > 1 else []
            if items:
                transactions.append(frozenset(items))
    return transactions


def frequent_1(transactions, min_support):
    counts = {}
    for t in transactions:
        for item in t:
            counts[item] = counts.get(item, 0) + 1
    return {frozenset([item]): c for item, c in counts.items() if c >= min_support}


def candidates_from(prev_frequent, k):
    """前缀连接 + 子集剪枝，生成 k 项候选（frozenset 的集合）。"""
    items = sorted(frozenset().union(*prev_frequent)) if prev_frequent else []
    prev_sets = {frozenset(s) for s in prev_frequent}
    joined = set()
    prev = sorted(prev_frequent, key=lambda s: tuple(sorted(s)))
    for i in range(len(prev)):
        for j in range(i + 1, len(prev)):
            a, b = tuple(sorted(prev[i])), tuple(sorted(prev[j]))
            if a[: k - 2] != b[: k - 2]:
                continue
            joined.add(frozenset(a) | frozenset(b))

    candidates = set()
    for cand in joined:
        # 向下闭包剪枝：所有 k-1 子集都必须频繁
        if all(frozenset(sub) in prev_sets
               for sub in itertools.combinations(sorted(cand), k - 1)):
            candidates.add(cand)
    return candidates


def main():
    if len(sys.argv) < 4:
        print("用法: apriori_serial.py <输入文件> <minSupport> <输出文件> [maxK]")
        sys.exit(1)
    input_path, min_support, output_path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    max_k = int(sys.argv[4]) if len(sys.argv) > 4 else 6

    start = time.time()
    transactions = load_transactions(input_path)
    if not transactions:
        print("错误：输入文件为空或格式不正确", file=sys.stderr)
        sys.exit(2)
    n = len(transactions)
    if not 0 < min_support <= n:
        print("错误：minSupport 必须在 1..%d 之间" % n, file=sys.stderr)
        sys.exit(2)

    all_frequent = {}
    current = frequent_1(transactions, min_support)
    k = 1
    while current and k <= max_k:
        for itemset, count in current.items():
            all_frequent[itemset] = count
        print("[serial] k=%d 频繁项集 %d 个" % (k, len(current)), file=sys.stderr)
        if k == max_k:
            break
        candidates = candidates_from(set(current), k + 1)
        if not candidates:
            break
        counts = {c: 0 for c in candidates}
        for t in transactions:
            for c in candidates:
                if c <= t:
                    counts[c] += 1
        current = {c: n for c, n in counts.items() if n >= min_support}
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
    print("[serial] 交易数=%d 最小支持度=%d 频繁项集总数=%d 最大项集大小=%d 耗时=%.2fs"
          % (n, min_support, len(lines), max((s for s, _, _ in lines), default=0), elapsed),
          file=sys.stderr)


if __name__ == "__main__":
    main()
