# Parquetry — predicate-first execution and physical late materialization

## 1. Assignment to the VS Code agent

Implement a coherent, production-quality improvement to Parquetry's filtered scan execution, addressing the demonstrated remote read amplification end to end. Work in the existing multi-repository workspace. This is the third intervention, not another isolated speculative patch. You are authorized to inspect, design and implement the necessary internal changes in one pass, including a bounded redesign of the scan/buffer lifecycle if required. Do not stop after a diagnosis or after disabling prefetch again. Make an evidence-supported design choice and implement it, unless a genuine correctness or architectural blocker prevents completion.

The goal is a general-purpose improvement for Parquet/GeoParquet, not an OSM-specific workaround. Preserve existing public APIs where feasible, existing scan semantics, and the previous default-geometry fix. Preserve unrelated working-tree changes. No commits, pushes, dependency upgrades, Docker builds, deployments, full planet downloads, broad audits or full test suites. The developer will deploy and run the HTTP validation manually.

Read the existing `PARQUETRY_GEOTOOLS_SPATIAL_PUSHDOWN.md` and `PARQUETRY_READ_AMPLIFICATION.md` if available. This document supersedes their implementation scope and stop conditions for the second intervention, not the first geometry fix.

## 2. Context and observed evidence

Repositories: https://github.com/tileverse-io/parquetry ; https://github.com/tileverse-io/tileverse ; https://github.com/geoverse-dev/geoparquet-reader-engine-benchmark . GeoServer, GeoTools and GeoServer Cloud are also present locally. Java 25; reported Parquetry 1.0-SNAPSHOT, Tileverse 2.2-SNAPSHOT, GeoTools 36-SNAPSHOT, GeoServer Cloud 3.1-SNAPSHOT. Establish actual local HEADs and dirty changes only for relevant modules. Do not assume deployed commits are known.

Dataset: https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet . Approximately 187 GB and 1.53 billion rows. Hilbert spatial ordering; large-extent geometries sorted last. GeoParquet bbox covering struct uses DOUBLE coordinates. Upstream layout: https://github.com/openplanetdata/openplanetdata-osm/pull/15 . Observed Dec 17 object: length 186823502707, ETag `"2b28b725f87e3dfec8bd7cef3f64d6f1-5568"`. Mutable URL; never assume current footer matches historical offsets. Layer `test:planet-latest.osm`, EPSG:4326, attributes osm_type, osm_id, tags, geometry. Compound identity is (osm_type, osm_id).

First intervention: `integrations/parquetry-geotools/src/main/java/io/tileverse/parquetry/geotools/data/FilterToPredicate.java` resolves implicit default geometry. WFS standard BBOX with MAXFEATURES=10 improved from 210–277 s to 14.83 s first and 0.150 s repeated; explicit CQL 0.326 s. All three outputs identical SHA-256. Preserve this fix. This is limited-case evidence, not proof of all spatial semantics.

Second intervention (agent report): `parquetry-core/src/main/java/io/tileverse/parquetry/data/ReadResources.java` disables speculative future-row-group prefetch for MaskedScan; unfiltered scans unchanged. Logical projection already distinguishes output/filter columns. Current row group still fetches projected chunks together. Tileverse reportedly falls back to one GET per physical range after multi-range rejection, not an enclosing range. Compile succeeded; no tests. These statements are agent-reported and should be checked in the narrow relevant code path.

### Before and after second intervention (seconds)

| Query | Before | After |
|---|---:|---:|
| Pacific node IDs, zero results | 54.650621 | 66.116092 / 51.166500 |
| Tandil IDs, 982 results | 64.725823 | 71.744740 / 58.119667 |
| Tandil secondary highways | 66.449052 / 60.842414 | 76.829745 |
| Tandil complete features | 70.638425 / 77.145372 | 59.741858 |

All Tandil response hashes match before/after: IDs `e12b1e72aa38113dfd4a35eb2b4dac42fb5ca665d6aa35a54e8ffdcf7cce54d5`; full `e593777d081087919cfed18ca78cf21eca0c982d339a9e0f5affc2e6bd04e77d`; secondary `01793e9077fe4d275044a0d765040b79c57140e46f504504c67627bfc92e5497`. Sizes 173297, 32334141, 12006 bytes respectively. Pacific 599 bytes, zero features. Full results: 545 nodes, 358 ways, 79 relations; largest ten relations account for 87.1% of reserialized GML volume. Separate node/way/relation ID queries all took 61–68 s. WMS 512x512 took 58–74 s, two requests exceeded 60 s rendering limit. WFS/WMS processes may have independent caches.

