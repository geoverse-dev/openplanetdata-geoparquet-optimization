# Engineering history

This chronology reconstructs the OpenPlanetData OSM GeoParquet initiative from
repository history and recovered evidence. Dates are exact when an artifact or
Git revision records them; otherwise the entry is explicitly approximate.

## 10–11 December 2026 — producer investigation

Regional experiments evaluated the physical organization of OpenPlanetData OSM
GeoParquet. Monaco provided the first compact integrity and layout probe.
Uruguay experiments then compared baseline, Hilbert and Morton ordering, several
row-group sizes, and segregation thresholds for geometries with broad bounding
boxes. The recovered `report.json`, query, row-group and ranking files preserve
the measurements; generated Parquet/PBF inputs remain external.

The selected Phase I proposal retained the logical record set, WKB geometry,
ZSTD compression and the target row count while ordering bbox centers by Hilbert
key and moving geometries spanning more than one degree to the end. Argentina
served as the larger regional validation. The historical report records a file
size reduction from 1,204.09 MB to 1,086.09 MB and a candidate-byte reduction
from 401.54 MB to 132.43 MB for its measured workload. Raw Argentina result
bundles have not been recovered, so these values are supported by the report,
not by raw files in this repository.

## 11–14 December 2026 — upstream producer contribution

