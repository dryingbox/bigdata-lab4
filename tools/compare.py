#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""比较并行版与非并行版的频繁项集挖掘结果。

要求：两份结果逐行完全一致（商品集合、支持度计数、排序都相同）。
用法：python3 tools/compare.py <文件A> <文件B>
退出码：0 一致；1 不一致。
"""
import sys


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line:
                rows.append(line)
    return rows


def main():
    if len(sys.argv) != 3:
        print("用法: compare.py <文件A> <文件B>", file=sys.stderr)
        sys.exit(2)
    a, b = sys.argv[1], sys.argv[2]
    rows_a, rows_b = load(a), load(b)
    print("A = %s（%d 行）" % (a, len(rows_a)))
    print("B = %s（%d 行）" % (b, len(rows_b)))

    if rows_a == rows_b:
        print("结果完全一致：%d 行逐行相同（含顺序）" % len(rows_a))
        with open(a, "rb") as f1, open(b, "rb") as f2:
            same_bytes = f1.read() == f2.read()
        print("文件逐字节相同：%s" % ("是" if same_bytes else "否"))
        sys.exit(0)

    set_a, set_b = set(rows_a), set(rows_b)
    only_a = sorted(set_a - set_b)
    only_b = sorted(set_b - set_a)
    print("仅 A 有的行: %s" % (only_a[:5] or "无"))
    print("仅 B 有的行: %s" % (only_b[:5] or "无"))
    common_a = [r for r in rows_a if r in set_b]
    common_b = [r for r in rows_b if r in set_a]
    order_issue = common_a != common_b
    print("共同行的顺序是否一致: %s" % ("否" if order_issue else "是"))
    sys.exit(1)


if __name__ == "__main__":
    main()
