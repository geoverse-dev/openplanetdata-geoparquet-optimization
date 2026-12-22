# GeoParquet optimization validation v0.2

Prerequisites: Linux, Docker, Python 3, pip, DuckDB CLI matching workflows/utils/versions.py in the checkout. Internet for Geofabrik, Docker, GitHub, Maven and DuckDB spatial extension. Apply the separate delta first. No Airflow or planet download.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
REPO=/absolute/path/openplanetdata-osm DUCKDB=/absolute/path/duckdb bash run_all.sh
```

Default Monaco PBF is a small smoke test; it may have too few row groups to demonstrate pruning. For a meaningful test use a larger region, e.g. Uruguay:

```bash
REPO=/absolute/path/openplanetdata-osm DUCKDB=/absolute/path/duckdb \
URL=https://download.geofabrik.de/south-america/uruguay-latest.osm.pbf \
WORK=data-uy OUT=results-uy BBOX='-56.25 -34.95 -56.10 -34.80' \
bash run_all.sh
```

URLs are standard Geofabrik paths, not live verified. Adjust MEMORY and JAVA_HEAP to your machine; larger regions may need more RAM and disk. Docker creates files in the work directory, possibly root-owned. Use fresh work/output directories for each run.

prepare.py downloads a PBF (or accepts --pbf local file), builds the pinned ohsome-planet version using the same JDK image and CLI as upstream, and executes the actual projection/filter extracted from the checkout DAG to create input.parquet. validate.py then creates baseline and optimized outputs using the shared layout helper, compares contents and schema, and reports footer pruning estimates. It does not execute Airflow or measure actual HTTP traffic. The local baseline forces insertion order and explicit row group size to isolate sorting effects; it is not a byte-identical reproduction of upstream. Regional boundary extraction is not tested. Full planet resource cost remains untested.

Individual stages: python3 prepare.py --help; python3 validate.py --help. If preparation succeeds but validation fails, reuse input.parquet directly with validate.py and a fresh --out directory. No cloud upload or git changes.

Candidate scripts: syntax checked only, not executed end to end in delivery environment.
