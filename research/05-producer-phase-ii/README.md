# Phase II — producer layout research

Goal: reduce cold remote WKB acquisition without changing Parquetry V6.4; defer A3 selective WKB page acquisition. Screen candidates with Uruguay and identical logical records, then validate only the winners at Argentina scale.

| Candidate | Rows | Approximate byte limit |
|---|---:|---:|
| Baseline | 122880 | 256 MB |
| A | 61440 | 128 MB |
| B | 30720 | 64 MB |
| C | 15360 | 32 MB |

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

