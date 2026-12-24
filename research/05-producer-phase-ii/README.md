# Phase II — producer layout research

Goal: reduce cold remote WKB acquisition without changing Parquetry V6.4; defer A3 selective WKB page acquisition. Screen candidates with Uruguay and identical logical records, then validate only the winners at Argentina scale.

| Candidate | Rows | Approximate byte limit |
|---|---:|---:|
| Baseline | 122880 | 256 MB |
| A | 61440 | 128 MB |
| B | 30720 | 64 MB |
| C | 16384 | 32 MB |

Test independently: row group rows/bytes, broad geometry clustering, GeoParquet 1.1 covering, column/offset indexes, WKB page size, geometry-weight-aware grouping. Compare exact record multiset, schema, geometry fidelity, compression, footer, generation time/RAM/disk, HTTP requests/bytes and cold/warm latency. Use pinned snapshots and readers. A 50–75% remote traffic reduction is a proposed target, not a measured result.

## Executable Uruguay screen

The maintained preparation script downloads the published Uruguay country
subset, records its HTTP identity, obtains the same DuckDB 2.0.0 CLI used by the
producer, and creates four complete single-file alternatives. Generated
Parquet files, the DuckDB binary, spill data and manifests stay outside Git.

```bash
cd research/05-producer-phase-ii
make prepare WORK_DIR=/tmp/opd-geoparquet-phase2-uy
```

The download is approximately 131 MiB and is resumable. It never downloads the
planet. Existing complete inputs and candidates are reused unless the runner is
given `--force`. Every candidate is checked with symmetric `EXCEPT ALL` over
the complete logical record, including WKB geometry, before being admitted to
the manifest.

The row-group matrix is versioned in
[`config/uruguay-row-groups.csv`](config/uruguay-row-groups.csv). The initial
screen holds data pages at DuckDB's documented 100 MiB default target (encoded
as the required integer byte count in the CSV) so that
only row-group limits vary. Page-size candidates are a subsequent experiment
using the winning row-group layout; they are intentionally not mixed here.

The generated `manifest.json` records source URL, byte size, ETag,
Last-Modified, SHA-256, DuckDB version, configuration, generation time,
validation result, file hashes and basic physical layout. Paths in the manifest
are relative names rather than personal home directories.

No candidate is production code. A measured winner may later be expressed as a
pipeline configuration change in `openplanetdata-osm`, reviewed independently.

## Research-to-production boundary

The repositories represent consecutive stages and must not be updated in
parallel as though an experimental hypothesis were already a producer decision.

1. **Research and selection — this repository.** Generate regional candidates
   outside Git; preserve scripts, configurations, manifests and bounded result
   evidence here. Compare logical equivalence, physical layout, cold/warm
   behavior, HTTP traffic, file growth and producer resource cost with pinned
   DuckDB and Parquetry configurations. Record rejected alternatives as well as
   winners.
2. **Producer implementation — `openplanetdata-osm`.** Do not commit research
   notes, candidate matrices or speculative settings there. Only after the
   evidence identifies an accepted configuration, create a separate producer
   branch containing the minimal pipeline code and tests needed to generate it.
   Submit that implementation for upstream review and processing.
3. **Published-planet validation — reader benchmark.** After OpenPlanetData has
   generated and published a new planet object, pin its URL identity, ETag,
   size and Last-Modified value. Then use
   `geoparquet-reader-engine-benchmark` to repeat the applicable DuckDB and
   Parquetry workloads against the published object. This verifies the actual
   planet; regional candidate results are not substituted for that validation.

No Phase II result authorizes a producer commit by itself. The transition to
stage 2 requires an explicit decision recorded in this repository. The
transition to stage 3 requires an externally generated and published planet.

## Uruguay producer-candidate target

The production-faithful experiment starts from the published Uruguay OSM PBF,
not from an already generated GeoParquet. It extracts the pinned
`ohsome-planet` version, logical projection, relation correction, latest-status
filter and Hilbert order directly from a specified `openplanetdata-osm`
checkout. The producer repository is read-only; its commit is recorded in the
run manifest.

```bash
cd research/05-producer-phase-ii
make uruguay-gp11-pipeline \
  WORK_DIR=/tmp/opd-geoparquet-phase2-uy \
  PRODUCER_REPO=../../../openplanetdata-osm
```

The target downloads only the approximately 51 MiB Uruguay PBF, builds Ohsome
contributions with the producer-pinned release, executes the production logical
transformation and spatial ordering with DuckDB 2.0.0, then writes seven
single-file candidates:

- 30,720-row groups with 30,720, 4,096 and 2,048 maximum rows per page;
- 16,384-row groups with 16,384, 4,096, 2,048 and 1,024 maximum rows per page.

