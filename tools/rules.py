#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从频繁项集结果中提取关联规则（信息提取环节）。

规则 A => B 的置信度 = support(A∪B) / support(A)，其中 A∪B 与 A 都必须是
频繁项集（结果文件里已包含支持度）。

用法：python3 tools/rules.py <频繁项集结果文件> <输出文件> [minConf]
输出：每行 "前件 => 后件<TAB>置信度<TAB>支持度"，按置信度降序。
"""
import itertools
import sys


def load(path):
    support = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            items, count = line.split("\t")
            support[frozenset(items.split(","))] = int(count)
    return support


def main():
    if len(sys.argv) < 3:
        print("用法: rules.py <频繁项集结果文件> <输出文件> [minConf]", file=sys.stderr)
        sys.exit(1)
    src, dst = sys.argv[1], sys.argv[2]
    min_conf = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6

    support = load(src)
    rules = []
    for itemset, count in support.items():
        if len(itemset) < 2:
            continue
        for size in range(1, len(itemset)):
            for left in itertools.combinations(sorted(itemset), size):
                a = frozenset(left)
                b = itemset - a
                if a not in support:
                    continue
                conf = count / support[a]
                if conf < min_conf:
                    continue
                rules.append((conf, count, ",".join(sorted(a)), ",".join(sorted(b))))
    rules.sort(key=lambda r: (-r[0], -r[1], r[2], r[3]))
    with open(dst, "w", encoding="utf-8") as f:
        for conf, count, a, b in rules:
            f.write("%s => %s\t%.4f\t%d\n" % (a, b, conf, count))
    print("从 %s 提取到 %d 条关联规则（minConf=%.2f），已写入 %s"
          % (src, len(rules), min_conf, dst), file=sys.stderr)


if __name__ == "__main__":
    main()
