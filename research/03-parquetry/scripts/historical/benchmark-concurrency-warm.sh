#!/usr/bin/env bash
set -euo pipefail

BASE='http://localhost:9090/geoserver/cloud/test'
LAYER='test:planet-latest.osm'
BBOX='-59.135,-37.325,-59.125,-37.315'
URL='https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet'
C='gscloud_datadir-wfs-1'

STAMP=$(date -u +%Y%m%dT%H%M%SZ)
START=$(date -u +%Y-%m-%dT%H:%M:%SZ)
OUT="$HOME/tmp/parquetry/concurrency-warm-$STAMP"

mkdir -p "$OUT"

LIMIT=$(docker exec "$C" cat /sys/fs/cgroup/memory.max)
THRESHOLD=$((LIMIT * 85 / 100))
SAMPLER_PID=""

memory_current() {
    docker exec "$C" cat /sys/fs/cgroup/memory.current
}

finish() {
    if [[ -n "$SAMPLER_PID" ]]; then
        kill "$SAMPLER_PID" 2>/dev/null || true
        wait "$SAMPLER_PID" 2>/dev/null || true
    fi

    docker logs --since "$START" "$C" \
        > "$OUT/wfs.log" 2>&1 || true

    docker stats --no-stream "$C" \
        > "$OUT/docker-after.txt" || true

    docker exec "$C" cat /sys/fs/cgroup/memory.events \
        > "$OUT/memory-events-after.txt" || true

    curl -fsSI --max-time 30 "$URL" \
        > "$OUT/planet-after.headers" || true

    (
        cd "$OUT"
        find . -name '*.gml' -type f -exec sha256sum {} + \
            > checksums.txt
        zip -q -r "../concurrency-warm-$STAMP.zip" .
    )

    echo "ZIP: $OUT.zip"
}

trap finish EXIT

curl -fsSI --max-time 30 "$URL" \
    > "$OUT/planet-before.headers"

ETAG=$(grep -i '^etag:' "$OUT/planet-before.headers" \
    | tr -d '\r' | cut -d' ' -f2-)

docker stats --no-stream "$C" \
    > "$OUT/docker-before.txt"

docker exec "$C" cat /sys/fs/cgroup/memory.events \
    > "$OUT/memory-events-before.txt"

printf 'timestamp\tmemory_bytes\n' > "$OUT/memory.tsv"

(
    while true; do
        printf '%s\t%s\n' \
            "$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)" \
            "$(memory_current)"
        sleep 0.5
    done
) >> "$OUT/memory.tsv" &

SAMPLER_PID=$!

request() {
    local NAME="$1"

    curl -sS --max-time 120 -G "$BASE/wfs" \
        --data-urlencode 'SERVICE=WFS' \
        --data-urlencode 'VERSION=1.0.0' \
        --data-urlencode 'REQUEST=GetFeature' \
        --data-urlencode "TYPENAME=$LAYER" \
        --data-urlencode 'PROPERTYNAME=osm_type,osm_id' \
        --data-urlencode "BBOX=$BBOX" \
        -D "$OUT/$NAME.headers" \
        -o "$OUT/$NAME.gml" \
        -w '%{http_code}\t%{time_total}\t%{size_download}\n' \
        > "$OUT/$NAME.metrics"
}

check_memory() {
    local CURRENT
    CURRENT=$(memory_current)

    if (( CURRENT >= THRESHOLD )); then
        echo "STOP: memory exceeds 85% of container limit"
        exit 1
    fi
}

check_memory

echo "=== WARMUP ==="
request warmup

python3 - "$OUT/warmup.gml" <<'PY'
import sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
assert root.tag.rsplit("}", 1)[-1] == "FeatureCollection"

count = sum(
    1 for e in root.iter()
    if e.tag == "{http://www.opengis.net/gml}featureMember"
)

assert count == 982, f"Unexpected feature count: {count}"
print("Warmup feature count:", count)
PY

REFERENCE=$(sha256sum "$OUT/warmup.gml" | cut -d' ' -f1)

printf 'concurrency\tround\trequest\thttp\tseconds\tbytes\tidentical\n' \
    > "$OUT/results.tsv"

printf 'concurrency\tround\twall_seconds\trequests_per_second\n' \
    > "$OUT/batches.tsv"

for N in 1 2 4; do
    for ROUND in 1 2 3; do

        check_memory

        echo "=== CONCURRENCY=$N ROUND=$ROUND ==="

        T0=$(date +%s%N)
        PIDS=()

        for ((I=1; I<=N; I++)); do
            request "c${N}-r${ROUND}-q${I}" &
            PIDS+=("$!")
        done

        FAILED=0
        for PID in "${PIDS[@]}"; do
            wait "$PID" || FAILED=1
        done

        T1=$(date +%s%N)

        if (( FAILED != 0 )); then
            echo "STOP: request failed"
            exit 1
        fi

        for ((I=1; I<=N; I++)); do
            NAME="c${N}-r${ROUND}-q${I}"

            HASH=$(sha256sum "$OUT/$NAME.gml" \
                | cut -d' ' -f1)

            METRICS=$(cat "$OUT/$NAME.metrics")

            if [[ "$HASH" == "$REFERENCE" ]]; then
                SAME=yes
            else
                SAME=no
            fi

            printf '%s\t%s\t%s\t%s\t%s\n' \
                "$N" "$ROUND" "$I" "$METRICS" "$SAME" \
                | tee -a "$OUT/results.tsv"

            if [[ "$SAME" != yes ]]; then
                echo "STOP: response differs from reference"
                exit 1
            fi

            if [[ "${METRICS%%$'\t'*}" != 200 ]]; then
                echo "STOP: unexpected HTTP status"
                exit 1
            fi
        done

        python3 - "$N" "$ROUND" "$T0" "$T1" <<'PY' \
            | tee -a "$OUT/batches.tsv"
import sys
n, r, t0, t1 = map(int, sys.argv[1:])
elapsed = (t1-t0)/1e9
print(f"{n}\t{r}\t{elapsed:.6f}\t{n/elapsed:.6f}")
PY

        check_memory
        sleep 2

    done

    CURRENT_ETAG=$(curl -fsSI --max-time 30 "$URL" \
        | grep -i '^etag:' | tr -d '\r' | cut -d' ' -f2-)

    if [[ "$CURRENT_ETAG" != "$ETAG" ]]; then
        echo "STOP: Planet snapshot changed"
        exit 1
    fi
done

echo "=== INDIVIDUAL RESULTS ==="
column -t -s $'\t' "$OUT/results.tsv"

echo "=== BATCH RESULTS ==="
column -t -s $'\t' "$OUT/batches.tsv"
