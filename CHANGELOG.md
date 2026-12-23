# Changelog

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

