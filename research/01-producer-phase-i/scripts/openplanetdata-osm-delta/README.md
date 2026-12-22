# OSM GeoParquet physical layout proposal

Base: upstream commit 952b3627702838dd6478b7517017a99fec9f3a1b.
Run `python3 apply.py /path/to/openplanetdata-osm` from this directory. The guarded installer edits two existing files and adds a shared helper. Review `git diff` and `git status`. No commits are created.

Preserves schema, geometry logic, compression and existing validation. Explicit row group size matches the observed baseline. Covering metadata is deliberately not changed until inspection establishes whether it is missing and how the pinned DuckDB writer supports it.

This is a candidate change, not a tested PR. Verify imports and ST_Hilbert signature with the pinned DuckDB CLI before committing.
