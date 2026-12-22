#!/usr/bin/env bash
set -uo pipefail
BASE=${BASE:-http://localhost:9090/geoserver/cloud}
LAYER=test:planet-latest.osm
STYLE=test:osm-benchmark
BBOX=-59.135,-37.325,-59.125,-37.315
PAC=-140.005,-30.005,-139.995,-29.995
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT=$(mktemp -d "${TMPDIR:-/tmp}/parquetry-validation-${STAMP}-XXXXXX")
ZIP="$PWD/parquetry-validation-${STAMP}.zip"
for cmd in curl python3 docker zip sha256sum; do command -v "$cmd" >/dev/null || { echo "Missing: $cmd"; exit 1; }; done
START=$(date -u +%Y-%m-%dT%H:%M:%SZ)
mkdir -p "$OUT/responses" "$OUT/logs"
printf 'test\tservice\thttp\tseconds\tbytes\tfeatures\tcache\tstatus\n' > "$OUT/results.tsv"
FAIL=0
snapshot() { docker ps -a > "$OUT/docker-ps-$1.txt" 2>&1; docker stats --no-stream > "$OUT/docker-stats-$1.txt" 2>&1; }
snapshot before
curl -sS -I --max-time 30 'https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet' > "$OUT/planet-before.headers" 2>&1 || true
request() {
 local name=$1 service=$2 url=$3 ext=$4 expected=$5; shift 5
 local body="$OUT/responses/$name.$ext" hdr="$OUT/responses/$name.headers" metrics rc=0 result
 echo "=== $name ==="
 metrics=$(curl -sS --max-time 300 -G "$url" -D "$hdr" -o "$body" -w '%{http_code}\t%{time_total}\t%{size_download}' "$@" 2>"$OUT/responses/$name.stderr") || rc=$?
 result=$(python3 - "$body" "$hdr" "$ext" "$expected" "$rc" "$metrics" <<'PY'
import sys, pathlib, xml.etree.ElementTree as ET, struct
p,h,ext,expected,rc,metrics=sys.argv[1:]
fields=metrics.split('\t'); fields=(fields+['']*3)[:3]
http,elapsed,size=fields
count=''; cache=''; status='PASS'
try:
    headers=pathlib.Path(h).read_text(errors='replace')
    for line in headers.splitlines():
        if line.lower().startswith('geowebcache-cache-result:'): cache=line.split(':',1)[1].strip()
    data=pathlib.Path(p).read_bytes()
    if rc!='0' or http!='200': raise ValueError('HTTP/curl failure')
    if ext=='gml':
        root=ET.fromstring(data)
        if root.tag.split('}')[-1]!='FeatureCollection' or any(e.tag.split('}')[-1] in ('ServiceException','ExceptionReport','Exception') for e in root.iter()): raise ValueError('not a feature collection')
        count=sum(e.tag.split('}')[-1]=='featureMember' for e in root.iter())
        if expected=='zero' and count!=0 or expected=='positive' and count==0: raise ValueError('unexpected count')
    else:
        if data[:8]!=b'\x89PNG\r\n\x1a\n' or len(data)<33 or data[-8:-4]!=b'IEND': raise ValueError('invalid PNG')
        dims=struct.unpack('>II',data[16:24]); n=int(expected)
        if dims!=(n,n): raise ValueError('unexpected dimensions')
except Exception as e:
    status='FAIL'; print(str(e),file=sys.stderr)
print('\t'.join(map(str,[http,elapsed,size,count,cache,status])))
PY
 )
 printf '%s\t%s\t%s\n' "$name" "$service" "$result" | tee -a "$OUT/results.tsv"
 [[ $result == *$'\tPASS' ]] || FAIL=1
}
wfs() { local name=$1 expected=$2; shift 2; request "$name" WFS "$BASE/test/wfs" gml "$expected" --data-urlencode SERVICE=WFS --data-urlencode VERSION=1.0.0 --data-urlencode REQUEST=GetFeature --data-urlencode "TYPENAME=$LAYER" "$@"; }
wms() { local name=$1; shift; request "$name" WMS "$BASE/test/wms" png 512 --data-urlencode SERVICE=WMS --data-urlencode VERSION=1.1.1 --data-urlencode REQUEST=GetMap --data-urlencode "LAYERS=$LAYER" --data-urlencode "STYLES=$STYLE" --data-urlencode SRS=EPSG:4326 --data-urlencode WIDTH=512 --data-urlencode HEIGHT=512 --data-urlencode FORMAT=image/png --data-urlencode TRANSPARENT=true "$@"; }
wmts() { request "$1" WMTS "$BASE/gwc/service/wmts" png 256 --data-urlencode SERVICE=WMTS --data-urlencode VERSION=1.0.0 --data-urlencode REQUEST=GetTile --data-urlencode "LAYER=$LAYER" --data-urlencode "STYLE=$STYLE" --data-urlencode FORMAT=image/png --data-urlencode TILEMATRIXSET=EPSG:900913 --data-urlencode TILEMATRIX=EPSG:900913:16 --data-urlencode "TILECOL=$2" --data-urlencode "TILEROW=$3"; }
for i in 1 2; do wfs "wfs-pacific-$i" zero --data-urlencode "CQL_FILTER=BBOX(geometry,$PAC) AND osm_type = 'node'" --data-urlencode PROPERTYNAME=osm_type,osm_id; done
for i in 1 2; do wfs "wfs-ids-$i" positive --data-urlencode "BBOX=$BBOX" --data-urlencode PROPERTYNAME=osm_type,osm_id; done
for i in 1 2; do wfs "wfs-secondary-$i" positive --data-urlencode "CQL_FILTER=BBOX(geometry,$BBOX) AND mapGet(tags,'highway') = 'secondary'"; done
for i in 1 2; do wfs "wfs-full-$i" positive --data-urlencode "BBOX=$BBOX"; done
for i in 1 2; do wms "wms-pacific-$i" --data-urlencode "BBOX=$PAC" --data-urlencode "CQL_FILTER=osm_type = 'node'"; done
for i in 1 2; do wms "wms-full-$i" --data-urlencode "BBOX=$BBOX"; done
for i in 1 2; do wms "wms-secondary-$i" --data-urlencode "BBOX=$BBOX" --data-urlencode "CQL_FILTER=mapGet(tags,'highway') = 'secondary'"; done
for i in 1 2; do wms "wms-adjacent-$i" --data-urlencode BBOX=-59.125,-37.325,-59.115,-37.315; done
# Original benchmark coordinates, plus optional offset in whole metatiles.
MX=$((22000+4*${TILE_OFFSET:-0})); MY=40100
wmts gwc-A-first "$MX" "$MY"
wmts gwc-A-repeat "$MX" "$MY"
wmts gwc-B-first "$((MX+1))" "$MY"
wmts gwc-B-repeat "$((MX+1))" "$MY"
wmts gwc-C-first "$((MX+4))" "$MY"
wmts gwc-C-repeat "$((MX+4))" "$MY"
wmts gwc-A-final "$MX" "$MY"
snapshot after
for service in wfs wms gwc; do
 c=$(docker ps -a --filter "label=com.docker.compose.service=$service" --format '{{.Names}}' | grep '^gscloud_datadir-' | head -1)
 c=${c:-gscloud_datadir-$service-1}
 docker logs --since "$START" "$c" > "$OUT/logs/$service.log" 2>&1 || true
 docker inspect --format '{{.Name}} {{.Image}} {{.State.Status}} {{.HostConfig.Memory}} {{if .State.Health}}{{.State.Health.Status}}{{end}}' "$c" > "$OUT/$service-runtime.txt" 2>&1 || true
 done
curl -sS -I --max-time 30 'https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet' > "$OUT/planet-after.headers" 2>&1 || true
(cd "$OUT" && find responses -type f \( -name '*.png' -o -name '*.gml' \) -print0 | sort -z | xargs -0 -r sha256sum > checksums.txt)
python3 - "$OUT" <<'PY'
import csv, pathlib, sys, hashlib
p=pathlib.Path(sys.argv[1]); rows=list(csv.DictReader((p/'results.tsv').open(),delimiter='\t')); d={r['test']:r for r in rows}
lines=['Repeated response checks (byte equality is diagnostic, not semantic equality):']
for a,b in [(r['test'],r['test'][:-1]+'2') for r in rows if r['test'].endswith('-1')]+[('gwc-A-first','gwc-A-repeat'),('gwc-A-first','gwc-A-final'),('gwc-B-first','gwc-B-repeat'),('gwc-C-first','gwc-C-repeat')]:
    ext='gml' if a.startswith('wfs') else 'png'; x=p/'responses'/f'{a}.{ext}'; y=p/'responses'/f'{b}.{ext}'
    if x.exists() and y.exists(): lines.append(f'{a} / {b}: bytes_equal={x.read_bytes()==y.read_bytes()} features={d[a]["features"]}/{d[b]["features"]}')
for r in rows:
    if r['service']=='WMTS': lines.append(f'{r["test"]}: {r["cache"]}')
def etag(name):
    return next((l.split(':',1)[1].strip() for l in (p/name).read_text().splitlines() if l.lower().startswith('etag:')),None)
a,b=etag('planet-before.headers'),etag('planet-after.headers'); lines.append(f'Public endpoint ETag before={a} after={b}; stable={a==b if a and b else "unknown"}')
(p/'summary.txt').write_text('\n'.join(lines)+'\n'); print('\n'.join(lines))
PY
(cd "$OUT" && zip -q -r "$ZIP" .) || exit 1
echo "Results: $ZIP"
echo "Raw results: $OUT"
exit "$FAIL"
