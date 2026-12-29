# OpenPlanetData OSM controlled profile matrix — derived tables

Derived, sanitized CSV extracts from the completed full controlled matrix run
`opd-osm-matrix-full-20261227T184204Z` (2026-12-27T18:42:04Z to
2026-12-28T04:52:08Z). Raw per-run manifests, trials, server metering, logs and
archived cache-contaminated attempts remain in the external run directory and
are not duplicated here.

## Provenance

- Dataset: `https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet`
- Pinned snapshot: size `187145348219` bytes, ETag
  `"9e70c356266ae26affcdd00b1ee7d3b9-5578"`, Last-Modified
  `Sun, 27 Dec 2026 04:29:09 GMT`
- Benchmark repository: `geoparquet-reader-engine-benchmark`, commit
  `de2ae8272b18de80d6e60166ffe87a58dc897c5a` with a dirty working tree
  (`repo_dirty=true` in run manifests).
- Matrix shape: 252 jobs (`7 workloads x 2 operations x 18 configuration arms`),
  3 concurrent jobs, 0 warmups, 3 repeats, 30 ms / 500 Mbps controlled proxy
  per job, 64 GiB shared upstream cache.
- Outcome: 252/252 complete, 0 failures, 9,894 validation comparisons all
  matched, 13 cache-contaminated attempts archived and retried clean.

## Files

| File | Rows | Description |
|---|---:|---|
| `summary.csv` | 504 | One row per matrix job and phase (`cold-first-pass`, `repeat-cache-off`, `warm-repeat`) with p50/p95 latency, server requests/bytes, overfetch, cache counters and upstream-cache fields. Derived from the matrix `matrix-summary.csv` with a `workload` column added. |
| `windows.csv` | 6,984 | One row per job phase and workload window (`query`) with per-window p50/p95 latency, requests, bytes, overfetch and cache counters. Derived by concatenating each run's `windows.csv` with `run_label` and `workload` columns. |
| `retries.csv` | 13 | Discarded cache-contaminated first attempts that were archived and retried to clean. |

Latency fields are `total_ms` values (read/materialize plus result validation).
Cold-first-pass window rows have one sample per window (`samples=1`), so
per-window `p50_ms` and `p95_ms_descriptive` equal the observed trial latency.
Repeat/warm window rows aggregate the two later repeats (`samples=2`).

Absolute local paths and usernames were checked and removed/absent. The
`run_label`, `query`, `reader`, `cache_profile` and `transport_*` columns
identify the configuration; no credentials or private endpoints are included.
