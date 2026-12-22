# Parquetry — eliminate remote read amplification after spatial pushdown

## Instructions to the VS Code coding agent

Work in the existing multi-repository workspace. Locate Parquetry, Tileverse, GeoTools, GeoServer and GeoServer Cloud locally. Preserve the already implemented default-geometry pushdown fix and all unrelated working-tree changes. Do not clone, switch branches, upgrade dependencies, commit or push.

**Implement the smallest evidence-supported correction to avoid unnecessary physical column reads and premature prefetch for selective spatial queries. Compile only the affected modules and stop.** The developer will perform deployment and HTTP validation interactively. No full test suites, benchmarks, Docker builds, deployments, full planet downloads or broad repository audits. Do not automatically increase cache size or timeouts. If the proposed mechanism is not confirmed by the local code, stop and explain the exact alternative mechanism before changing it.

## 1. Context

Goal: interactive WMS/MVT over a remote OSM planet GeoParquet via GeoServer Cloud and eventually GeoWebCache, without PostGIS ingestion or downloading the planet.

- Parquetry: https://github.com/tileverse-io/parquetry
- Tileverse: https://github.com/tileverse-io/tileverse
- Benchmark: https://github.com/geoverse-dev/geoparquet-reader-engine-benchmark
- Dataset: https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet
- Approximately 187 GB, 1.53 billion rows; Hilbert spatial ordering, large-extent geometries sorted last; bbox covering struct with DOUBLE coordinates. Upstream optimization: https://github.com/openplanetdata/openplanetdata-osm/pull/15
- Snapshot observed Dec 17: size 186823502707 bytes, ETag `"2b28b725f87e3dfec8bd7cef3f64d6f1-5568"`. URL is mutable daily; offsets below refer to this snapshot, not future versions.
- Reported stack: Parquetry 1.0-SNAPSHOT, Tileverse 2.2-SNAPSHOT, GeoTools 36.0-SNAPSHOT, GeoServer Cloud 3.1.0-SNAPSHOT, Java 25. Inspect local HEADs and POMs; exact deployed commits are not established.
- Previous handoff: `PARQUETRY_GEOTOOLS_SPATIAL_PUSHDOWN.md`. The fix in `integrations/parquetry-geotools/src/main/java/io/tileverse/parquetry/geotools/data/FilterToPredicate.java` resolves implicit default geometry. Do not undo it.
- Layer `test:planet-latest.osm`, EPSG:4326, attributes `osm_type`, `osm_id`, `tags`, `geometry`. No permanent filter. OSM identity is (osm_type, osm_id), not osm_id alone.

## 2. Measured behavior after the first fix (2026-12-17)

All Tandil queries use BBOX `-59.135,-37.325,-59.125,-37.315`.

| Request | Features | Wall time | Response bytes |
|---|---:|---:|---:|
| WFS standard BBOX MAXFEATURES=10, first | 10 | 14.829959 s | 229418 |
| WFS explicit ECQL BBOX MAXFEATURES=10 | 10 | 0.326464 s | 229418 |
| WFS standard BBOX MAXFEATURES=10, repeat | 10 | 0.150126 s | 229418 |
| WFS full | 982 | 70.638425 s | 32334141 |
| WFS full repeat | 982 | 77.145372 s | 32334141 |
| WFS IDs only | not counted in transcript | 64.725823 s | 173297 |
| WFS node IDs | 545 | 61.669432 s | 97064 |
| WFS way IDs | 358 | 67.575995 s | 62945 |
| WFS relation IDs | 79 | 62.560088 s | 14486 |
| WFS secondary highways | not counted | 66.449052 s | 12006 |
| WFS secondary highways repeat | not counted | 60.842414 s | 12006 |
| WFS Pacific node IDs | 0 | 54.650621 s | 599 |
| WMS 512x512 | n/a | 74.285 / 58.097 / 60.970 s | XML error / PNG / XML error |

The three limited WFS responses have identical SHA-256 `68112e897bc7869baac14e3c103c9ac70c4d5809ed51e1712934f0a04bc9da2f`. The prior implicit BBOX took 210–277 s. This validates the first fix for the limited reproducer, not all spatial semantics.

WMS errors explicitly say `Max rendering time is 60.0s`. The PNG was visually uninformative; do not count it as successful cartography. WFS and WMS are separate processes with potentially separate caches.

Direct Parquetry benchmark previously returned 982 complete features in median 313 ms with a 4 GiB warm custom range cache, and IDs in tens of milliseconds. This is not a controlled comparison with the deployed GeoTools integration. Ten large relations account for 87.1% of reserialized GML bytes, but the zero-result Pacific query shows that output serialization is not the dominant cost in that query.

## 3. Verified HTTP range evidence

Source logs: `wfs-full-diagnostic.log.gz`, `wfs-full-diagnostic.log(1).gz`, `wfs-pacific.log.gz`. The latter contains two requests; isolate the Pacific request by UTC completion timestamps 19:12–19:13 on Dec 17 (local UTC-3). These are logged range lengths, not independent network byte counters. Overlapping log windows must not be added together.

