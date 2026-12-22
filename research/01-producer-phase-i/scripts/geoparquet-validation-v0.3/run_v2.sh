#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${REPO:?Set REPO to patched checkout}"
python3 validate_v2.py --repo "$REPO" --duckdb "${DUCKDB:-duckdb}" --input "${INPUT:-data-uy/input.parquet}" --out "${OUT:-results-uy-v2}" --memory "${MEMORY:-8GB}"
