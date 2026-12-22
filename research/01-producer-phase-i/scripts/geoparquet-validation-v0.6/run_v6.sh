#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${FILES:?Set FILES to NVMe directory}"
: "${QUERIES:?Set QUERIES to v5 report.json}"
python3 benchmark_duckdb.py --files "$FILES" --queries "$QUERIES" --out "${OUT:-results-ar-v6}" --duckdb "${DUCKDB:-duckdb}" --mode "${MODE:-quick}" --memory "${MEMORY:-48GB}" --threads "${THREADS:-8}" --repeats "${REPEATS:-2}"
