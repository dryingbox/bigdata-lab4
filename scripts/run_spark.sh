#!/usr/bin/env bash
# 运行并行版 Apriori（Spark）
#   bash scripts/run_spark.sh              # 默认 --master yarn（伪分布式）
#   bash scripts/run_spark.sh local[2]     # 本地模式对照
#   bash scripts/run_spark.sh yarn 150     # 指定 minSupport
set -euo pipefail
. /etc/profile.d/bigdata.sh
cd "$(dirname "$0")/.."
mkdir -p output
MODE="${1:-yarn}"
MINSUP="${2:-300}"
OUT="${3:-output/spark-result.txt}"
if [[ "${MODE}" == yarn* ]]; then
    hdfs dfs -mkdir -p /lab4/input
    hdfs dfs -put -f data/transactions.txt /lab4/input/transactions.txt
    INPUT="/lab4/input/transactions.txt"
    spark-submit --master yarn --deploy-mode client \
        --driver-memory 512m --executor-memory 512m --executor-cores 1 \
        --conf spark.executor.memoryOverhead=256m \
        src/apriori_spark.py "${INPUT}" "${MINSUP}" "${OUT}" 8
else
    INPUT="file://$(pwd)/data/transactions.txt"
    spark-submit --master "${MODE}" \
        src/apriori_spark.py "${INPUT}" "${MINSUP}" "${OUT}" 8
fi
