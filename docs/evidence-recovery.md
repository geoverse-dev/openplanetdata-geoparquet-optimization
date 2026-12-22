# Evidence recovery and publication policy

Evidence was selected from the authorized Downloads directory, two temporary
working roots, benchmark result directories and the historical GeoServer Cloud
checkout. Compact result tables, archives and relevant tracked configuration
were retained. Planet/regional Parquet, PBF, RocksDB state, Maven targets,
duplicate extracted trees, service data directories and secrets were excluded.

When text or archive member paths exposed a local user/home, a publication copy
was produced using `<USER>` or `<USER_HOME>`. Cloudflare NEL endpoints unrelated
to reproducibility were also neutralized. Repacked archives are therefore not
byte-identical to originals. `SHA256SUMS` authenticates repository copies; the
authentic originals remain outside this repository. No measurement, timestamp,
version or benchmark result was intentionally changed.

Copied historical scripts are evidence, not maintained tooling. Inspect them
before use. Third-party artifacts retain their own license and redistribution
terms regardless of this repository's Apache-2.0 license.
