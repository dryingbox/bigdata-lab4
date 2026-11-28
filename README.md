# 大数据管理与分析 实验四：并行化数据挖掘算法设计

本仓库实现**频繁项集挖掘（Apriori）**的非并行版与并行版，并验证两种实现的结果完全一致：

* **非并行版**：`src/apriori_serial.py`，纯 Python 单进程，在单机上运行；
* **并行版**：`src/apriori_spark.py`，PySpark RDD 实现，在 Hadoop YARN 伪分布式环境上运行；
* **数据集**：自行生成的购物篮数据集（30 个商品、10000 条交易、平均 8.23 件/单、固定随机种子）；
* 两种实现输出的频繁项集（项集 + 整数支持度）**逐字节完全一致**。

## 目录结构

```
lab4/
├── data/transactions.txt        # 数据集：每行 "交易号<TAB>商品1 商品2 ..."
├── src/
│   ├── apriori_serial.py        # 非并行版：候选生成 + 逐候选扫描计数
│   └── apriori_spark.py         # 并行版：RDD 分区并行计数，广播候选集
├── tools/
│   ├── gen_dataset.py           # 数据集生成器（固定种子 20241128，幂等）
│   ├── compare.py               # 两份结果的逐行/逐字节比对
│   └── rules.py                 # 由频繁项集提取关联规则（信息提取）
├── scripts/
│   ├── run_serial.sh            # 运行非并行版
│   └── run_spark.sh             # 运行并行版（默认 yarn，可选 local[2]）
├── output/
│   ├── serial-result.txt        # 非并行版结果（2171 个频繁项集）
│   ├── spark-result.txt         # 并行版结果（与上面逐字节相同）
│   └── rules.txt                # 关联规则（minConf=0.6，共 4060 条）
├── README.md
└── .gitignore
```

## 运行环境

| 组件 | 版本 |
| --- | --- |
| 操作系统 | Ubuntu 22.04.5 LTS（VirtualBox，6 vCPU / 3.8 GiB 内存 / 63 GB 磁盘） |
| JDK | OpenJDK 1.8.0_504 |
| Hadoop | 3.3.6，伪分布式（HDFS + YARN，`hdfs://localhost:9000`） |
| Spark | 3.3.2（Scala 2.12.15，PySpark） |
| Python | 3.10.12 |

环境变量已写入 `/etc/profile.d/bigdata.sh`，脚本内部会自动 `source`。

## 复现步骤

```bash
# 0) 启动 Hadoop（HDFS + YARN）
start-dfs.sh && start-yarn.sh
yarn node -list          # 确认有 1 个 RUNNING 节点

# 1) 生成数据集（固定种子，生成结果已提交）
python3 tools/gen_dataset.py data/transactions.txt 10000

# 2) 非并行版（单机）
bash scripts/run_serial.sh 300          # 输出 output/serial-result.txt

# 3) 并行版（Spark on YARN；脚本会先把数据上传到 HDFS /lab4/input/）
bash scripts/run_spark.sh yarn 300      # 输出 output/spark-result.txt

# 4) 一致性验证
python3 tools/compare.py output/serial-result.txt output/spark-result.txt

# 5) 提取关联规则
python3 tools/rules.py output/spark-result.txt output/rules.txt 0.6
```

## 算法与参数

* 最小支持度 `minSupport=300`（绝对计数，即 3%），最大项集长度 `maxK=8`（实际在 k=6 自然终止）；
* Apriori：统计 1 项集 → 由 k-1 频繁项集前缀连接生成候选 → 用"任意 k-1 子集必须频繁"剪枝 → 重新计数 → 迭代；
* 并行版：数据按 HDFS 分块分区，driver 生成候选并 `broadcast`，executor 用 `itertools.combinations` 枚举每条交易包含的 k 元子集并与候选集求交，`reduceByKey` 做**整数**求和，过滤后汇总；
* 输出按（项集大小、字典序）排序，支持度为整数计数，保证两版结果逐字节可比。

## 结果

**频繁项集数量（minSupport=300）**

| 项集大小 k | 1 | 2 | 3 | 4 | 5 | 6 | 合计 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 频繁项集数 | 30 | 336 | 810 | 718 | 252 | 25 | **2171** |

**正确性验证**

* 非并行版与并行版输出 `2171` 行，逐行相同、文件逐字节相同（`tools/compare.py` 退出码 0）；
* 并行版连续运行两次，结果文件 SHA-256 相同（`f1a29976ca34ccbc02aa6c643a2ee0cd8d6afafef92bfa19c8afae08fddc2df1`）；
* 另取 `minSupport=500` 复核：两版均得到 901 个频繁项集，同样逐字节一致。

**耗时（同一台虚拟机，3.8 GiB 内存）**

| 运行方式 | minSupport=300 | minSupport=500 |
| --- | --- | --- |
| 非并行版（单机 Python） | 约 9 s（首次冷启动约 15 s） | 约 1.1 s |
| 并行版 Spark on YARN | 约 7.9 s | 约 7.0 s |
| 并行版 Spark local[2]（对照） | 约 4.4 s | — |

> Spark 耗时包含 SparkContext 启动（约 4~5 s）与 YARN 容器申请。数据规模较小时并行固定开销占比高，
> 因此并行版并不比单机版更快；这正说明并行化收益取决于数据规模与计算量（详见报告分析）。

**信息提取示例（关联规则，minConf=0.6）**

| 规则 | 置信度 | 支持度 |
| --- | --- | --- |
| bread, milk ⇒ eggs | 0.9180 | 5127 |
| milk ⇒ bread | 0.8410 | 5585 |
| bread ⇒ milk | 0.6757 | 5585 |
| coffee, milk ⇒ butter | 0.7806 | 861 |
| chicken, tomato ⇒ onion | 0.6971 | 389 |

数据集中预埋的关联（bread+milk→eggs、coffee→butter、chicken+tomato→onion）都被挖掘出来，
说明算法能从购物篮数据中提取可解释的关联信息。

## 一致性保证

并行计算的求和对象是**整数支持度计数**，加法满足交换律与结合律，分区与合并顺序不影响结果；
输出统一在 driver 端按（项集大小、字典序）排序。因此并行版与单机版的输出文件逐字节相同。
