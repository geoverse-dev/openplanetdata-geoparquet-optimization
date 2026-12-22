#!/usr/bin/env bash
set -euo pipefail

ROOT="$HOME/tmp/parquetry/performance-baseline-v63"
OUT="$ROOT/v64-final-$(date -u +%Y%m%dT%H%M%SZ)"

export JAVA_HOME="$HOME/.sdkman/candidates/java/25.0.2-tem"
export PATH="$JAVA_HOME/bin:$PATH"

mkdir -p "$OUT"

FLAGS=(
  --enable-preview
  --enable-native-access=ALL-UNNAMED
  --sun-misc-unsafe-memory-access=allow
  -Xms1g
  -Xmx4g
)

COMMON=(
  -p smoke=false
  -f 1
  -wi 2
  -i 5
  -w 2s
  -r 2s
  -t 1
  -foe true
  -prof gc
  -rf json
)

unset JAVA_TOOL_OPTIONS JDK_JAVA_OPTIONS _JAVA_OPTIONS

{
  date -u
  java -version
  free -h
  uptime
  df -h "$ROOT" /tmp
} > "$OUT/environment-before.txt" 2>&1

sha256sum \
  "$ROOT/runners/upstream.jar" \
  "$ROOT/runners/v64.jar" \
  > "$OUT/checksums.txt"

cp "$ROOT/v64-commit.txt" "$OUT/"

PAIR=0

run_pair() {
  local name="$1"
  local benchmark="$2"
  shift 2

  local order=(upstream v64)

  if (( PAIR % 2 == 1 )); then
    order=(v64 upstream)
  fi

  PAIR=$((PAIR + 1))

  for version in "${order[@]}"; do

    echo
    echo "=== $name / $version ==="

    java "${FLAGS[@]}" \
      -jar "$ROOT/runners/$version.jar" \
      "$benchmark" \
      "${COMMON[@]}" "$@" \
      -rff "$OUT/${name}-${version}.json" \
      2>&1 | tee "$OUT/${name}-${version}.log"

  done
}

run_pair decode DecodeBenchmark \
  -p scenario=INT32_PLAIN,INT64_PLAIN,INT32_DICTIONARY \
  -p nullable=false,true

run_pair page-pruning PagePruningBenchmark \
  -p layout=SORTED,SHUFFLED \
  -p useColumnIndex=true,false

run_pair filter-tier FilterTierBenchmark \
  -p tiers=RECORD_ONLY,COLUMN_INDEX,ALL

run_pair spatial-pruning SpatialPruningBenchmark \
  -p layout=CLUSTERED,SHUFFLED \
  -p geometrySize=SMALL

run_pair spatial-gate SpatialGateBenchmark \
  -p gate=off,on \
  -p passRate=HIGH,LOW \
  -p width=16 \
  -p geometrySize=SMALL

run_pair jts-spatial JtsSpatialFilterBenchmark \
  -p mode=BBOX_ONLY,IN_CORE_GATE,APP_SIDE_FILTER \
  -p layout=CLUSTERED \
  -p selectivity=HIGH \
  -p geometrySize=SMALL \
  -p output=WKB

run_pair count CountBenchmark \
  -p path=RESIDUAL

{
  date -u
  free -h
  uptime
  df -h "$ROOT" /tmp
} > "$OUT/environment-after.txt" 2>&1

cd "$OUT"
zip -q -r "$OUT.zip" .

echo
echo "========================================"
echo "P3 results: $OUT.zip"
echo "========================================"