All candidates retain an 8 MiB page-byte target. The row-group-sized page caps
are controls with one bbox page per ordinary row group; smaller row caps create
progressively finer bbox page indexes. This avoids pretending that two byte
targets are distinct when the row cap already determines identical pages.

The final writer is pinned PyArrow with ZSTD level 6, Parquet data pages v2,
GeoParquet metadata version `1.1.0`, the native `bbox` covering declaration,
page checksums, `ColumnIndex` and `OffsetIndex`. A candidate is rejected unless
the bbox children expose column indexes, bbox and geometry expose offset
indexes, and a symmetric full-record comparison against the production-logic
staging file succeeds.

`uruguay-gp11-rewrite` remains only as a fast writer-capability diagnostic over
the published Uruguay GeoParquet. Its output must not be presented as a
producer-pipeline validation.

Generation and reader execution are separate targets so expensive benchmarks
are never implicit:

```bash
make uruguay-gp11-pipeline    # PBF -> indexed GeoParquet 1.1 + validation
make uruguay-gp11-duckdb      # generate/reuse, then controlled DuckDB reads
make uruguay-gp11-parquetry   # generate/reuse, then uncached Parquetry reads
make uruguay-gp11-all         # generation plus both reader suites
```

## Paired PageIndex comparison

The paired suite isolates the effect of PageIndex. It creates indexed and
non-indexed GeoParquet 1.1 files from the same sorted pipeline staging rows with
identical row groups, maximum rows per page, 8 MiB page target, compression,
checksums and covering metadata. Only `write_page_index` changes.

```bash
make uruguay-gp11-paired-prepare    # four files + physical/logical validation
make uruguay-gp11-paired-duckdb     # paired DuckDB comparison
make uruguay-gp11-paired-parquetry  # paired uncached Parquetry comparison
make uruguay-gp11-paired-all        # preparation plus both readers
```

To compare the same paired files with DuckDB, the pinned modified Parquetry
commit and the official Maven Central release, run:

```bash
make uruguay-gp11-paired-reader-matrix PARQUETRY_RELEASE_VERSION=1.0-RC7
```

The three measured runners execute sequentially to prevent CPU and network
contention from distorting latency. They are reported together as three cases
in one `summary.csv`; Parquetry cache remains disabled for both variants. The
release adapter has isolated classes, classpath and Maven repository and does
not replace the pinned source build.

## Complete producer comparison

The final decision matrix compares three files with identical logical rows:

1. the producer-faithful GeoParquet 1.0 DuckDB baseline;
2. GeoParquet 1.1 RG64/RP4096 with bbox covering and no PageIndex;
3. the same optimized file with PageIndex.

It runs DuckDB, the official Parquetry release and the pinned modified
Parquetry build against all three files:

```bash
make uruguay-gp11-full-reader-matrix REPEATS=3
```

`optimized-noindex / baseline` measures the combined writer, layout and
GeoParquet 1.1 candidate. `optimized-indexed / optimized-noindex` isolates
PageIndex. All adapters deliberately query the same physical `bbox` columns,
including the 1.0 baseline; therefore the benchmark does not misattribute
automatic covering discovery to the layout itself.

The matrix directory contains raw per-reader results, `summary.csv`, and a
decision-oriented `comparison.csv`. Negative percentages in
`optimized_noindex_vs_baseline_pct` mean the complete optimized layout is
faster; `indexed_vs_noindex_pct` isolates the PageIndex effect.

### Large-row-group follow-up

The follow-up keeps the producer baseline row-group cardinality (122,880
rows), adds GeoParquet 1.1 bbox covering and RP4096, and tests PageIndex off/on:

```bash
make uruguay-gp11-large-rg-reader-matrix REPEATS=3
```

This checks whether larger row groups recover Parquetry's low request count
while retaining DuckDB's reduced transfer for full-feature spatial reads.

The matrix contains indexed/non-indexed pairs for `rg64/rp4096` and
`rg32/rp4096`. The non-indexed controls fail validation if any column chunk
unexpectedly contains a column or offset index; indexed candidates fail if
bbox column indexes or bbox/geometry offset indexes are absent.

## Controlled HTTP comparison

After preparation, run the candidates through an instrumented local HTTP Range
server. By default it applies 30 ms response latency and a 500 Mbps aggregate
rate, then executes shuffled cold/warm ID-only and full-feature reads over six
Uruguay windows:

```bash
make benchmark WORK_DIR=/tmp/opd-geoparquet-phase2-uy
```

The timestamped output contains `trials.csv`, `http_requests.csv`,
`summary.csv`, and `report.json`. It records absolute latency, HTTP request
count and bytes. Result hashes must agree across candidates. These controlled
localhost measurements compare physical layouts; they are not represented as
public Internet or planet-scale timings.

