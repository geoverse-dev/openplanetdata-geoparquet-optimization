# OpenPlanetData OSM Planet — Remote GeoParquet Reader Benchmark

**Implementation specification for Codex** | v1.0 | 2026-12-15

## 1. Mission and scope

Extend https://github.com/geoverse-dev/geoparquet-reader-engine-benchmark with a reproducible, public-HTTPS benchmark of the optimized OpenPlanetData OSM planet. Reuse existing workload, reporting, validation, cache, resource and concurrency infrastructure where appropriate. Preserve the existing Overture benchmark, its commands, historical results and `bbox-v1` contract. Do not create a separate repository. Do not download the planet, mirror it, rewrite it, or require S3 credentials. Do not run expensive suites automatically during implementation or CI. Do not commit generated data, credentials or large reports. Do not push changes without authorization.

Questions to answer:
1. Can each reader open and selectively query the planet reliably?
2. What are the actual cold and warm latency, network traffic, memory and CPU costs?
3. Which reader/version/configuration is best for each workload, and are there regressions?
4. Can geographically bounded OSM thematic queries be served at useful interactive latencies?
5. What bottlenecks remain: footer, spatial pruning, large geometries, transport, decoding, tag filtering, materialization or concurrency?

This is a reader benchmark, not an end-to-end GeoServer benchmark. GeoServer CQL/WMS/WFS testing is a separate follow-up. Do not claim a measured improvement over the previous global layout unless an immutable copy of that layout becomes available.

## 2. Dataset and provenance

Public URL: `https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet`

Upstream optimization: https://github.com/openplanetdata/openplanetdata-osm/pull/15 ; merge `454e8281cc9c227dbbda559e1b240943316f2919`.

Observed HEAD on 2026-12-15: content length `186757488876`, ETag `"73e25d0a3734ca638003768218ee1342-5566"`, Last-Modified `Tue, 15 Dec 2026 05:07:48 GMT`. These are historical observations, not immutable dataset identifiers. Expected layout: Hilbert ordering of bbox centers, bbox extent greater than 1 degree segregated at end, nominal 122880 rows per group and configured 256MB byte target. Inspect actual footer; do not infer a strict compressed-byte cap from writer settings. Prior regional results and maintainer planet measurements are context, not new benchmark measurements.

### 2.1 Snapshot guard

`planet-latest` changes daily. Record URL, resolved URL, size, ETag, Last-Modified, UTC timestamps, schema and footer hash. Probe HEAD and a small bounded Range GET; require HTTP 206 and correct Content-Range. Reject full-object 200 responses before reading their bodies. Use strong ETag with If-Match on every range where supported; reject 412, inconsistent length/range or changed validators. Do not assume multipart ETag is a content checksum. Verify HEAD before/after each session and suite; mark runs invalid on change. For engines that cannot enforce conditional requests, explicitly label snapshot assurance weaker and do not claim atomic consistency. Prefer a versioned immutable URL if upstream supplies one. Do not combine results from different snapshots into a paired comparison. Store footer bytes/hash only if bounded and useful; never hash the entire object.

### 2.2 Schema inspection

Expected logical fields: `osm_type`, `osm_id`, `tags`, `bbox`, `geometry`. Inspect physical types, annotations, nullability, nested MAP representation, GeoParquet metadata, geometry encoding and CRS before running. Expected bbox leaves DOUBLE (not FLOAT), geometry WKB, tags map, ID numeric, osm_type categorical/string. Verify all; do not hardcode unverified physical representation. Distinguish missing, null, NaN and infinite bbox values. Report unsupported schema explicitly.

## 3. Existing repository audit and integration

Before editing, inspect README, Makefile, docs/METHODOLOGY.md, docs/THREE_ENGINE_AUDIT.md, scripts/env.sh, scripts/setup.sh, scripts/build-java.sh, scripts/run-r2-comparable.sh, scripts/run-validation.sh, python/query_contract.py, python/cache_profile.py, python/duckdb_r2_persistent_bench.py, python/duckdb_r2_arrow_bench.py, Java comparable/validation/concurrent/memory classes, both POMs, uv.lock, and tests. Record actual repository SHA. Current runner hardcodes three Overture S3 objects and requires credentials; current query contract uses string `id` and FLOAT bbox. Current Java comparable code uses physical bbox predicates (some older docs describe geometry predicates; trust audited code). Existing checksum and report infrastructure can be generalized without breaking old outputs. Existing Java Parquetry uses Java 25 preview; parquet-java/Hadoop uses Java 17. Preserve separate runtimes.

