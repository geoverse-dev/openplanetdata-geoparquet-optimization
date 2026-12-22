#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${REPO:?Set REPO to absolute path of patched checkout}"
DUCKDB=${DUCKDB:-duckdb}
WORK=${WORK:-data}
MEMORY=${MEMORY:-8GB}
URL=${URL:-https://download.geofabrik.de/europe/monaco-latest.osm.pbf}
python3 prepare.py --repo "$REPO" --work "$WORK" --duckdb "$DUCKDB" --memory "$MEMORY" --url "$URL" --java-heap "${JAVA_HEAP:-6g}"
python3 validate.py --repo "$REPO" --input "$WORK/input.parquet" --duckdb "$DUCKDB" --memory "$MEMORY" --out "${OUT:-results}" --bbox ${BBOX:-7.40 43.72 7.43 43.75}
