# Changelog

## V6.3 historical audit recovery — 2026-12-29

- Recovered the previously missing final V6.3 regression audit from the local
  development archive; retained all 3,249 textual members in a sanitized ZIP.
- Neutralized local home/user references and locale properties, normalized ZIP
  metadata and regenerated internal checksums; verified ZIP integrity, member
  hashes and XML readability.
- Preserved the report's uncommitted-patch provenance and historical failures
  and limitations. No new benchmark or test execution is claimed.
- Updated evidence inventory, provenance and Parquetry research documentation;
  the separate V6.3 integrated archive is still missing.

## OSM controlled profile matrix — 2026-12-27/28

- Ran the 252-job A5 controlled matrix across seven workloads (including new
  500 m and 250 m tile workloads), two operations and 18 configuration arms on
  the pinned `planet-latest` snapshot of 187,145,348,219 bytes (ETag
  `"9e70c356266ae26affcdd00b1ee7d3b9-5578"`).
- Completed all jobs with zero failures, 9,894/9,894 cross-reader validation
  matches and no snapshot or upstream-cache mismatches; archived and retried 13
  cache-contaminated first attempts to clean.
- Added the derived A5 report and sanitized summary, window and retry tables
  under `research/02-reader-benchmarks/`; raw manifests, trials and metering
  remain external. Recorded that the benchmark working tree was dirty at run
  time.

## Phase II combined transport/cache scope matrix — 2026-12-24

- Consolidated the 12-candidate deduplicated scope across paired, complete,
  large-row-group and page-size manifests and ran all six profile/cache
  combinations (single-sequential, coalesced, coalesced-parallel-8 × cache
  off/on) for DuckDB, pinned modified Parquetry and `1.0-RC7`.
- Verified zero result mismatches, consistent hashes across runs and identical
  Parquetry wire/accounting counters between the modified and release builds.
- Confirmed cache-off layout conclusions under improved transport: PageIndex
  hurts Parquetry across all row-group sizes and is neutral for DuckDB; page-size
  variants do not beat their noindex controls; `rg32/rp4096-noindex` and
  `rg64/rp4096-noindex` are the strongest noindex candidates while `rg122880`
  costs the most wire/latency.
- Separated cache-on repeated-query results and documented the DuckDB residual
  re-fetch caveat for `rg32` candidates; no layout or production pipeline
  decision was made.
- Retained sanitized evidence under
  `research/05-producer-phase-ii/results/transport-cache-matrix-20261224/`;
  generated GeoParquet files and run directories remain external.

## Phase II transport-profile matrix — 2026-12-24

- Added explicit Parquetry HTTP transport profiles (`single-sequential`,
  `coalesced`, `coalesced-parallel-N`) plus adapter cache-on/off profiles and
  per-query wire, logical-range, coalescing, overfetch and cache accounting in
  the reader benchmark repository (`de2ae82`).
- Updated Phase II readers, scripts and Make targets to record transport/cache
  profiles and provenance without altering legacy 23 December 2026 results.
- Ran the full three-candidate matrix under four profiles with zero result
  mismatches and consistent hashes across profiles.
- Coalescing cut indexed-candidate HTTP requests from 201.0/232.7 to 35.2/50.2
  (features/IDs) with at most 1.07 MB mean overfetch; bounded parallelism
  reduced latency further without changing wire traffic. The legacy PageIndex
  penalty was mostly transport-induced, but indexed candidates still lagged
  their noindex controls under improved transport; no layout or production
  pipeline decision was made.
- Retained sanitized manifest, report, summary and normalized trial evidence in
  `research/05-producer-phase-ii/results/transport-matrix-20261224/`; kept
  generated GeoParquet files external.

## Phase II Uruguay row-group screen — 2026-12-22

- Added maintained download, candidate-generation, integrity-validation and
  controlled HTTP Range benchmark tooling.
- Generated four external single-file Uruguay candidates with DuckDB 2.0.0;
  all passed logical, schema and GeoParquet metadata equality checks.
- Retained the sanitized manifest, 288 raw trials and aggregate summary; no
  generated GeoParquet file was committed.
- Observed lower feature-read traffic and latency with smaller row groups, but
  higher request overhead for ID-only reads. No production layout was selected.

## Initial kickoff — 2026-12-22

Historical reports, scripts, raw evidence and derived result tables consolidated. No new benchmark runs.

- Added Apache License 2.0 for repository-authored material.
- Sanitized local identities, absolute paths, document metadata and ephemeral
  telemetry from public evidence copies.
- Verified producer PR provenance and documented the two local evidence roots.
- Added reproducibility and evidence-publication rules.
- Recovered compact producer results, global reader run packages, Parquetry
  diagnostics, GeoServer Cloud validation packages and deployment references.
- Added an engineering chronology, immutable source-version ledger, experiment
  and dataset registries, reproducibility matrix and phase-specific guides.
- Kept generated datasets, build trees, source checkouts and service secrets out
  of the repository.

