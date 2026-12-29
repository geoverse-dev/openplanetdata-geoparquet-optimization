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
in one `summary.csv`; Parquetry cache defaults to off unless `--cache-mode on`
is passed explicitly. The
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
public Internet or planet-scale timings. DuckDB traffic is metered by the local
server; DuckDB's native HTTPFS does not expose the adapter-level logical range
or cache counters recorded for Parquetry.

### Explicit transport and cache profiles

The Parquetry reader adapter records its transport policy instead of silently
using one implementation for every comparison. Profiles are generic policies,
not tuned for a particular candidate:

| Profile | Behaviour |
|---|---|
| `single-sequential` | Legacy control: one HTTP Range request per logical range, no coalescing, no parallelism |
| `coalesced` | Merge logical ranges whose gap is at most 64 KiB while the merged span stays at most 4 MiB; execute merged requests sequentially |
| `coalesced-parallel` | Same coalescing, with a bounded worker pool (default 8; explicit `coalesced-parallel-N` selects N) |

`--coalesce-gap-bytes`, `--coalesce-max-bytes` and `--parallelism` override the
profile defaults in reports and rows. `--cache-mode off|on` selects whether the
Tileverse `CachingRangeReader` is active; `--cache-bytes` and
`--cache-max-read-bytes` bound that cache. The default remains cache off.

DuckDB receives explicit cache settings for the same flag. `off` disables
`enable_external_file_cache`, `enable_http_metadata_cache` and
`parquet_metadata_cache`; `on` enables all three and sets
`validate_external_file_cache='NO_VALIDATION'` because candidate files are
immutable local snapshots pinned by manifest SHA-256 and the controlled Range
server does not emit validator headers. Without that validation setting DuckDB
re-validates and effectively re-fetches cached remote blocks from this server.
`httpfs_connection_caching` is explicitly `true` for both modes. The resolved
settings are recorded in `report.json` (`cache_profiles.duckdb`); DuckDB does
not expose cache hit/miss counters, so wire traffic remains the shared
observable.

Both readers use one process/session per `(candidate, operation)` and walk the
same six windows and repetitions in the same order, so cache-on reuse is
exercised over comparable request sequences. Parquetry records cache
hits/misses/bypass calls and bytes; DuckDB relies on measured HTTP requests and
wire bytes. Cache-off isolates layout and transport; cache-on is separately
reported for repeated/interactive queries and is not mixed with the cache-off
layout comparison.

Each Parquetry row records actual HTTP requests and wire bytes together with
useful requested bytes, overfetch bytes from coalescing gaps, single and batch
range API calls, logical range requests, coalesced requests, cache
hits/misses/bypass calls and bypass bytes. The report JSON records the resolved
transport and cache profiles. The `single-sequential` profile reproduces the
legacy transport; the 23 December 2026 results are retained as evidence for
that legacy transport only and are not used to claim that Parquetry is
intrinsically slow without the improved profiles.

```bash
# Example: isolate coalescing, then add bounded parallelism, in fresh output directories
python3 scripts/benchmark_reader_matrix.py --work-dir /tmp/opd-geoparquet-phase2-uy \
  --benchmark-repo ../../../geoparquet-reader-engine-benchmark \
  --manifest-name gp11-full-comparison-manifest.json \
  --candidate-dir gp11-full-comparison-candidates --repeats 3 \
  --transport coalesced --cache-mode off --out /external/new-coalesced-run

python3 scripts/benchmark_reader_matrix.py --work-dir /tmp/opd-geoparquet-phase2-uy \
  --benchmark-repo ../../../geoparquet-reader-engine-benchmark \
  --manifest-name gp11-full-comparison-manifest.json \
  --candidate-dir gp11-full-comparison-candidates --repeats 3 \
  --transport coalesced-parallel-8 --cache-mode off --out /external/new-parallel-run
```

The Make targets expose the same options through `TRANSPORT_PROFILE`,
`COALESCE_GAP_BYTES`, `COALESCE_MAX_BYTES`, `TRANSPORT_PARALLELISM`,
`CACHE_MODE`, `CACHE_BYTES`, `CACHE_MAX_READ_BYTES` and `MATRIX_OUT`. New runs
must use separate labels and output directories; historical result directories
are never overwritten or relabelled.

### Transport-profile matrix result — 2026-12-24

