#!/usr/bin/env bash
set -euo pipefail

ROOT="$HOME/tmp/parquetry/performance-baseline-v63"
OUT="$ROOT/v64-spatial-$(date -u +%Y%m%dT%H%M%SZ)"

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

{
  date -u
  java -version
  free -h
  uptime
  df -h "$ROOT" /tmp
} > "$OUT/environment-before.txt" 2>&1

sha256sum "$ROOT/runners/"*.jar > "$OUT/checksums.txt"
cp "$ROOT/v64-commit.txt" "$OUT/"

run_case() {
  local name="$1"
  local benchmark="$2"
  shift 2

  for config in upstream single-pass staged; do

    local jar
    local extra=()

    case "$config" in
      upstream)
        jar="$ROOT/runners/upstream.jar"
        ;;
      single-pass)
        jar="$ROOT/runners/v64.jar"
        ;;
      staged)
        jar="$ROOT/runners/v64.jar"
        extra=(-Dparquetry.benchmark.readStrategy=STAGED)
        ;;
    esac

    echo
    echo "=== $name / $config ==="

    java "${FLAGS[@]}" "${extra[@]}" \
      -jar "$jar" "$benchmark" \
      "${COMMON[@]}" "$@" \
      -rff "$OUT/${name}-${config}.json" \
      2>&1 | tee "$OUT/${name}-${config}.log"

  done
}

run_case spatial-pruning SpatialPruningBenchmark \
  -p layout=CLUSTERED,SHUFFLED \
  -p geometrySize=SMALL

run_case spatial-gate SpatialGateBenchmark \
  -p gate=off,on \
  -p passRate=HIGH,LOW \
  -p width=16 \
  -p geometrySize=SMALL

run_case jts-spatial JtsSpatialFilterBenchmark \
  -p mode=BBOX_ONLY,IN_CORE_GATE,APP_SIDE_FILTER \
  -p layout=CLUSTERED \
  -p selectivity=HIGH \
  -p geometrySize=SMALL \
  -p output=WKB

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
echo "Results: $OUT.zip"
echo "========================================"
