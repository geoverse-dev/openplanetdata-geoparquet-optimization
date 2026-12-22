#!/usr/bin/env python3
import argparse, pathlib, re, subprocess, urllib.request, shutil
p=argparse.ArgumentParser(); p.add_argument('--repo',required=True,type=pathlib.Path); p.add_argument('--work',default='data',type=pathlib.Path); p.add_argument('--duckdb',default='duckdb'); p.add_argument('--memory',default='8GB'); p.add_argument('--java-heap',default='6g'); p.add_argument('--url',default='https://download.geofabrik.de/europe/monaco-latest.osm.pbf'); p.add_argument('--pbf',type=pathlib.Path); a=p.parse_args()
work=a.work.resolve(); work.mkdir(parents=True,exist_ok=True); dag=(a.repo/'workflows/planet_geoparquet_dag.py').read_text(); version=re.search(r'OHSOME_PLANET_VERSION\s*=\s*[\"\']([^\"\']+)',dag).group(1)
pbf=work/'input.osm.pbf'; output=work/'input.parquet'; contrib=work/'ohsome-data'
if output.exists(): print('Reusing',output); raise SystemExit(0)
marker=work/'contributions.complete'
if contrib.exists() and not marker.exists(): raise SystemExit('Incomplete or unverified contributions: inspect and move ohsome-data before retrying')
if not marker.exists():
 if pbf.exists(): print("Reusing",pbf)
 elif a.pbf: shutil.copyfile(a.pbf,pbf)
 else:
  print('Downloading',a.url,flush=True); urllib.request.urlretrieve(a.url,pbf.with_suffix('.tmp')); pbf.with_suffix('.tmp').replace(pbf)
 script='''set -euo pipefail
 apt-get update -qq && apt-get install -y -qq git
  git clone --depth 1 --branch "$VERSION" --recurse-submodules https://github.com/GIScience/ohsome-planet.git /tmp/ohsome
 cd /tmp/ohsome
 ./mvnw -q clean package -DskipTests
 java -Xms512m -Xmx"$HEAP" -XX:+UseCompactObjectHeaders -jar ohsome-planet-cli/target/ohsome-planet.jar contributions --pbf /work/input.osm.pbf --data /work/ohsome-data
 '''
 subprocess.run(['docker','run','--rm','-v',f'{work}:/work','-e',f'VERSION={version}','-e',f'HEAP={a.java_heap}','eclipse-temurin:25-jdk','bash','-c',script],check=True)
 marker.touch()
# Extract the actual projection and filter from the checkout, avoiding a divergent copy.
m=re.search(r'COPY\s*\(\s*(SELECT\s+osm_type::ENUM.*?WHERE status = \'latest\')\s+ORDER BY',dag,re.S)
if not m: raise SystemExit('Cannot locate production projection; inspect DAG')
def q(s): return "'"+str(s).replace("'","''")+"'"
select=m.group(1).replace("'{OHSOME_DIR}/contributions/*.parquet'",q(contrib/'contributions/*.parquet'))
if '{OHSOME_DIR}' in select: raise SystemExit('Unresolved path')
spill=work/'spill'; spill.mkdir(exist_ok=True)
sql=f"INSTALL spatial; LOAD spatial; SET memory_limit={q(a.memory)}; SET temp_directory={q(spill)}; COPY ({select}) TO {q(output.with_suffix('.tmp'))} (FORMAT PARQUET, CODEC 'zstd', COMPRESSION_LEVEL 6, PARQUET_VERSION v2);"
subprocess.run([a.duckdb,'-c',sql],check=True); output.with_suffix('.tmp').replace(output); print(output)