Direct Parquetry benchmark previously returned Tandil IDs in median 35 ms and complete features in 313 ms with warm cache and zero recorded HTTP reads during measured calls; different reader configuration/snapshot, not a controlled engine-only comparison. Inspect its scan API/configuration if useful to identify a better existing path rather than reinventing it.

### Verified latest log evidence

`wfs-v2-diagnostic.log.gz`: 110 logged `range:[offset +length]` entries, total requested/logged lengths 5601073794 bytes. These are range log records, not independent wire-level byte accounting. Seven recurring ranges:

| Offset | Length bytes | Occurrences |
|---:|---:|---:|
|182584008566|148130667|6|
|182732349420|131575706|6|
|182864205558|145426890|6|
|184065535692|151764289|4|
|184217771079|143692316|6|
|186357489134|154284720|6|
|186511964401|90437994|6|

Earlier Pacific log reported six of these ranges, approximately 834 MB total for zero results. The second intervention did not eliminate them. The large ranges are near the end of the file; their physical column identities are NOT established. Do not assume geometry or assume cache eviction is the cause. The latest log shows small ranges immediately preceding many large ranges. Determine whether these are distinct predicate/payload chunks, a required predicate input, or another read path.

## 3. Bounded diagnosis and design (then implement)

Trace only the relevant path: GeoTools FilterToPredicate and DatasetFeatureReader -> query/projection planning -> MaskedScan -> ReadResources -> BatchPipeline / RowGroupPrefetcher / ParallelDecodeCoordinator (names to verify) -> column chunk acquisition and mask evaluation -> Tileverse RangeReader/cache. Locate actual classes with rg, not repository-wide analysis. Compare direct benchmark path and settings if needed. Record the exact method responsible for scheduling large ranges and whether it is before or after predicate evaluation. Check residual filters and whether projection is widened by GeoTools. Distinguish metadata pruning, row-level mask evaluation, payload acquisition, decoding and materialization.

If the matching footer is locally available, map each range interval to row group and physical leaf column(s), including dictionary/page offsets and compressed sizes. Otherwise a single bounded footer-only retrieval is permitted if the remote ETag and length match the recorded snapshot: HEAD, conditional range for last 8 bytes, validate PAR1 and little-endian footer length, conditional range for footer (cap 128 MiB, require 206 and matching Content-Range; abort on mismatch or ignored Range). Use existing metadata APIs/tools; no full download or new dependencies. If snapshot differs, do not map historical offsets to it; use code inspection and a synthetic fixture to establish mechanism instead. Do not spend the session recovering old snapshots.

Choose a design after this narrow trace. The following requirements are a target architecture, not an instruction to invent APIs or assume all named classes exist. Reuse existing masks, column readers, fetchers, buffer ownership and scheduling primitives wherever possible. A real internal redesign is authorized if necessary to satisfy physical deferral safely.

## 4. Required execution behavior

### A. Correct spatial predicate planning

Inspect Predicate.Spatial.BboxIntersects and its compilation/evaluation. Resolve GeoParquet covering metadata to actual physical leaf paths; do not hardcode bbox names. For envelope-overlap semantics, a trustworthy covering can evaluate inclusive overlap using xmin <= query.xmax AND xmax >= query.xmin AND ymin <= query.ymax AND ymax >= query.ymin. Use native CRS, axis order, dimensions and numeric types correctly. Reject incompatible CRS or use existing reprojection behavior. Respect null, NaN, invalid/inverted bounds and existing empty geometry semantics. Do not silently discard rows with missing/untrusted covering if existing semantics require geometry fallback. Metadata statistics are conservative pruning, not exact row predicates. Do not confuse envelope overlap with exact geometry intersection. If the contract requires exact geometry, covering is a conservative candidate stage and exact geometry evaluation remains required for surviving rows. Preserve residual filters, including GeoTools filters that cannot be translated. Do not introduce false negatives or remove residuals merely to improve performance. Preserve the implicit geometry fix and multiple-geometry mapping.

### B. Predicate-first scan plan

