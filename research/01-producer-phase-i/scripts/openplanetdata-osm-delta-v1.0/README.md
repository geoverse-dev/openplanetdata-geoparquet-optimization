# OpenPlanetData OSM — physical layout v1.0

Apply from a clean checkout or upgrade the original experimental delta:

    python3 apply.py /path/to/openplanetdata-osm

Original source baseline: 952b3627702838dd6478b7517017a99fec9f3a1b.
The installer supports the original delta's exact helper or a pristine source
matching its guarded anchors. It refuses unknown helpers. Review git diff and
 git status (new helper is untracked until added). No commit or push is made.

The layout matches Argentina v0.5: greatest bbox span > 1 degree last,
Hilbert on bbox center with fixed world extent, NULLS LAST, type/id tie-break,
122880 row group size, ZSTD 6 and Parquet v2 unchanged. Planet insertion order
is explicitly preserved. Regional exports use the same ordering. No schema,
geometry repair, publication path, or covering metadata changes.

Evidence: Argentina and Uruguay regional experiments, DuckDB 1.4.4 and
Parquetry local/HTTP Range tests. Full planet build, pinned production DuckDB
and regional DAG integration remain to be tested. Planet sort memory/spill
and runtime must be checked before deployment. No claim of planet-wide gains.

After applying, inspect imports, SQL interpolation and diff; run the existing
project checks and a staging export with the production DuckDB version.