- First full diagnostic: 124 range records, 6,884,873,684 bytes.
- Extended diagnostic: 138 records, 7,853,184,984 bytes (includes earlier records).
- Pacific request: 17 records, 834,658,286 bytes, zero results.
- HTTP reader reports `rejected a multi-range request; batches now run one GET per fetch` in the full diagnostic. Do not assume multi-range support.

Repeated large ranges (exact offset and length in bytes):

| Offset | Length | Pacific |
|---:|---:|---|
| 182584008566 | 148130667 | yes |
| 182732349420 | 131575706 | yes |
| 182864205558 | 145426890 | yes |
| 184065535692 | 151764289 | no |
| 184217771079 | 143692316 | yes |
| 186357489134 | 154284720 | yes |
| 186511964401 | 90437994 | yes |

The six Pacific ranges total 813,548,293 bytes, approximately 97.5% of its logged volume. Example:

```text
2026-12-17T19:12:14.126Z DEBUG ... HttpRangeReader : range:[182582724297 +138213], time: 2580ms]
2026-12-17T19:12:14.625Z DEBUG ... HttpRangeReader : range:[182583219050 +789516], time: 3079ms]
2026-12-17T19:12:20.629Z DEBUG ... HttpRangeReader : range:[182584008566 +148130667], time: 9083ms]
```

Small reads followed by very large reads suggest predicate/covering reads followed by payload prefetch, but this is a hypothesis. The logs alone do not identify the physical columns, row groups, cache policy, or exact call site. Do not assume these ranges are WKB until mapped to metadata.

## 4. Implementation plan — ordered, narrowly scoped

### A. Locate the physical read plan and establish the cause

Start in `parquetry-geotools`, then follow only the reader call chain into Parquetry core. Use local `rg` for `DatasetFeatureReader`, `FilterToPredicate`, `FeatureTypeMapper`, `BatchPipeline`, `ParallelDecodeCoordinator`, `RowGroupPrefetcher`, `BboxIntersects`, `CachingRangeReader`, `HttpRangeReader`. These class names are known from previous source inspection/thread dumps; locate actual paths in the current checkout rather than inventing APIs.

Inspect how `Query.getPropertyNames()` and the translated predicate/residual filter become physical projection and predicate dependencies. Identify where the reader selects row groups, fetches covering columns, computes candidate rows, schedules column chunk prefetch and materializes features. Trace the ID-only Pacific request conceptually through that path. If existing local footer metadata is available, map the exact ranges above to row group and column chunk offsets (dictionary/data page start and compressed size); account for coalesced ranges. If unavailable, do not download the planet or use current mutable-object offsets as historical proof. Record that mapping as pending; source-level proof of unnecessary reads can still justify a fix.

### B. Primary change: predicate-first, payload-later

Implement in the actual Parquetry core read planner/pipeline if the code confirms eager payload fetching. If the defect is solely in GeoTools projection construction, fix that instead and avoid unnecessary core edits.

Required behavior (pseudocode, adapt to existing abstractions):

```text
outputColumns = requested output attributes
filterColumns = dependencies of pushed predicates
residualColumns = dependencies of residual predicates

for rowGroup in metadataPrunedCandidates:
    candidateRows = evaluate cheap supported predicates and bbox covering
    if candidateRows is empty:
        continue  # no payload prefetch, no geometry decode
    evaluate any remaining predicates requiring payload on candidate rows
    if candidateRows is empty:
        continue
    fetch/materialize only required output and residual columns
    emit matching rows, respecting limits and existing ordering contract
```

Specific requirements:

1. Combine spatial and supported attribute pruning conservatively before scheduling expensive reads. `osm_type = 'node'` must participate when supported by existing metadata or predicate evaluation; do not assume all tail groups contain only relations. Missing statistics must not produce false negatives.
2. Use GeoParquet covering bbox columns to evaluate envelope-overlap predicates when existing semantics permit. Do not require WKB just because a spatial predicate exists. Preserve exact geometry checks for predicates or residuals that actually require them. Handle null, invalid bounds, CRS and unsupported coverings using existing safe fallback behavior.
3. Keep output projection distinct from internal predicate/residual dependencies. For IDs-only queries with fully evaluable covering predicates, do not request tags or WKB. For `mapGet(tags,'highway')`, tags may be required even if not returned; preserve correct residual evaluation. Never remove required geometry from WMS output.
4. Move/gate expensive column-chunk prefetch so it cannot run before cheap predicate evaluation has established nonempty candidates, where the current pipeline permits. Cancel unnecessary queued work on empty selection or early close using existing resource ownership rules. Do not introduce unbounded buffering or per-row HTTP requests. Preserve concurrency for useful reads.
5. Preserve existing schema, public APIs, ordering, limits, residual filter semantics, exception handling and resource lifecycle. Do not substitute envelope intersection for exact spatial predicates. If page-level selective reading is unsupported, do not implement a new page reader in this task; avoiding entire unnecessary chunks is the first target.

### C. Cache investigation — separate, conditional change