Suggested structure (adapt to repository conventions):

```text
config/osm/dataset.json
config/osm/workload-smoke.csv
config/osm/workload-spatial.csv
config/osm/workload-jumps.csv
config/osm/workload-thematic.csv
config/osm/reader-matrix.json
python/osm_query_contract.py
python/osm_duckdb_bench.py
java/.../OsmParquetryBench.java
java-parquet/.../OsmParquetJavaBench.java
scripts/run-osm.py
scripts/report-osm.py
scripts/build-osm-matrix.sh
docs/OPENPLANETDATA_OSM_BENCHMARK.md
results/osm/<run-id>/
```

Prefer shared helpers and adapters rather than duplicating every existing class. Keep public HTTP setup separate from credential-requiring env.sh. Existing commands must continue to work. Add documentation and offline tests.

## 4. Reader and transport configurations

Primary comparison: DuckDB/httpfs Python rows; DuckDB/httpfs Arrow (same engine, distinct materialization configuration); Parquetry with native Tileverse HTTP storage if available, cache on/off; Apache parquet-java with a seekable HTTP Range InputFile. Determine supported Tileverse HTTP API from exact dependency source. If unavailable, implement explicit RangeReader adapter, label it custom, and retain native S3 benchmark unchanged. Hadoop S3A is not a public HTTPS backend; do not fake credentials or claim equivalent S3A performance. For parquet-java implement InputFile/SeekableInputStream with correct seek, readFully, EOF and long offsets; reuse connections, bounded buffering and explicit close. Support objects >2 GiB. Do not silently fall back to full GET. Record buffer/read-ahead, cache capacity, connection pool, timeouts, retry policy and compression behavior. HTTP range requests must use identity encoding.

Separate two experiments: (A) realistic native reader configurations; (B) optional controlled transport with equivalent range/cache policy across compatible Java readers. Do not conflate native-system performance with decoder-only performance. DuckDB native HTTPFS remains its own configuration. Optional instrumented proxy may provide uniform wire counters but changes transport; label proxy runs separately and do not mix with direct runs. Record logical ranges, delegate reads, actual HTTP requests, payload bytes and retries as separate metrics. Unavailable metrics are null with reason, never estimated from another metric.

### 4.1 Version matrix

Discover and pin exact available versions, not floating latest. Initial candidates: DuckDB 1.4.4 (prior local experiment), repository uv.lock version, and current compatible release (2.0.0 is upstream producer version; verify reader availability); Parquetry historical `876687bc865fb3fc0526bd3c7d69d030db6a7d44`, previously tested `ffe7403e45c8df2f64ba283e9f1e7f37526d7c72`, current pinned main/release; parquet-java 1.17.0 (existing POM), one older and one newer compatible release if available. Record Tileverse BOM/storage versions, Hadoop, JDK, Python, Arrow, OS, JVM flags and dependency tree. Avoid duplicate versions. Keep matrix configurable; unsupported builds are reported, not silently substituted.

Use separate git worktrees and isolated Maven local repositories per Parquetry commit (snapshot coordinates collide), separate Python environments per DuckDB version, separate Java build artifacts/classpaths per version. Pin transitive snapshots where feasible and retain resolved artifacts or checksums. Audit historical API differences and use thin adapters; no semantic changes between versions. Known build pitfall: current Parquetry may need explicit `dependencies,parquetry-catalog` reactor selection and `-DskipTests` rather than `-Dmaven.test.skip=true` because test JARs are required. Resolve Tileverse storage dependencies from the actual BOM; do not blindly remove dependencies needed for native transport. Verify each build with local fixture and remote smoke before matrix execution. Record failures with logs and stage.

## 5. Query contracts and correctness

Introduce `osm-bbox-v1`, separate from existing `bbox-v1`. Inclusive physical bbox intersection:

```sql
bbox.xmin <= :maxx AND bbox.xmax >= :minx
AND bbox.ymin <= :maxy AND bbox.ymax >= :miny
```

