# Source and dependency provenance

| Component | Historical revision/version | Evidence and qualification |
|---|---|---|
| OpenPlanetData producer PR head | `73219a73f01b5c95a60e10e609bff91c57472d20` | Verified from upstream PR #15 |
| OpenPlanetData producer merge | `454e8281cc9c227dbbda559e1b240943316f2919` | Verified upstream merge commit |
| Producer development branch | `feature/geoparquet-spatial-optimization` | Mutable; current remote state is not a substitute for PR head |
| Reader benchmark historical baseline | `01a3a9f5ae2e4110fa6f4f742c776794faf994bf` | Recorded by run manifests; working tree was dirty |
| Reader benchmark pre-merge | `b186e7f6e440fa3a4b03f307ea7c3c58c48ac92e` | Final feature-branch revision |
| Reader benchmark current OSM merge | `015d73ebf786ae898513a0830c0a186de629b427` | PR #4 squash merge on `main` |
| Reader benchmark Phase II transport adapter | `de2ae8272b18de80d6e60166ffe87a58dc897c5a` | Clean `main` revision used by the 24 December 2026 transport/cache profile matrix |
| Reader benchmark OSM A5 matrix base | `de2ae8272b18de80d6e60166ffe87a58dc897c5a` | Recorded base revision; working tree was dirty during the 27–28 December 2026 matrix |
| Parquetry used by historical global reader comparison | `ffe7403e45c8df2f64ba283e9f1e7f37526d7c72` | Project record; run manifests do not independently encode it |
| Parquetry upstream comparison | `a695f4bea6d9bb4102502e3420c3ac9675489217` | Regression/performance evidence |
| Parquetry V6.3 | `eec93b22e8698b20498bbfe46af8fe12aedf2658` | Regression baseline evidence |
| Parquetry V6.4 | `896cd6f263f6ef75d12f0d74b369d762b45dfe5a` | Final accepted implementation evidence |
| GeoServer Cloud integration checkout | `e20abd5a1ee23c684ec83d0da8cf63da435c39f3` | Local branch `feat/parquetry-local-integration`; dirty working tree recorded during consolidation |
| GeoServer Cloud extension | `3.1-SNAPSHOT` | Historical `src/pom.xml`; mutable SNAPSHOT |
| Tileverse | requested `2.2-SNAPSHOT`; evidence also records `2.2.0-M1` artifacts | Dependency resolution differs across historical artifacts |
| Parquetry Maven coordinates | `1.0-SNAPSHOT`; overlay replaced `1.0-RC7` filenames | Local build/overlay configuration |
| DuckDB global reader benchmark | `1.5.5` | Benchmark lock/project record |
| parquet-java | `1.17.0` with Hadoop `3.4.2` | Benchmark module configuration/project record |
| GeoTools final functional evidence | `35.2` | Surefire dependency paths in V6.4 archive |
| Java | 25 for Parquetry; 17 for parquet-java | Separate runtime requirement |
| Python | exact historical interpreter varies; benchmark requires 3.11+ | Not all run manifests record the interpreter |

## Reproducibility cautions

- A Git SHA does not prove an identical executable dependency graph.
- SNAPSHOT coordinates are mutable unless the resolved artifact hashes are also
  retained.
- The GeoServer Cloud checkout contained local modifications; the copied
  configuration is a sanitized historical reference, not proof of a clean build.
- Runtime JAR hashes available from the historical overlay are preserved under
  `research/04-geoserver-cloud/configuration/reference/SHA256SUMS`.
- No dependency build or resolution was executed during consolidation.

