#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${FILES:?Set FILES}" "${QUERIES:?Set QUERIES}"
python3 benchmark_v8.py --files "$FILES" --queries "$QUERIES" --out "${OUT:-results-v8}" --duckdb "${DUCKDB:-duckdb}" --memory "${MEMORY:-48GB}" --threads "${THREADS:-8}" --mode "${MODE:-quick}" --repeats "${REPEATS:-5}" --delays "${DELAYS:-0,30,80}" --rates "${RATES:-100,500,1000}"
