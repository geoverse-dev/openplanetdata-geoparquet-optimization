#!/usr/bin/env bash
set -euo pipefail

BASE='http://localhost:9090/geoserver/cloud/test'
LAYER='test:planet-latest.osm'
URL='https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet'
CONTAINER='gscloud_datadir-wfs-1'

STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT="$HOME/tmp/parquetry/geographic-jumps-$STAMP"
START=$(date -u +%Y-%m-%dT%H:%M:%SZ)

mkdir -p "$OUT"

finish() {
    docker logs --since "$START" "$CONTAINER" \
        > "$OUT/wfs.log" 2>&1 || true

    docker stats --no-stream \
        > "$OUT/docker-after.txt" || true

    curl -fsSI --max-time 30 "$URL" \
        > "$OUT/planet-after.headers" || true

    (
        cd "$OUT"
        find . -name '*.gml' -type f -exec sha256sum {} + \
            > checksums.txt
        zip -q -r "../geographic-jumps-$STAMP.zip" .
    )

    echo "ZIP: $OUT.zip"
}

trap finish EXIT

curl -fsSI --max-time 30 "$URL" \
    > "$OUT/planet-before.headers"

ETAG=$(grep -i '^etag:' "$OUT/planet-before.headers" \
    | tr -d '\r' | cut -d' ' -f2-)

docker stats --no-stream > "$OUT/docker-before.txt"

docker inspect --format '{{.Image}}' "$CONTAINER" \
    > "$OUT/wfs-image.txt"

printf 'city\titeration\tbbox\tstart_utc\tend_utc\thttp\tseconds\tbytes\tfeatures\n' \
    > "$OUT/results.tsv"

while read -r CITY X Y; do

    BBOX=$(python3 - "$X" "$Y" <<'PY'
import sys
x, y = map(float, sys.argv[1:])
s = 0.005
print(f"{x-s:.8f},{y-s:.8f},{x+s:.8f},{y+s:.8f}")
PY
)

    for RUN in 1 2; do

        NAME="${CITY}-${RUN}"
        echo "=== $NAME | $BBOX ==="

        T0=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)

        METRICS=$(curl -sS --max-time 300 -G "$BASE/wfs" \
            --data-urlencode 'SERVICE=WFS' \
            --data-urlencode 'VERSION=1.0.0' \
            --data-urlencode 'REQUEST=GetFeature' \
            --data-urlencode "TYPENAME=$LAYER" \
            --data-urlencode 'PROPERTYNAME=osm_type,osm_id' \
            --data-urlencode "BBOX=$BBOX" \
            -D "$OUT/$NAME.headers" \
            -o "$OUT/$NAME.gml" \
            -w '%{http_code}\t%{time_total}\t%{size_download}')

        T1=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)

        COUNT=$(python3 - "$OUT/$NAME.gml" <<'PY'
import sys
import xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
if root.tag.rsplit("}", 1)[-1] != "FeatureCollection":
    sys.exit("Invalid WFS response: " + root.tag)
print(sum(
    1 for e in root.iter()
    if e.tag == "{http://www.opengis.net/gml}featureMember"
))
PY
)

        printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
            "$CITY" "$RUN" "$BBOX" "$T0" "$T1" \
            "$METRICS" "$COUNT" \
            | tee -a "$OUT/results.tsv"

        docker stats --no-stream "$CONTAINER" \
            > "$OUT/$NAME.stats"

    done

    CURRENT_ETAG=$(curl -fsSI --max-time 30 "$URL" \
        | grep -i '^etag:' | tr -d '\r' | cut -d' ' -f2-)

    if [[ "$CURRENT_ETAG" != "$ETAG" ]]; then
        echo "ERROR: Planet snapshot changed."
        exit 1
    fi

done <<'CITIES'
Tandil -59.1300 -37.3200
BuenosAires -58.3816 -34.6037
Madrid -3.7038 40.4168
Paris 2.3522 48.8566
NewYork -73.9855 40.7580
Tokyo 139.6917 35.6895
Sydney 151.2093 -33.8688
Monaco 7.4246 43.7384
TandilReturn -59.1300 -37.3200
CITIES

column -t -s $'\t' "$OUT/results.tsv"
