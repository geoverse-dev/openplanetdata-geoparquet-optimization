#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${REPO:?Set REPO to patched checkout}"
DUCKDB=${DUCKDB:-duckdb}; WORK=${WORK:-data-ar}; OUT=${OUT:-results-ar-v5}
MEMORY=${MEMORY:-8GB}; THREADS=${THREADS:-4}
command -v "$DUCKDB" >/dev/null
python3 -c 'import pyarrow.parquet'
test -f "$REPO/workflows/utils/geoparquet_layout.py"
mkdir -p "$OUT"
if [[ ! -f "$WORK/input.parquet" ]]; then
 args=(); if [[ -n ${PBF:-} ]]; then args+=(--pbf "$PBF"); fi
 /usr/bin/time -v -o "$OUT/prepare.time.txt" python3 prepare_v5.py --repo "$REPO" --work "$WORK" --duckdb "$DUCKDB" --memory "$MEMORY" --java-heap "${JAVA_HEAP:-12g}" --url "${URL:-https://download.geofabrik.de/south-america/argentina-latest.osm.pbf}" "${args[@]}"
fi
/usr/bin/time -v -o "$OUT/benchmark.time.txt" python3 validate_v5.py --repo "$REPO" --input "$WORK/input.parquet" --out "$OUT" --duckdb "$DUCKDB" --memory "$MEMORY" --threads "$THREADS"
