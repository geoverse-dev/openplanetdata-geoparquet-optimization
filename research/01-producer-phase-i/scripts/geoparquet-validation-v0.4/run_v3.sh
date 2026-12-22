#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${REPO:?Set REPO to patched checkout}"
python3 validate_v3.py --repo "$REPO" --duckdb "${DUCKDB:-duckdb}" --input "${INPUT:-data-uy/input.parquet}" --out "${OUT:-results-uy-v3}" --memory "${MEMORY:-8GB}" --threads "${THREADS:-4}"
