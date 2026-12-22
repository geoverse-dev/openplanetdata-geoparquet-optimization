# Parquetry — Explicit spatial covering and predicate-first execution

## Assignment
Implement, test, build and deploy a backward-compatible spatial covering override in the local Parquetry / GeoServer Cloud workspace. Do not change OpenPlanetData, its publishing pipeline, its Parquet files or metadata. This is a generic reader capability, not an OSM-specific workaround. Inspect existing APIs first and reuse existing covering machinery wherever possible. Own the complete integration, not just a core API that GeoServer cannot configure.

## Evidence and reproduction
The current remote object is https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet (mutable URL). Snapshot observed 2026-12-18: ETag `"af9df5f9608efe44bf3c5c96f3e9d29a-5570"`, size 186867902326 bytes, 12493 row groups, 1531698693 rows. GeoParquet metadata version 1.0.0, primary geometry `geometry`, WKB, no covering declaration. Physical schema contains optional struct `bbox` with optional DOUBLE leaves xmin, ymin, xmax, ymax; osm_type string, osm_id int64, tags map, geometry binary. Do not assume this naming convention for other files.

WFS Pacific query `BBOX(geometry,-140.005,-30.005,-139.995,-29.995) AND osm_type = 'node'`, output osm_type,osm_id, returned zero features in 68.727 and 107.358 seconds after WFS restart. Five direct 1 KiB requests succeeded (206). Footer inspection by PyArrow mapped all six expensive ranges to complete geometry chunks:

| Row group | Offset | Compressed bytes | Rows |
|---|---:|---:|---:|
|12464|182630561363|138656843|46392|
|12465|182769452656|137469508|2760|
|12466|182907200374|143742047|2725|
|12475|184265411779|154708249|4096|
|12491|186411697191|139245170|2722|
|12492|186551147485|95343928|1978|

Total geometry 809165745 bytes; four bbox leaves together 1413501 bytes; osm_type 6771 bytes. Geometry/bbox ratio 572.46. These are compressed chunk sizes, not a guarantee of network or latency savings. Offsets apply only to this ETag. The previous day's remote HTTP 500 errors were independently reproduced with curl; do not confuse transport failures with correctness or performance of this change.

## Preserve existing work
Preserve the GeoTools default geometry pushdown fix and the current predicate-first two-phase execution in ParquetFileReader, ReadPlan and ReadPlanner. The latter has 30 reported passing focused tests, supports absolute row positions and nested/repeated output, and restores normal concurrency. Do not revert it or globally disable prefetch. Do not redesign Tileverse, cache, HTTP transport, GeoServer or the dataset. Avoid unrelated refactoring. Inspect current local diff and preserve user changes. No commit/push.

## 1. Focused source inspection
Trace BboxIntersects from FilterToPredicate through spatial predicate planning, covering metadata resolution, row-group pruning, physical projection, mask evaluation and payload fetch. Identify whether existing covering support is statistics-only or row-level, whether it already accepts overrides, and whether GeoTools BBOX translation is envelope-only or requires exact geometry semantics. Check actual current code, not assumptions from class names. Identify how datastore parameters reach core readers and how dataset/file identity is scoped. Report the exact cause of geometry being a phase-one dependency. Reuse existing APIs rather than introduce parallel implementations. If the existing API already provides the needed functionality, wire and complete it instead of inventing a new one.

## 2. Explicit covering configuration
Provide an opt-in, typed mapping per geometry column to four physical leaf paths. Conceptual example (illustrative, not prescribed API syntax):

```json
{"geometry":{"xmin":["bbox","xmin"],"ymin":["bbox","ymin"],"xmax":["bbox","xmax"],"ymax":["bbox","ymax"]}}
```