Use DOUBLE parameters in every reader, physical predicate pushdown where available. Define valid finite bbox semantics explicitly; exclude null/nonfinite/inverted bboxes consistently, and distinguish pushdown candidate predicate from residual validation. Split antimeridian-crossing query windows into two non-crossing boxes and deduplicate by composite key if supported; otherwise reject such windows explicitly in v1. No reprojection. BBOX overlap is not exact geometry intersection. Optional exact intersection must be a separate contract with consistent geometry library semantics and invalid-geometry policy; never compare exact and bbox counts as equal.

Operations:

| Name | Required output/consumption |
|---|---|
| metadata | open footer, schema, row group count; no feature scan |
| ids | consume osm_type and osm_id for all matching rows |
| geometry | consume IDs, physical WKB and bbox |
| tags | consume IDs and complete tags map |
| features | consume IDs, bbox, WKB and tags |
| thematic | bbox plus specified tag predicate, consume same selected columns across readers |

No LIMIT on matched rows in comparable measurements; workload limit means number of windows. No count-only shortcut in materialization tests. Optional count-only operation separately labeled. Explicitly report physical projection and predicate, pushdown/residual placement and whether tags/geometry are decoded before filtering. Do not claim MAP predicate pushdown without evidence. For DuckDB disable automatic geometry conversion when comparing physical WKB. If native Arrow output differs, normalize logically and record conversion cost.

### 5.1 Canonical validation

Identity is `(osm_type, osm_id)`, not osm_id alone. Canonical type string and signed 64-bit ID with explicit null framing; UTF-8 strings with length prefixes; WKB bytes unchanged; bbox IEEE754 binary64 big-endian, define canonical NaN and signed zero handling; maps sorted by UTF-8 key bytes, explicit null vs empty map and null values, duplicate-key policy fail or explicitly normalize consistently. Use versioned canonical encoding with shared test vectors in Python and Java. Validate row count, null/duplicate identity counts, order-independent ID multiset hash and projected content multiset hash. Prefer SHA-256 over sorted canonical row digests; for large result sets use bounded external sorting or a documented streaming multiset digest plus strict fixture checks. Never retain entire planet in memory. Separate query/materialization time from validation/checksum time, and report total. Validation failures invalidate comparisons; do not discard them from report. Cross-check selected small windows with independent DuckDB SQL and exact IDs where feasible. Test boundary equality, DOUBLE precision, empty results, nulls, map ordering, duplicate numeric IDs across OSM types, large IDs and invalid bboxes. For thematic queries use identical semantics across engines.

## 6. Workloads

Commit deterministic CSVs with name, minx,miny,maxx,maxy, region, density, scale and optional theme. Use WGS84 longitude/latitude; document widths in degrees (not equal physical areas). Initial centers (approximate): Tandil (-59.13,-37.32), Buenos Aires (-58.38,-34.60), rural Pampas (-63.5,-36.5), Patagonia (-69.5,-45.5), Zurich (8.54,47.37), Sydney (151.21,-33.87), Paris (2.35,48.86), London (-0.13,51.51), New York (-74.0,40.71), Tokyo (139.69,35.68), Nairobi (36.82,-1.29), rural Australia (135,-25). Include sparse/ocean window as diagnostic, not assume zero due to large geometries. Record exact bbox coordinates in outputs. Zurich/Sydney centers are proposed; obtain Laurent's exact windows before claiming direct replication of PR results.

Smoke: Tandil small, Buenos Aires small, rural Patagonia small; width 0.01 degrees, ids first, then geometry/features only after budget check. Spatial: 12 centers x 3 widths (0.01, 0.05, 0.25 degrees) = 36 windows. Optional extended 0.5, 1, 5 degree windows, disabled by default. Preserve original Tandil workload as a historical reference where useful. Geographic jumps: Tandil -> Buenos Aires -> Zurich -> Sydney -> Tokyo -> Tandil; record cache reuse and eviction. Repeated same bbox, adjacent/panning windows, distant jumps, return to previous window. Generate deterministic order and record seed; rotate reader order across repetitions to reduce network/time bias.

### 6.1 Thematic queries

Use spatial predicate AND map predicates with missing/null key yielding no match. Initial themes:

| Theme | Logical predicate |
|---|---|
| secondary roads | tags['highway'] = 'secondary' |
| primary roads | tags['highway'] = 'primary' |
| buildings | key 'building' exists |
| schools | tags['amenity'] = 'school' |
| hospitals | tags['amenity'] = 'hospital' |
| railways | key 'railway' exists |
| forests | tags['landuse'] = 'forest' OR tags['natural'] = 'wood' |
| administrative boundaries | tags['boundary'] = 'administrative' |

Key existence is not equivalent to non-null value; define explicitly. Use DuckDB map_extract_value/map_contains or verified equivalent; Java native map decoding or residual evaluation. For GeoServer the motivating CQL is `mapGet(tags,'highway') = 'secondary'`, already tested by project owner. Do not require GeoServer to execute this suite. Compare bbox-only features, bbox+theme IDs, bbox+theme features; report selectivity and whether geometry is read for rejected rows. Optional two-stage late materialization is a distinct optimization experiment, not baseline. Never run an unbounded global thematic scan by default. Administrative boundaries and large relations are particularly useful stress cases.

## 7. Footer and pruning diagnostics

Fetch metadata only, using bounded range reads. Record footer size, GeoParquet version, schema, CRS, geometry types, total rows, group count, per-group row count, compressed/uncompressed bytes, per-column chunks and bbox leaf statistics. Produce distributions p50/p95/p99/max and spatial extent distributions; inspect tail groups, large geometry concentration, missing/nonfinite stats and global-spanning groups. Compute conservative candidate row groups for each window using xmin minimum, xmax maximum, ymin minimum, ymax maximum. Missing/invalid statistics => retain candidate, not prune. Report candidate rows, total compressed bytes and projected-column compressed bytes separately. These are estimates, not measured network bytes. Compare with actual row groups/pages skipped if engine exposes reliable counters. Analyze contribution of tail groups to candidate bytes and latency. No full geometry scan needed. Do not assume configured 256MB means every group compressed size <=256MB.

## 8. Execution lifecycle and performance methodology

Separate initialization/footer latency, first query in fresh process, persistent warm session, same-window repeat and geographic jump. Fresh process does not guarantee cold CDN/OS/network caches. Use explicit cache profiles and capacities; no global OS cache dropping. Record cache hits/misses if available, bytes below cache, actual HTTP traffic where measurable. Warmups not included in measured query statistics; record their traffic separately. Use monotonic clocks; record time to first row, time to last row, checksum time and total where available. Measure CPU process time, RSS peak, JVM heap/direct buffers/GC, DuckDB memory metrics where available. RSS is not heap. Report sampling interval and units. Record failures, timeouts, HTTP status, retries and partial traffic. Use bounded retries; restart failed sessions rather than mixing partial measurements. Never silently retry within reported latency without recording it.

Default smoke 1 repetition; quick 3 independent repetitions, full 5. Report median, mean, min/max, p95/p99 with sample counts; flag low sample percentiles as descriptive only. Report per-window paired ratios before aggregating; distinguish median of ratios from ratio of medians. Include uncertainty or range across independent runs. Do not pool cold and warm, cache profiles, different snapshots, or different transport configurations. Record hardware, network context, threads, memory cap, runtime and workload hash. No claim of statistical significance from single trials.

Concurrency is opt-in after correctness and sequential tests. Levels 1,2,4 initially; 8 optional. Closed-loop fixed total queries, same deterministic sequence across readers, warm/mixed/first-access scenarios, shared reader only if thread safe. Record QPS, p50/p95/p99, errors, RSS, bytes, queue vs service time. Start with 12 total queries per level, not per worker. Do not run all versions concurrently against public endpoint. Respect upstream rate limits; stop on repeated 429/503, honor Retry-After. Stress 500/1000 only explicit opt-in and preferably on authorized infrastructure.

## 9. Safety and resource budgets