Represent the physical dependency sets for cheap predicate stages, expensive predicate stages, output columns and residual-filter columns. Use leaf paths for nested columns; preserve required definition/repetition levels and dictionary dependencies. Evaluate row-group statistics first, then cheap selective predicates (e.g. enum/equality and bbox covering), then expensive predicates only on surviving candidates where supported. For AND, intersect masks and short-circuit empty masks. For OR/NOT, preserve full boolean/null semantics; do not apply AND-only short-circuit logic incorrectly. Unsupported predicates retain existing correct evaluation. Do not claim arbitrary tags map functions can be pushed down unless implemented correctly. Avoid duplicated fetch/decode for columns shared between stages. Preserve ordering, limits and offsets; do not apply limit before residual filters when that changes results.

### C. Physical late materialization (mandatory)

Separate physical acquisition of predicate chunks from output-only chunks. Logical projection or skipping decode after downloading payload is insufficient. For each candidate row group:

1. Prune from metadata where possible.
2. Acquire only columns needed for the first predicate stage.
3. Evaluate and retain the row-selection mask with original row indices.
4. If empty, release resources and advance without requesting output-only or later predicate chunks.
5. Otherwise evaluate remaining required predicates, acquiring their chunks only when needed.
6. If final mask is nonempty, acquire output-only chunks and materialize selected rows. Reuse already loaded chunks where possible.
7. Release all resources deterministically, including on early close, exceptions and cancellation.

For IDs-only envelope queries with valid covering, geometry and tags should not be physically read unless required by a documented residual or semantic fallback. For complete-feature queries, geometry must be read for matching groups; do not promise zero geometry IO when actual results require it. Chunk-level late materialization is the required baseline; page-level selective reads may be a follow-up if page indexes and encoding permit, not a mandatory redesign in this iteration. Maintain row alignment across nested/repeated columns, dictionaries, page boundaries, batch sizes and masks. Do not retain all candidate groups in memory.

### D. Prefetch and concurrency

Revisit the previous blanket MaskedScan prefetch disablement in ReadResources. Prefer bounded predicate-stage prefetch, with payload fetch scheduled only after nonempty selection and actual demand. Reuse existing parallel decode for useful work; preserve unfiltered scan behavior. Bound in-flight bytes and groups using existing resource budgets, not merely task count. Ensure no speculative payload for rejected groups, no unnecessary payload after limit/close, no orphan futures, deadlocks, buffer reuse races or memory leaks. If restoring safe filtered prefetch requires excessive unrelated work, retain a correct bounded synchronous filtered path and explicitly explain the tradeoff; do not leave a half-implemented async path. Do not simply revert to eager prefetch.

### E. Range cache and remote reads

Inspect exact-range cache admission, maximum entry weight, partition budgets, delegate identity and lifecycle only as relevant to recurring ranges. Quantify why repeated requests miss if code/config provides evidence. Do not blindly increase heap/cache or cache every 150 MB range. Avoiding unnecessary reads is primary. If a small independently justified cache defect remains, fix it in a separate logical change, with bounded memory and correct version-aware identity; otherwise report concrete configuration or follow-up. Do not merge disjoint ranges into huge enclosing reads. Preserve fallback when multi-range is unsupported. Mutable-object consistency (ETag/If-Match and cache invalidation across daily planet updates) is a separate issue; do not weaken it or expand this task into a remote-versioning redesign.

## 5. Correctness and bounded validation

Implement focused regression tests alongside the code, preferably using existing synthetic fixtures and a recording/counting RangeReader. No remote integration tests or full suites. Test physical ranges, not only decoded values or elapsed time. At minimum cover:

- Empty mask: zero output-only chunk reads, including a deliberately large payload column.
- Nonempty mask: correct selected rows and required payload read; shared predicate/output columns not fetched redundantly.
- Covering-based IDs-only BBOX: no geometry payload reads when semantically unnecessary; boundary touch, null/invalid covering and geometry fallback.
- Combined BBOX AND type predicate: correct masks, early rejection; OR/NOT and residual behavior preserved.
- Nested/repeated columns and dictionary encoding, row alignment across batches; use existing fixtures rather than building a new framework.
- Limit/early close and failure cleanup; no speculative payload for rejected future groups.
- Unfiltered scan unchanged and implicit/explicit default geometry equivalence preserved.

Run only the newly added or directly affected focused tests if practical (one targeted invocation, no suite expansion); compile affected modules with Java 25. If existing test infrastructure makes targeted execution impractical, compile and report tests not run rather than spending time on build-system repair. Suggested compile command (adjust to actual module names):

```sh
./mvnw -pl parquetry-core,integrations/parquetry-geotools -am -DskipTests compile
```

