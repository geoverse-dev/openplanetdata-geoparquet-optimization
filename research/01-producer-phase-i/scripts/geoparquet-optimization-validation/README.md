# GeoParquet Optimization Validation

Use an existing regional GeoParquet (Argentina or France) from OpenPlanetData. No Airflow or PBF conversion required. Install the same DuckDB CLI version as workflows/utils/versions.py in your checkout, and `python3 -m pip install -r requirements.txt`. Apply the separate delta first.

```bash
python3 validate.py --repo /absolute/path/to/checkout --input /absolute/path/to/argentina.parquet --duckdb /path/to/duckdb --out results --memory 8GB --threads 4
```

The script generates baseline and optimized regional files, using the actual shared layout helper from the checkout. It compares both outputs against the input using EXCEPT ALL and reports footer statistics and candidate compressed bytes for the supplied bbox. These bytes are an estimate, not measured HTTP traffic. Use `--bbox xmin ymin xmax ymax` for another area. For France specify a French bbox. Use a fresh output directory each run. Allow disk space for two outputs and external sort spill.

The local export bypasses the upstream contribution conversion and regional boundary selection; it validates the physical layout only, not the full Airflow pipeline. Use your existing Parquetry setup for actual remote reads if desired. No cloud upload is performed.

Candidate implementation: not executed against real data in the delivery environment. Inspect report geo metadata before deciding on covering changes.