Inspect the actual Tileverse range cache configuration and wrapper used by the GeoTools DataStore. Locate max entry weight, bypass thresholds, partition identity, budget, eviction and lifetime. Determine why identical 90–154 MB ranges reach `HttpRangeReader` on successive requests. Repeated HTTP reads prove lack of reuse for these requests, not the reason. Check whether large ranges bypass the cache intentionally, are evicted, or are keyed differently.

Do not solve unnecessary reads by caching a gigabyte per query. Do not increase global defaults or disable eviction. Only change cache wiring if a concrete defect is established and the fix is necessary for this task; otherwise report a separate follow-up with exact file/method/configuration. Do not modify Tileverse HTTP multi-range fallback. Mutable-object ETag/version consistency is a separate known issue; do not weaken version isolation or reuse stale bytes across snapshots.

### D. Compile and stop

Use the existing Maven wrapper and module structure. For Parquetry, select the actual affected module(s) and required reactor dependencies with `-pl ... -am -DskipTests`; use existing local build conventions. Avoid `-Dmaven.test.skip=true` if test JAR dependencies require compilation. No full test suite, benchmark, Docker image build, deployment or automatic integration into GeoServer Cloud. A focused regression test source may be added for empty candidate rows / IDs-only projection if straightforward, but do not run test suites in this task. If compilation fails, report the exact error and do not expand scope into unrelated fixes.

Report: confirmed cause with file/method and call chain; whether range-to-column mapping was established; files changed and why; compile command/result; any remaining cache issue; what is not yet validated. Stop for developer instructions.

## 5. Manual validation commands — do not execute automatically

Developer will deploy the compiled changes and run these same requests. Keep the same layer, dataset version if possible, and record timestamps/ETag. No cache reset between repeat queries unless explicitly testing cold conditions.

```bash
BASE='http://localhost:9090/geoserver/cloud/test'
LAYER='test:planet-latest.osm'
BBOX='-59.135,-37.325,-59.125,-37.315'
wfs() {
  local name="$1"; shift
  curl -sS --max-time 300 -G "$BASE/wfs" \
    --data-urlencode 'SERVICE=WFS' --data-urlencode 'VERSION=1.0.0' \
    --data-urlencode 'REQUEST=GetFeature' --data-urlencode "TYPENAME=$LAYER" \
    "$@" -o "/tmp/$name.gml" \
    -w 'HTTP: %{http_code}\nTime: %{time_total}s\nSize: %{size_download}\n'
  grep -o '<gml:featureMember>' "/tmp/$name.gml" | wc -l
  grep -o '<ServiceException[^>]*>' "/tmp/$name.gml" || true
}
wfs pacific-nodes --data-urlencode "CQL_FILTER=BBOX(geometry,-140.005,-30.005,-139.995,-29.995) AND osm_type = 'node'" --data-urlencode 'PROPERTYNAME=osm_type,osm_id'
wfs tandil-ids --data-urlencode "BBOX=$BBOX" --data-urlencode 'PROPERTYNAME=osm_type,osm_id'
wfs tandil-full --data-urlencode "BBOX=$BBOX"
wfs tandil-secondary --data-urlencode "CQL_FILTER=BBOX(geometry,$BBOX) AND mapGet(tags,'highway') = 'secondary'"
wfs tandil-limited --data-urlencode "BBOX=$BBOX" --data-urlencode 'MAXFEATURES=10'
wfs tandil-explicit --data-urlencode "CQL_FILTER=BBOX(geometry,$BBOX)" --data-urlencode 'MAXFEATURES=10'
sha256sum /tmp/tandil-limited.gml /tmp/tandil-explicit.gml
```

Repeat the Pacific and IDs queries. Compare range offsets/lengths and wall times, not just response size. Capture WFS logs with `docker logs --since=10m gscloud_datadir-wfs-1 > /tmp/wfs-after.log 2>&1`. WMS validation follows separately:

```bash
curl -sS --max-time 300 -G "$BASE/wms" \
 --data-urlencode 'SERVICE=WMS' --data-urlencode 'VERSION=1.1.1' \
 --data-urlencode 'REQUEST=GetMap' --data-urlencode "LAYERS=$LAYER" \
 --data-urlencode 'STYLES=' --data-urlencode 'SRS=EPSG:4326' \
 --data-urlencode "BBOX=$BBOX" --data-urlencode 'WIDTH=512' \
 --data-urlencode 'HEIGHT=512' --data-urlencode 'FORMAT=image/png' \
 --data-urlencode 'TRANSPARENT=true' -o /tmp/tandil-after.png \
 -w 'HTTP: %{http_code}\nTime: %{time_total}s\nContent-Type: %{content_type}\n'
file /tmp/tandil-after.png
```

Acceptance goals: Pacific remains zero results, avoids unnecessary large payload reads, and is materially faster; IDs-only results match the previous snapshot's compound OSM identities; full and thematic queries retain correct results; limited implicit/explicit BBOX equivalence remains intact. Expected counts on historical snapshot: 982 total, 545 nodes, 358 ways, 79 relations. Counts may change on daily snapshots. Aim for seconds rather than a minute, but do not promise latency or require zero network traffic. WMS must eventually render valid, meaningful imagery within the existing timeout; GWC testing comes after that. No performance claim until measured.