Support nested paths without ambiguous dot splitting where possible. Use the same internal representation as native GeoParquet covering. Expose a documented optional GeoTools datastore parameter or existing equivalent so the mapping is configurable per store/layer without patching the dataset. Make it usable through the actual GeoServer Cloud datastore configuration (UI if supported by existing parameter machinery, otherwise supported REST configuration). No hard-coded OSM column names or global defaults. Native valid metadata remains the default; explicit mapping fills missing covering. If explicit and native mappings conflict, reject with a clear error rather than silently override; identical mappings may be accepted. Validate all four distinct paths, supported numeric scalar types, non-repeated structure, geometry association, coordinate system/axis assumptions, and per-file schema compatibility. Reject malformed explicit configuration at open/configuration time with actionable messages. Preserve existing behavior when no mapping is supplied. Document that explicit covering is a trusted assertion that bounds conservatively contain the associated geometry, in the geometry's coordinate space; envelope-only replacement requires exact envelopes. Schema validation cannot prove this data invariant. Do not infer trust from names or GeoParquet file-level bbox.

## 3. Correct spatial execution
For valid finite non-inverted row envelopes, inclusive overlap is xmin <= queryMaxX AND xmax >= queryMinX AND ymin <= queryMaxY AND ymax >= queryMinY. Use existing CRS and axis handling, including existing antimeridian behavior; do not invent a new interpretation. Use covering statistics for conservative row-group pruning when safe. At row level, evaluate cheap covering leaves before WKB. Combine with other cheap predicates such as osm_type where supported. For null, missing, NaN, infinite, inverted or otherwise unusable bounds, preserve correctness by falling back to original geometry evaluation for unresolved rows; never silently discard potentially matching rows. Preserve null/empty geometry semantics. Do not assume conservative covering proves a positive exact match.

If the existing BboxIntersects contract is envelope intersection and the configured bounds are trusted exact envelopes, valid rows can be decided without WKB. If GeoTools BBOX or another predicate requires exact geometric intersection, covering is only a necessary-condition prefilter; evaluate the original geometry predicate on surviving candidates. Preserve residual filters and limit semantics. Do not replace INTERSECTS, WITHIN, CONTAINS, DWITHIN, DISJOINT, NOT or OR with unsafe envelope-only logic. Apply conservative boolean composition or retain existing fallback for unsupported expressions. In particular, negating a necessary condition is not generally a safe replacement for negating the original predicate. No changes to public spatial semantics. If the current pushdown already has a semantic discrepancy, document it and preserve/correct it within the narrow spatial path with targeted tests rather than expand scope silently.

## 4. Physical execution and concurrency
The physical first-phase projection must contain only required cheap predicate leaves when covering can resolve the spatial predicate. Do not leave geometry in that projection merely because the logical predicate references it. If exact geometry evaluation or invalid-bound fallback is needed, schedule geometry only after cheap candidate selection and only for groups with unresolved/surviving rows. Integrate with existing two-phase machinery; a staged refinement is permitted if necessary, with minimal internal changes. If a group has no candidates, no geometry chunk or exclusive output chunk may be requested, including via speculative prefetch. If output requests geometry, fetch only for groups with selected rows. Chunk-level fetch for surviving groups is acceptable without page indexes; do not promise per-row byte reads. Preserve original row positions, nested/repeated alignment, event semantics, resource closure, limits, cancellation and useful concurrency. Reuse shared predicate/output buffers if feasible within this focused change; do not introduce a separate cache redesign. Explicitly report remaining duplicate reads if any.

## 5. Focused tests and acceptance
Use small local synthetic Parquet fixtures with deliberately large WKB payload and instrumented range reader. Assert physical ranges/bytes, not just output rows. Cover:
- No covering configured: same existing results and fallback behavior.
- Native covering metadata and explicit equivalent: same results; invalid/conflicting mappings rejected; arbitrary nested names supported.
- Empty candidate mask with IDs-only and geometry output: zero reads overlapping geometry chunks and exclusive payload chunks, including future groups.
- Nonempty mask: correct IDs and geometries, absolute positions, nested/repeated output, inclusive boundaries, mixed groups, limits.
- Envelope false positives for exact geometry predicates: exact results preserved; WKB only for candidate groups. Invalid/null bounds and null/empty geometry: compare against original WKB path.
- Mixed AND/OR/NOT as applicable: no false negatives or false positives versus original predicate contract.
- GeoTools integration: datastore parameter reaches core, implicit and explicit geometry BBOX equivalent, no geometry payload for zero-candidate query, multiple geometry columns scoped correctly where supported.
- Existing focused late-materialization/default-geometry regressions and event/resource tests.

