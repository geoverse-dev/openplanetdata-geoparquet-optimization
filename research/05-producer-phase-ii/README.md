# Phase II — proposed independent producer research

Goal: reduce cold remote WKB acquisition without changing Parquetry V6.4; defer A3 selective WKB page acquisition. Start with Argentina and identical logical records. Audit writer support before experiments.

| Candidate | Rows | Approximate byte limit |
|---|---:|---:|
| Baseline | 122880 | 256 MB |
| A | 61440 | 128 MB |
| B | 30720 | 64 MB |
| C | 15360 | 32 MB |

Test independently: row group rows/bytes, broad geometry clustering, GeoParquet 1.1 covering, column/offset indexes, WKB page size, geometry-weight-aware grouping. Compare exact record multiset, schema, geometry fidelity, compression, footer, generation time/RAM/disk, HTTP requests/bytes and cold/warm latency. Use pinned snapshots and readers. 50–75% remote traffic reduction is a proposed target, not a measured result. No Phase II experiments executed yet.

