#!/usr/bin/env python3
import argparse, importlib.util, json, subprocess, time
from pathlib import Path
import pyarrow.parquet as pq
p=argparse.ArgumentParser(); p.add_argument('--repo',type=Path,required=True); p.add_argument('--input',type=Path,required=True); p.add_argument('--duckdb',default='duckdb'); p.add_argument('--out',type=Path,default=Path('results')); p.add_argument('--memory',default='8GB'); p.add_argument('--threads',type=int,default=4); p.add_argument('--bbox',nargs=4,type=float,default=[-59.25,-37.45,-58.95,-37.2]); a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True); tmp=a.out/'spill'; tmp.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('layout',a.repo/'workflows/utils/geoparquet_layout.py'); layout=importlib.util.module_from_spec(spec); spec.loader.exec_module(layout)
def q(x): return "'"+str(x).replace("'","''")+"'"
setup=f"INSTALL spatial; LOAD spatial; SET memory_limit={q(a.memory)}; SET threads={a.threads}; SET temp_directory={q(tmp.resolve())}; SET preserve_insertion_order=true;"
def run(sql): return subprocess.check_output([a.duckdb,'-csv','-noheader','-c',setup+sql],text=True).strip()
print(subprocess.check_output([a.duckdb,'--version'],text=True)); run('SELECT '+layout.SPATIAL_ORDER.split(' NULLS LAST')[0].replace('bbox.xmin','0').replace('bbox.xmax','1').replace('bbox.ymin','0').replace('bbox.ymax','1')+';')
report={}; paths={}
for name,order in [('baseline','bbox.xmin, bbox.ymin, bbox.xmax, bbox.ymax'),('optimized',layout.SPATIAL_ORDER)]:
 path=a.out/(name+'.parquet'); paths[name]=path
 if path.exists(): raise SystemExit(f'Remove existing {path} before running')
 start=time.monotonic(); run(f"COPY (SELECT osm_type, osm_id, tags, bbox, geometry FROM read_parquet({q(a.input.resolve())}) ORDER BY {order}) TO {q(path.resolve())} (FORMAT PARQUET, CODEC 'zstd', COMPRESSION_LEVEL 6, PARQUET_VERSION v2, ROW_GROUP_SIZE {layout.ROW_GROUP_SIZE});")
 elapsed=time.monotonic()-start; f=pq.ParquetFile(path); m=f.metadata; candidates=0; rows=0; compressed=0; spans=[]; missing=0
 for i in range(m.num_row_groups):
  g=m.row_group(i); cols={g.column(j).path_in_schema:g.column(j) for j in range(g.num_columns)}
  try:
   x0=cols['bbox.xmin'].statistics.min; y0=cols['bbox.ymin'].statistics.min; x1=cols['bbox.xmax'].statistics.max; y1=cols['bbox.ymax'].statistics.max
   spans.append([x1-x0,y1-y0]); hit=x1>=a.bbox[0] and x0<=a.bbox[2] and y1>=a.bbox[1] and y0<=a.bbox[3]
  except (KeyError,AttributeError,TypeError): missing+=1; hit=True
  if hit: candidates+=1; rows+=g.num_rows; compressed+=sum(g.column(j).total_compressed_size for j in range(g.num_columns))
 import statistics
 geo=json.loads((m.metadata or {}).get(b'geo',b'null'))
 report[name]=dict(rows=m.num_rows,row_groups=m.num_row_groups,candidate_groups=candidates,candidate_rows=rows,candidate_compressed_bytes=compressed,missing_bbox_stats=missing,median_span=[statistics.median(s[j] for s in spans) for j in range(2)] if spans else None,file_bytes=path.stat().st_size,seconds=elapsed,geo=geo)
 print(name,report[name])
b,o=map(lambda x:q(x.resolve()),paths.values()); source=q(a.input.resolve()); cols='osm_type, osm_id, tags, bbox, ST_AsWKB(geometry) AS geometry'
for name,target in [('baseline',b),('optimized',o)]:
 for left,right in [(source,target),(target,source)]:
  n=run(f'SELECT count(*) FROM (SELECT {cols} FROM read_parquet({left}) EXCEPT ALL SELECT {cols} FROM read_parquet({right}));'); assert n=='0',f'{name}: content mismatch {n}'
assert pq.ParquetFile(paths['baseline']).schema_arrow.equals(pq.ParquetFile(paths['optimized']).schema_arrow,check_metadata=False),'Output schema mismatch'
report['integrity']='passed'; report['query_bbox']=a.bbox; (a.out/'report.json').write_text(json.dumps(report,indent=2)); print('Report:',a.out/'report.json')