Use existing test conventions and fixtures. Run only affected focused tests and compile; no full suites or broad benchmarks. Report exact tests, failures and skipped tests. Do not claim acceptance from compilation alone. If a correctness test fails, fix before deployment. If a genuine architectural blocker prevents safe completion, report it explicitly rather than ship a silent semantic change.

## 6. Build and deploy locally
User authorizes local deployment in this assignment. Use Java 25 and the existing workspace build/deployment workflow. Inspect actual local compose project and existing artifact/image build instructions; do not guess paths or rebuild all repositories. Compile/test affected Parquetry modules, publish/install the updated core and geotools artifacts as required by the existing GeoServer Cloud build. Ensure both artifacts come from the same build. Rebuild only required local service image(s) using the established workflow; recreate WFS (and webui/config service only if needed to expose/persist the new parameter). Preserve volumes, catalog, security, unrelated services and existing configuration. Do not use down -v, prune, remote deployments, commits or pushes. Record old image/artifact identifiers and configuration for rollback. Configure existing store serving `test:planet-latest.osm` with the explicit geometry-to-bbox mapping above, using supported datastore configuration; preserve all other parameters. If credentials or unavailable deployment instructions block this, stop and give exact remaining commands, do not invent success. Verify running container actually contains updated artifacts and the mapping is active. WFS container previously `gscloud_datadir-wfs-1`, gateway localhost:9090; verify current names. Do not run WMS/GWC or full planet benchmark.

## 7. Minimal live smoke and handoff
Check HEAD ETag/size and one small direct HTTP range (206); if remote fails, report and defer live validation. Restart/recreate WFS as needed to avoid old snapshot state. Run one Pacific WFS request with explicit geometry BBOX and IDs-only output; capture elapsed time, XML validity, feature count, exceptions and range logs. User will run further tests. If it remains slow, identify whether geometry chunks still requested using current snapshot footer only (read final 8 bytes, then exact metadata range, validate ETag/Content-Range; never download planet). Do not use historical offsets on new ETag. Zero geometry bytes for groups whose cheap mask is empty is the key acceptance criterion; zero returned features alone does not prove all cheap masks are empty if exact refinement is necessary. Do not claim speedup if errors or incomplete responses occur. Avoid repeated live requests; one smoke is enough. If remote validation fails due to infrastructure, distinguish that from implementation failure.

```bash
curl -sS --max-time 180 -G 'http://localhost:9090/geoserver/cloud/test/wfs' \
 --data-urlencode 'SERVICE=WFS' --data-urlencode 'VERSION=1.0.0' \
 --data-urlencode 'REQUEST=GetFeature' --data-urlencode 'TYPENAME=test:planet-latest.osm' \
 --data-urlencode "CQL_FILTER=BBOX(geometry,-140.005,-30.005,-139.995,-29.995) AND osm_type = 'node'" \
 --data-urlencode 'PROPERTYNAME=osm_type,osm_id' -o /tmp/pacific-covering.gml \
 -w 'HTTP: %{http_code}\nTime: %{time_total}s\nSize: %{size_download}\n'
```

## 8. Scope and final report
Keep source inspection and implementation focused; no broad audits, dependency upgrades or speculative optimizations. Prefer a coherent complete change over another isolated workaround. Report root cause, exact files and API/parameter syntax, trust/CRS semantics, physical test evidence, tests/build results, deployed image/artifact identity, store configuration and rollback, live smoke result and remaining limitations. If deployment or correctness is blocked, say so. Do not assert that 572x fewer bytes means 572x faster. Mutable-object consistency and HTTP error propagation are separate future work. No commits or pushes.