Public endpoint is shared infrastructure. Default sequential reader sessions, low concurrency, configurable request rate, timeouts and cumulative network budget. Proposed smoke cap 2 GiB per suite, quick 20 GiB, extended explicit user budget; metadata cap 128 MiB. These are conservative operational defaults, not expected usage. Require `ALLOW_LARGE_RUN=1` for extended/concurrency or raising budgets substantially. Enforce actual transferred bytes where instrumentation supports it; for native engines without hard byte counters use bounded projected-byte preflight, process timeout and clearly label budget as estimated/not enforced. Do not claim hard network cap if not implemented. Abort before next query if budget exhausted; for controlled adapters abort before range exceeding cap. Bound cache and memory; default JVM heap 4 GiB, DuckDB 4GB, threads 4, configurable. Use no disk caching by default unless explicitly bounded. Avoid whole-file GET, full-table scans, huge result materialization, and accidental `make data`. Add cancellation and cleanup of child processes. No automatic cloud costs or uploads.

## 10. Make interface

Implement targets with documented environment overrides. Names below are required public interface; internal architecture flexible.

```bash
make osm-check          # tools, local config, schema/HTTP capability probe
make osm-build          # build selected reader configurations
make osm-test           # offline fixture/contract/transport tests
make osm-metadata       # footer + pruning report only
make osm-smoke          # three readers, tiny windows, correctness gate
make osm-quick          # bounded sequential comparison
make osm-spatial        # full configured spatial workload
make osm-thematic       # bounded thematic workload
make osm-cache          # repeat/pan/jump/cache experiments
make osm-memory         # resource diagnostics
make osm-concurrent     # opt-in concurrency
make osm-versions       # selected version matrix, smoke gate per version
make osm-report         # regenerate reports from existing run, no network
make osm-suite          # check + smoke + metadata + quick + thematic + cache + report
make osm-package        # archive manifests, CSVs, reports, bounded logs
```

`osm-suite` must not implicitly run full spatial, matrix, concurrency or stress. All expensive targets require explicit budget and pass smoke for same snapshot/config. `osm-report` and `osm-package` must be offline. Example desired invocation (implement, not existing commands):

```bash
make osm-build
make osm-test
make osm-smoke READERS=duckdb,parquetry,parquet-java
make osm-quick REPEATS=3 THREADS=4 MAX_TRANSFER_GIB=20
make osm-thematic THEMES=secondary_roads,buildings REPEATS=3
make osm-versions MATRIX=config/osm/reader-matrix.json MAX_TRANSFER_GIB=20
make osm-report RUN_DIR=results/osm/<run-id>
make osm-package RUN_DIR=results/osm/<run-id>
```

Support URL, READERS, MATRIX, WORKLOAD, OPERATIONS, THEMES, REPEATS, WARMUPS, THREADS, MEMORY, JVM_HEAP, CACHE_MODE, CACHE_BYTES, LEVELS, MAX_TRANSFER_GIB, QUERY_TIMEOUT, RUN_DIR, ALLOW_LARGE_RUN, SEED. Validate values and print resolved plan before execution. Unique run directories; refuse overwrite unless explicitly requested. Support resume only if manifest/snapshot/config match, with completed session tracking. Never reuse stale output as current results. Nonzero exit on correctness failure, snapshot change, unsupported requested config or incomplete required suite; retain partial results.

## 11. Outputs and reports

Each run directory contains:

```text
manifest.json
plan.json
schema.json
row_groups.csv
pruning.csv
trials.csv
validation.csv
http_requests.csv       # where measurable
resources.csv
failures.csv
summary.csv
version_comparison.csv  # when applicable
report.md
report.html
logs/
```

Manifest: dataset identity/guard level, start/end UTC, repo SHA/dirty status, reader/version/dependency/runtime, machine, workload hash, configuration, budget, measurement limitations, completion status. Trials: run/session/query/repetition, reader/version/transport/cache, phase, operation/theme, bbox, result rows/checksums, open/first-row/read/materialize/validation/total ms, CPU/RSS, delegate calls/bytes, HTTP calls/bytes, retries, status, error. Units in column names; unavailable values null. HTTP log includes range, status, returned bytes, elapsed, session/query attribution and retry, no secrets. Distinguish init traffic from query traffic. Resource metrics with units and sampling interval. Validation includes expected/actual counts, checksums, nulls/duplicates, mismatch details and reference config. Summaries include success/failure counts and snapshot/config grouping.

