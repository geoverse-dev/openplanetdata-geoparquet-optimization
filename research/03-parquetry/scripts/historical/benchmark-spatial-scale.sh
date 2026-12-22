#!/usr/bin/env bash
set -euo pipefail

BASE='http://localhost:9090/geoserver/cloud/test'
LAYER='test:planet-latest.osm'
URL='https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet'

STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT="$HOME/tmp/parquetry/spatial-scale-$STAMP"
START=$(date -u +%Y-%m-%dT%H:%M:%SZ)

mkdir -p "$OUT"

curl -fsSI "$URL" > "$OUT/planet-before.headers"
docker stats --no-stream > "$OUT/docker-before.txt"

printf 'scale\titeration\thttp\tseconds\tbytes\tfeatures\n' \
    > "$OUT/results.tsv"

for SCALE in 0.005 0.01 0.025 0.05 0.10; do

    BBOX=$(python3 - "$SCALE" <<'PY'
import sys
s = float(sys.argv[1]) / 2
x, y = -59.13, -37.32
print(f"{x-s:.8f},{y-s:.8f},{x+s:.8f},{y+s:.8f}")
PY
)

    for RUN in 1 2; do
        NAME="scale-${SCALE}-${RUN}"
        echo "=== $NAME | $BBOX ==="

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

        printf '%s\t%s\t%s\t%s\n' \
            "$SCALE" "$RUN" "$METRICS" "$COUNT" \
            | tee -a "$OUT/results.tsv"

    done
done

docker stats --no-stream > "$OUT/docker-after.txt"

docker logs --since "$START" gscloud_datadir-wfs-1 \
    > "$OUT/wfs.log" 2>&1

curl -fsSI "$URL" > "$OUT/planet-after.headers"

(
    cd "$OUT"
    sha256sum *.gml > checksums.txt
    zip -q -r "../spatial-scale-$STAMP.zip" .
)

echo "Results: $OUT"
echo "ZIP: $OUT.zip"

column -t -s $'\t' "$OUT/results.tsv"