The four-profile matrix executed on 24 December 2026 is retained under
`results/transport-matrix-20261224/` (`manifest.json`, `report.json`,
`summary.csv`, normalized `trials.csv` and README). It reran the complete
`gp11-full-comparison-manifest.json` matrix for `single-sequential`,
`coalesced`, `coalesced-parallel-8` (cache off) and `coalesced-parallel-8`
(cache on) with benchmark revision `de2ae82` and Parquetry builds
`ffe7403e45c8df2f64ba283e9f1e7f37526d7c72` and `1.0-RC7`. All runs passed with
zero result mismatches and consistent hashes across profiles. That run predates
explicit DuckDB cache settings in this harness and is retained as evidence for
its own protocol; the combined scope matrix below supersedes it for cache-on/off
DuckDB comparisons.

Headline `1.0-RC7` cache-off medians (see the result README for full tables):

| Profile | baseline features | rg64-noindex features | rg64-indexed features | baseline ids | rg64-noindex ids | rg64-indexed ids |
|---|---:|---:|---:|---:|---:|---:|
| single-sequential | 1421 ms | 1526 ms | 3697 ms | 565 ms | 1135 ms | 4365 ms |
| coalesced | 1030 ms | 740 ms | 1254 ms | 343 ms | 362 ms | 1128 ms |
| coalesced-parallel-8 | 970 ms | 700 ms | 987 ms | 286 ms | 282 ms | 814 ms |

Coalescing reduces indexed-candidate HTTP requests from 201.0 to 35.2 for
features and from 232.7 to 50.2 for IDs, with at most 1.07 MB mean overfetch.
Bounded parallelism lowers latency without changing wire traffic. The large
legacy PageIndex slowdown is therefore mostly transport-induced rather than
intrinsic to Parquetry; under improved transport the indexed candidate still
lags its noindex control (+41.1% features, +188.7% IDs in median), so PageIndex
is not adopted. The separate cache-on repeated-query case lowers wire traffic to
roughly 6–7 MB for feature reads and changes ranking (baseline wins ID medians);
it is not mixed with the cache-off layout comparison. DuckDB layout comparisons
remain qualitatively similar, but absolute cold-baseline latency varied across
profile runs (1651–2326 ms), so small cross-run differences are not treated as
layout effects. No production pipeline change follows from this matrix.

### Combined scope matrix — cache-off and cache-on

`scripts/prepare_transport_cache_scope.py` assembles the unique files from the
paired, complete, large-row-group and page-size manifests into
`gp11-transport-cache-scope-manifest.json` (12 unique candidates; identical
files are deduplicated by SHA-256 and retained as aliases). It adds isolated
comparisons for PageIndex at `rg32/rp4096`, `rg64/rp4096` and
`rg122880/rp4096`, row-group-size effects, and page-size effects among the
available indexed page-size variants. Page-size variants have no non-indexed
counterparts in the source manifests, so PageIndex isolation comes from the
paired controls.

```bash
make uruguay-gp11-transport-cache-prepare WORK_DIR=/tmp/opd-geoparquet-phase2-uy
make uruguay-gp11-transport-cache-matrix WORK_DIR=/tmp/opd-geoparquet-phase2-uy REPEATS=3
```

`run_transport_cache_matrix.py` executes both cache modes (`off,on`) for every
transport profile (`single-sequential,coalesced,coalesced-parallel-8`) in
separate sequentially run directories, with DuckDB, pinned modified Parquetry
`ffe7403e45` and official `1.0-RC7`. The matrix report records resolved cache
and transport profiles per run; each run retains its own `summary.csv`,
`comparison.csv`, `report.json` and sub-reader outputs. New runs must use a
fresh timestamped directory and are kept separate from the 23-24 December
single-protocol results.

## Phase II B0–B6 protocol status

This section records the approved research sequence. Only evidence from the
independent runs below may authorize a producer change; `openplanetdata-osm`
is not modified by this repository.

### B0 — consolidated baseline evidence

The 24 December 2026 combined transport/cache matrix is retained under
[`results/transport-cache-matrix-20261224/`](results/transport-cache-matrix-20261224/README.md)
with sanitized manifest, report, summaries and normalized trials. It
establishes the Phase II starting point: Parquetry `1.0-RC7` with
`coalesced-parallel-8` cache-off reads 628 ms (features) / 282 ms (IDs) for the
best pre-B1 layout versus DuckDB 608 ms / 249 ms, so equal transport makes the
readers broadly comparable and layout/page strategy remains the lever to test.
Historical 23–24 December single-protocol runs remain separate and are not
mixed with cache-off or explicit-DuckDB-cache results.