If Tileverse must change, compile only its affected modules and necessary dependencies. No automatic deployment. Compilation success alone is not proof of correctness or performance.

## 6. Manual integration acceptance (developer runs, not agent)

Use the same snapshot and configuration, record ETag/length, versions, first and repeated timings, range counts/lengths, errors and result equality. Keep WMS and WFS caches distinct. Commands:

```sh
BASE='http://localhost:9090/geoserver/cloud/test'
LAYER='test:planet-latest.osm'
BBOX='-59.135,-37.325,-59.125,-37.315'
wfs() {
  curl -sS --max-time 300 -G "$BASE/wfs" \
    --data-urlencode 'SERVICE=WFS' --data-urlencode 'VERSION=1.0.0' \
    --data-urlencode 'REQUEST=GetFeature' --data-urlencode "TYPENAME=$LAYER" \
    -w 'HTTP: %{http_code}\nTime: %{time_total}s\nSize: %{size_download}\n' "$@"
}
wfs --data-urlencode "CQL_FILTER=BBOX(geometry,-140.005,-30.005,-139.995,-29.995) AND osm_type = 'node'" --data-urlencode 'PROPERTYNAME=osm_type,osm_id' -o /tmp/pacific-v3.gml
wfs --data-urlencode "BBOX=$BBOX" --data-urlencode 'PROPERTYNAME=osm_type,osm_id' -o /tmp/tandil-v3-ids.gml
wfs --data-urlencode "CQL_FILTER=BBOX(geometry,$BBOX) AND mapGet(tags,'highway') = 'secondary'" -o /tmp/tandil-v3-secondary.gml
wfs --data-urlencode "BBOX=$BBOX" -o /tmp/tandil-v3-full.gml
wfs --data-urlencode "BBOX=$BBOX" --data-urlencode 'MAXFEATURES=10' -o /tmp/tandil-v3-limited.gml
curl -sS --max-time 300 -G "$BASE/wms" \
  --data-urlencode 'SERVICE=WMS' --data-urlencode 'VERSION=1.1.1' \
  --data-urlencode 'REQUEST=GetMap' --data-urlencode "LAYERS=$LAYER" \
  --data-urlencode 'STYLES=' --data-urlencode 'SRS=EPSG:4326' \
  --data-urlencode "BBOX=$BBOX" --data-urlencode 'WIDTH=512' \
  --data-urlencode 'HEIGHT=512' --data-urlencode 'FORMAT=image/png' \
  --data-urlencode 'TRANSPARENT=true' -o /tmp/tandil-v3-wms.png \
  -w 'HTTP: %{http_code}\nTime: %{time_total}s\nType: %{content_type}\n'
```

Repeat each query. Check ServiceException, counts, compound identities, content hashes (same snapshot/order) and valid visible map with suitable style. Expected Pacific zero, Tandil 982. Hash differences require semantic comparison, not automatic rejection if order changes legitimately. Primary acceptance: eliminated unnecessary large payload reads for zero-result and IDs-only queries, preserved results, no major regression on limited/unfiltered scans. Aspirational warm targets: Pacific and IDs <1 s, secondary <2 s, full <5 s, WMS <2 s; not guaranteed, especially for cold remote reads and huge matching geometries. Report remaining bytes and reason. Do not mask failures by increasing WMS timeout or enabling GeoWebCache. GWC is the subsequent experiment.

## 7. Resource budget and final handoff

Use a bounded source trace and one coherent implementation pass, not repeated speculative patches. Prefer existing abstractions; no broad refactor, new framework, external literature search or exhaustive profiling. Aim for roughly 10–15 minutes of active agent work as a soft budget, not a guarantee; if a fundamental blocker or substantially larger redesign emerges, report the precise blocker and completed safe work rather than consuming unlimited credits. Do not stop merely because the change touches several internal classes. Do not claim completion if physical deferral is still absent. Add concise DEBUG/metrics using existing logging conventions if needed to distinguish candidate groups, empty masks, predicate/payload bytes and cache behavior; avoid per-row logging.

Final response must state: confirmed root cause(s) with file/method references; design and actual changed files; what happens to previous ReadResources patch; physical range evidence from focused tests or explicit absence thereof; correctness safeguards; compile/test commands and results; remaining limitations (including exact spatial semantics and cache issues); integration artifacts/modules required for developer deployment. Separate verified facts from hypotheses. Stop after this handoff. No commit/push/deploy.