Report automatically in Markdown and self-contained HTML (offline, no CDN), with tables and charts: dataset/footer profile; candidate bytes by location; cold/warm latency by reader and operation; actual network bytes and request counts where comparable; cache/panning/jumps; thematic selectivity and materialization; CPU/RSS; version regressions; concurrency throughput and tail latency if run; correctness and failure matrix; methodology and limitations. Include raw-data links and exact reproduction commands. Optional PDF later, not required. Never hide failed runs or rank incompatible configurations together. Show baseline version and paired relative change for version comparisons. Flag regression candidates (proposed threshold >20% median latency increase on same workload/config with >=3 repetitions), not proof of regression. Include configurable interactive latency bands (<=1s, 1–3s, 3–10s, >10s) as descriptive project targets, not SLA. Explicitly answer whether cold/warm thematic reads appear viable and what remains to test in GeoServer. Package only bounded logs and reports, not datasets or secrets.

## 12. Offline tests and acceptance criteria

Create small synthetic OSM-like GeoParquet fixture with DOUBLE bbox, WKB, MAP tags, composite IDs, nulls, duplicate numeric IDs across types, boundary matches, sparse windows and multiple row groups. Include large offsets via mock transport rather than huge files. Use local HTTP Range test server with 206, 200 ignored-range, 416, truncated body, ETag change/412, retries, timeouts and connection reuse tests. Test long seek offsets, readFully and close, byte counters, budget abort and snapshot guard. Cross-language canonical hash vectors. Verify pruning conservatism for missing stats. Test reports with synthetic failures/missing metrics and mixed snapshots. Run existing Overture contract tests unchanged. CI offline only by default; optional manual remote smoke with budget.

Acceptance gates:
- Existing benchmark commands/contracts remain compatible.
- All selected readers build or report explicit unsupported status.
- Public HTTP access works without credentials, no full-object download.
- Same physical BBOX semantics and projected content across comparable configurations; smoke counts and checksums agree.
- Snapshot identity checked; changed snapshot invalidates comparisons.
- Measured vs estimated bytes clearly distinguished; no fabricated counters.
- Reproducible manifests, unique outputs, report regeneration and archive targets work.
- Version matrix isolates dependencies and records exact versions.
- Budget/timeout safeguards tested; expensive suites opt-in.
- Report includes errors, caveats, actual transport and cache configuration.

## 13. Implementation sequence for Codex

Phase 0: audit repository and dependencies, document actual schema/transport APIs, propose minimal diff and identify blockers. Phase 1: dataset config, HTTP guard, offline fixture, canonical contract, DuckDB adapter, footer diagnostics. Phase 2: Parquetry and parquet-java adapters, local equivalence tests, remote smoke (only when user runs command). Phase 3: orchestrator, sequential spatial and thematic workloads, manifests, reports and packaging. Phase 4: cache/jump/memory and bounded concurrency. Phase 5: isolated version matrix and regression reports. At each phase run offline checks, document commands and limitations, keep changes reviewable. Do not fabricate benchmark results; user executes remote experiments locally. If a reader cannot support a required operation, report capability gap and continue only with explicitly comparable subset. Do not weaken correctness to make a benchmark pass.

## 14. Follow-up experiments (not mandatory for v1)

End-to-end GeoServer/GeoServer Cloud datastore opening, BBOX+CQL `mapGet`, WMS/WFS latency, thematic layer publication, rendering and concurrent requests; compare reader version used by actual GeoTools/GeoServer dependency tree. If old immutable planet becomes available, repeat same workloads on both layouts and separate layout effects from reader-version effects. Consider row-group tail optimization only after evidence from actual planet diagnostics. No change to upstream OpenPlanetData pipeline is requested by this specification.

## 15. Source references and assumptions

- Repository README, Makefile, Java POMs, query contract, comparable runners, validation and build scripts inspected in prior review of current main: https://github.com/geoverse-dev/geoparquet-reader-engine-benchmark
- Dataset: https://openplanetdata.com/datasets/openstreetmap/planet/
- Optimization PR: https://github.com/openplanetdata/openplanetdata-osm/pull/15
- Parquetry source: https://github.com/tileverse-io/parquetry

The proposed workloads, budgets, target names, version candidates and latency bands are design choices, not existing implemented capabilities or measured results. Exact current reader versions, native HTTP APIs, remote schema, footer characteristics and available metrics must be verified during implementation. No remote benchmark has been executed as part of writing this specification.