### B1 — candidate configuration set

The pre-registered six-file set is
[`config/uruguay-b1-candidates.csv`](config/uruguay-b1-candidates.csv):
`uy-producer-baseline` (GeoParquet 1.0, 122880 rows/256 MB, DuckDB writer) plus
five single-axis candidates: GeoParquet 1.0 at 128 MB/61440 and 64 MB/30720
rows (DuckDB writer), and GeoParquet 1.1 bbox-covering no-PageIndex files at
64/30720 rows with 4096, 16384 and 30720 max rows per page. PageIndex, the
large-geometry threshold, compression and schema are excluded. The generator
[`scripts/prepare_b1_candidates.py`](scripts/prepare_b1_candidates.py) records
physical metadata, SHA-256, generation time and symmetric full-record
validation, and inherits the producer spatial ordering from the pipeline
manifest:

```bash
make uruguay-b1-prepare WORK_DIR=/tmp/opd-geoparquet-phase2-uy
```

### B2 — pre-registered reader protocol

[`config/b1-protocol.json`](config/b1-protocol.json) fixes the primary
cache-off arm (`coalesced-parallel-8`, 30 ms/500 Mbps controlled localhost
server, 3 repeats, 0 warmups, DuckDB 2.0.0 plus pinned modified Parquetry
`ffe7403e45` and official `1.0-RC7`, same six Uruguay windows and order) and the
secondary cache-on arm. Cold first pass and warm repeats are reported
separately. Production is sequential: one reader process per candidate and
operation, zero tolerated mismatches, one controlled server per run. The
combined report records protocol/manifest SHA-256, resolved settings, candidate
physical profiles and per-run versions.

### B3 — Uruguay screen (user-run)

Generation and benchmarking are deliberately not launched by repository tests:
they depend on Docker/PyArrow/DuckDB and are heavy. Prepare and run with:

```bash
make uruguay-b1-prepare WORK_DIR=/tmp/opd-geoparquet-phase2-uy
make uruguay-b1-matrix WORK_DIR=/tmp/opd-geoparquet-phase2-uy REPEATS=3
```

The matrix writes a fresh timestamped `*/b1-report.json` plus `cache-off/` and
`cache-on/` child reports (`summary.csv`, `comparison.csv`, `report.json`). It
must show zero mismatches before any comparison is interpreted.

### B4 — independent Argentina validation (user-run)

Before adoption, the leading configuration (and baseline) is regenerated from
the Argentina PBF through the same producer logic and re-measured on the
versioned Argentina windows in
[`config/argentina-b4-windows.csv`](config/argentina-b4-windows.csv), including
dense urban, sparse rural and national-broad windows:

```bash
make argentina-b4-prepare AR_WORK_DIR=/tmp/opd-geoparquet-phase2-ar
make argentina-b4-matrix AR_WORK_DIR=/tmp/opd-geoparquet-phase2-ar REPEATS=3
```

`argentina-b4-matrix` reuses the B1 candidate config and B2 protocol, writes
`b4-report.json`, and requires the same zero-mismatch validation. Argentina
results are independent confirmation; a Uruguay-only winner is not promoted.

### B5 — decision gate (proposal pending confirmation)

No winner or production change is declared at B2. The proposed gate in
`config/b1-protocol.json` is: adopt only if the candidate robustly improves both
readers (DuckDB and Parquetry) with zero mismatches on both Uruguay and
Argentina, no material regression in any operation/mode, and viable generation
cost; a conservative draft threshold is no regression greater than 5% in any
primary comparison. Tradeoff or single-reader-only improvement means reject or
continue research; no winner means keep the current producer baseline and close
the track explicitly. The 5% threshold is a proposal and must be confirmed by
the user before ADR-006.

### B6 — proposed producer change (not implemented)

Only after B3/B4 evidence passes the confirmed B5 gate may a minimal producer
change be proposed in `openplanetdata-osm` under ADR-006. The anticipated shape
is limited to the winning row-group/page/GeoParquet-version/metadata settings
in `workflows/utils/geoparquet_layout.py` and the corresponding writer path,
with producer-pipeline regression tests; no research scripts, candidate
matrices or speculative settings belong there. This proposal is intentionally
left unexecuted and `openplanetdata-osm` remains untouched. B7 (published-planet
re-validation) is not started.
