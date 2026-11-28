#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成合成的购物篮（market-basket）数据集，用于实验四的频繁项集挖掘。

数据特点（保证可复现）：
  * 固定随机种子 20241128，同一命令每次生成的文件逐字节相同；
  * 30 个商品，商品总体服从 Zipf 分布（少量商品高频、多数商品低频）；
  * 每条交易 4~12 件商品；
  * 内置若干"埋点"关联规则（如买 bread+milk 的人大概率也买 eggs），
    使频繁项集/关联规则挖掘能提取出可解释的信息。

用法：python3 tools/gen_dataset.py [输出文件] [交易数]
默认输出 data/transactions.txt，交易数 10000。
"""
import random
import sys

ITEMS = [
    "bread", "milk", "eggs", "butter", "cheese", "yogurt", "apple", "banana",
    "orange", "grape", "tomato", "potato", "onion", "carrot", "chicken", "beef",
    "fish", "rice", "pasta", "noodle", "coffee", "tea", "juice", "water", "cola",
    "chips", "cookie", "chocolate", "beer", "pizza",
]

# (前提商品集合, 结论商品集合, 触发概率)
PLANTED_RULES = [
    (("bread", "milk"), ("eggs",), 0.80),
    (("beer", "chips"), ("cola",), 0.70),
    (("chicken", "tomato"), ("onion",), 0.65),
    (("coffee", "bread"), ("butter",), 0.60),
    (("pizza", "beer"), ("cheese",), 0.55),
]

SEED = 20241128


def weighted_sample(rng, items, weights, k):
    """按权重不放回抽取 k 个商品（k 不超过 len(items)）。"""
    pool = list(zip(items, weights))
    chosen = []
    while pool and len(chosen) < k:
        total = sum(w for _, w in pool)
        r = rng.random() * total
        acc = 0.0
        for idx, (item, w) in enumerate(pool):
            acc += w
            if r <= acc:
                chosen.append(item)
                pool.pop(idx)
                break
    return chosen


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "data/transactions.txt"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 10000
    rng = random.Random(SEED)
    weights = [1.0 / (rank + 1) ** 0.8 for rank in range(len(ITEMS))]

    with open(out, "w", encoding="utf-8") as f:
        for tid in range(1, n + 1):
            size = rng.randint(4, 12)
            basket = set(weighted_sample(rng, ITEMS, weights, size))
            for premise, conclusion, prob in PLANTED_RULES:
                if set(premise) <= basket and rng.random() < prob:
                    basket.update(conclusion)
            f.write("t%06d\t%s\n" % (tid, " ".join(sorted(basket))))
    print("已生成 %s：%d 条交易，%d 个商品，种子 %d" % (out, n, len(ITEMS), SEED))


if __name__ == "__main__":
    main()
