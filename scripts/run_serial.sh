#!/usr/bin/env bash
# 运行非并行版 Apriori
#   bash scripts/run_serial.sh [minSupport] [输出文件]
set -euo pipefail
. /etc/profile.d/bigdata.sh
cd "$(dirname "$0")/.."
mkdir -p output
MINSUP="${1:-300}"
OUT="${2:-output/serial-result.txt}"
python3 src/apriori_serial.py data/transactions.txt "${MINSUP}" "${OUT}" 8
