# Recovered evidence provenance

This ledger records the recovery class separately from the content hash. Exact
publication-copy hashes for every file are in `SHA256SUMS`.

| Repository area | External source class | Publication treatment | Original retained externally |
|---|---|---|---|
| `research/01-producer-phase-i/evidence/` | Downloads and producer analysis root | v0.3/v8 unchanged; v9 retained compact archive | Yes |
| `research/01-producer-phase-i/results/` | Producer analysis root | Compact JSON/CSV copied; generated datasets excluded | Yes |
| `research/02-reader-benchmarks/evidence/runs/` | Benchmark `results/osm` packages | Personal workload roots replaced by `<BENCHMARK_REPOSITORY>` where present | Yes |
| `research/03-parquetry/evidence/` | Parquetry temporary evidence root | Text/member paths and identities sanitized where present; CPU profile re-rooted | Yes |
| `research/03-parquetry/scripts/historical/` | Parquetry temporary evidence root | Copied as historical reference; local paths neutralized where present | Yes |
| `research/04-geoserver-cloud/evidence/` | Parquetry/GeoServer Cloud validation root | Text/member paths and identities sanitized where present | Yes |
| `research/04-geoserver-cloud/configuration/reference/` | Historical GeoServer Cloud checkout | Relevant tracked subset only; local paths neutralized; runtime/security state excluded | Yes |

For the three directly recovered producer archives, external and repository
SHA-256 values match:

| File | SHA-256 |
|---|---|
| `geoparquet-validation-v0.3.zip` | `37a0f829f4b4075cb1cefc2aa0beea86f2f112ae6e525731cd59be1a9fb0531a` |
| `results-v8-quick.zip` | `031aac7353553d10e238d47eb360dc1dbb6a59093e8131447226fa1249f18ac0` |
| `results-v9-quick-03.zip` | `cc8851202d92c914bcdc49e6fbc6db5226f17eae9a10e7b846ec0b1783f92c92` |

For sanitized/repacked files the external-original hash is deliberately not
published as the repository hash. Originals remain outside version control for
controlled audit. See `docs/evidence-recovery.md` for the transformation policy.