The proposal was submitted as
[openplanetdata-osm#15](https://github.com/openplanetdata/openplanetdata-osm/pull/15).
The PR head was `73219a73f01b5c95a60e10e609bff91c57472d20`; upstream
merged it as `454e8281cc9c227dbbda559e1b240943316f2919` on
14 December. Follow-up commits made regional subsets inherit planet ordering,
handled NaN bboxes, retained DuckDB insertion-order settings, and capped row
groups at approximately 256 MB. The reported global size changed from about
205.8 GB to 186.7 GB. This global size result was reported by the producer
workflow; the regional latency improvements were not independently repeated as
a paired old/new planet experiment.

## 15 December 2026 — global reader benchmark

The executable benchmark was extended to the public OpenPlanetData planet. The
historical run snapshot recorded 186,757,488,876 bytes, ETag
`"73e25d0a3734ca638003768218ee1342-5566"`, and Last-Modified
`Tue, 15 Dec 2026 05:07:48 GMT`. DuckDB rows, DuckDB Arrow, Parquetry and
parquet-java used a common physical bbox contract and canonical result hashes.

Recovered runs cover IDs, complete features and thematic filters. Four-reader
warm medians were approximately 35 ms for Parquetry IDs, 313 ms for Parquetry
features, 0.9–1.4 s for DuckDB configurations, 49.8 s for parquet-java IDs and
282.5 s for parquet-java features. These are comparisons of complete
configurations, not isolated decoder speed: Parquetry used a 4 GiB data cache
with a 512 MiB cacheable-read threshold, while parquet-java had no equivalent
cache. All recorded four-reader comparisons matched canonical results.

The implementation was merged into benchmark `main` by PR #4 as
`015d73ebf786ae898513a0830c0a186de629b427` on 22 December. Historical
run manifests identify the earlier repository baseline as `01a3a9f...` with a
dirty working tree; that state must be disclosed when interpreting the runs.

## 18–19 December 2026 — GeoServer Cloud and Parquetry

GeoServer Cloud exposed the planet through WFS/WMS and later GWC/WMTS. Initial
remote requests revealed large cold-read costs and repeated geometry acquisition.
Parquetry work progressed through external covering resolution, predicate-first
staging, late materialization, retained chunks, ordered concurrency, MAP
predicates, thread-safety fixes and restoration of upstream planning behavior.

The preserved version markers are upstream baseline `a695f4b...`, V6.3
`eec93b2...`, and final V6.4 `896cd6f...`. V6.4 made `SINGLE_PASS` the
upstream-compatible default and retained `STAGED` as explicit opt-in. Confirmatory
JMH summaries did not demonstrate a material regression in the two analyzed
cases. The full reactor was not green: `ExtentFilterParityIT` also failed against
the upstream baseline and remains documented rather than hidden.

Exploratory WFS evidence covered spatial scale, geographic jumps and warm
concurrency. The first 0.005-degree spatial request took 47.2 s, followed by
roughly 1.3–1.5 s requests in the same session. Geographic first requests ranged
from about 26 s to 92 s outside the already visited Tandil window. Warm
concurrency delivered similar aggregate throughput at levels 1, 2 and 4; this is
exploratory evidence, not production scalability certification.

## 19 December 2026 — final V6.4 service validation

The final recorded dataset identity was 186,885,240,700 bytes with ETag
`"ae9afe046605af577bdd47397f1ef292-5570"`. WFS, WMS and GeoWebCache used
the layer `test:planet-latest.osm`, style `test:osm-benchmark`, explicit physical
bbox covering, staged reads, 2 GiB cache, 256 MiB maximum cacheable read, 6 GiB
heap, 8 GiB container limit and 2 CPUs per service.

The combined validation recorded successful WFS/WMS requests and initial WMTS
HTTP 400 responses. An isolated retry after capabilities discovery recorded HTTP
200 and warm tile hits. The cause of the initial 400 responses was not
established. Sequential “first” requests are not necessarily independently cold.

## 22 December 2026 — consolidation and final decisions

V6.4 was accepted for the completed scope with its documented limitations. A3
selective WKB page acquisition was deferred pending producer-side evidence.
Phase II was defined as an independent, not-yet-executed investigation of smaller
row groups, byte limits, large-geometry grouping, covering/index availability and
WKB page sizing. No Phase II dataset or result exists.

## 22–24 December 2026 — Phase II Uruguay research

The maintained Phase II tooling generated and validated Uruguay row-group
candidates with DuckDB 2.0.0 and metered their remote reads through an
instrumented local Range server. A canonical row-group screen on 22 December
observed lower feature traffic with smaller row groups but higher ID-read
overhead and selected no production layout. Subsequent paired GeoParquet 1.1
`rg64/rp4096` noindex/indexed candidates and a full reader matrix were run on
23 December. That matrix exposed a benchmark-adapter limitation: Parquetry's
legacy transport serialized one HTTP request per range, and the adapter did not
delegate batched range reads.

On 24 December the benchmark adapter gained explicit generic transport profiles
(`single-sequential`, `coalesced`, `coalesced-parallel-N`), bounded parallel
execution, strict Range response validation and logical-vs-wire/coalescing/
overfetch/cache counters. The Phase II scripts and Make targets recorded those
profiles and reran the three candidates across four profiles with zero result
mismatches. Coalescing reduced HTTP requests by roughly 5–9x on the many small
ranges of indexed candidates at modest overfetch; bounded parallelism lowered
latency without changing wire traffic. The legacy PageIndex slowdown was thus
largely transport-induced, although indexed candidates still lagged noindex
controls under improved transport. Cache-on repeated reads showed much lower
wire traffic and a different interactive ranking, so that case remains
separate. No producer pipeline, PageIndex, row-group or A3 decision followed.
The 23 December legacy outputs remain preserved as evidence for the legacy
sequential transport only.
On 24 December 2026 the combined scope matrix repeated the full 12-candidate
deduplicated set across all three transports and both cache modes with explicit
DuckDB cache settings. Parquetry cache-off latency improved dramatically with
coalescing and bounded parallelism, making it competitive with DuckDB while
preserving the earlier rejection of PageIndex and of page-size variants that
lagged their noindex controls. Cache-on measurements were kept as a separate
repeated-query scenario, including a DuckDB residual re-fetch caveat for `rg32`.
No producer pipeline change or layout adoption followed; the next step is a
smaller pre-registered candidate set isolating row groups, GeoParquet
covering/version and page size without PageIndex.

## 27–28 December 2026 — OSM controlled profile matrix (A5)

A controlled 252-job reader matrix ran on the pinned 2026-12-27 `planet-latest`
snapshot (187,145,348,219 bytes). Seven workloads, including new 500 m and 250 m
ground-square tile queries, were measured for IDs and complete features across
DuckDB rows/Arrow, Parquetry with three transports and parquet-java under three
cache profiles. All jobs completed with zero failures and 9,894/9,894
cross-reader validation matches; 13 early cache-contaminated attempts were
archived and retried clean. Cold cache-off Parquetry coalescing led selective ID
reads, DuckDB was competitive on complete features, and cache-on warm repeats
removed ID transfer bytes for DuckDB and Parquetry while wide feature reads
still exceeded cache bounds. The benchmark working tree was dirty at run time
(`de2ae82` base revision), the proxy used synthetic 30 ms / 500 Mbps controls,
and the shared upstream cache was warm in measured phases; the results are not
pooled with historical or Overture runs.
