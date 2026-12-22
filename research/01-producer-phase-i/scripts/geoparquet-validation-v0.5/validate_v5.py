#!/usr/bin/env python3
import argparse, csv, json, math, random, statistics, subprocess, time, importlib.util
from pathlib import Path
import pyarrow.parquet as pq
p=argparse.ArgumentParser(); p.add_argument('--repo',type=Path,required=True); p.add_argument('--input',type=Path,default=Path('data-ar/input.parquet')); p.add_argument('--out',type=Path,default=Path('results-ar-v5')); p.add_argument('--duckdb',default='duckdb'); p.add_argument('--memory',default='8GB'); p.add_argument('--threads',type=int,default=4); a=p.parse_args()
if not a.input.is_file(): p.error('Input parquet not found')
a.out.mkdir(parents=True,exist_ok=True); spill=a.out/'spill'; spill.mkdir(exist_ok=True)
def q(x): return "'"+str(x).replace("'","''")+"'"
setup=f"INSTALL spatial; LOAD spatial; SET memory_limit={q(a.memory)}; SET threads={a.threads}; SET temp_directory={q(spill.resolve())}; SET preserve_insertion_order=true;"
def run(sql): return subprocess.check_output([a.duckdb,'-csv','-noheader','-c',setup+sql],text=True).strip()
source=q(a.input.resolve()); spec=importlib.util.spec_from_file_location('layout',a.repo/'workflows/utils/geoparquet_layout.py'); layout=importlib.util.module_from_spec(spec); spec.loader.exec_module(layout)
base='bbox.xmin, bbox.ymin, bbox.xmax, bbox.ymax'; hilbert=layout.SPATIAL_ORDER
sizes=(15360,30720,61440,122880)
span='greatest(bbox.xmax-bbox.xmin,bbox.ymax-bbox.ymin)'
orders={'baseline':base,'hilbert_large_last_1':f'CASE WHEN {span} > 1 THEN 1 ELSE 0 END, '+hilbert}
# 100 reproducible centers sampled from OSM nodes inside mainland Argentina's envelope.
# Border spillover is possible; named centers provide independent controls.
centers=[('Buenos_Aires',-58.38,-34.60),('Tandil',-59.13,-37.32),('Cordoba',-64.19,-31.42),('Rosario',-60.65,-32.95),('Mendoza',-68.84,-32.89),('Bariloche',-71.31,-41.13),('Salta',-65.41,-24.79),('Rio_Gallegos',-69.22,-51.62),('rural_Pampa',-63.5,-36.5),('rural_Patagonia',-69.5,-45.5)]
# Stratified occupied grid cells; choose one actual node per cell deterministically.
sample=run(f"""SELECT x,y FROM (SELECT bbox.xmin AS x,bbox.ymin AS y, row_number() OVER (PARTITION BY floor((bbox.xmin+74)/2),floor((bbox.ymin+56)/2) ORDER BY hash(osm_id),osm_id) AS rn FROM read_parquet({source}) WHERE osm_type='node' AND bbox.xmin BETWEEN -74 AND -53 AND bbox.ymin BETWEEN -56 AND -21) WHERE rn=1 ORDER BY hash(x,y),x,y LIMIT 100;""")
for i,line in enumerate(sample.splitlines()):
 x,y=map(float,line.split(',')); centers.append((f'grid_{i:03d}',x,y))
queries=[]
for label,x,y in centers:
 for scale in (0.01,0.1,0.5,2,5):
  h=scale/2; queries.append((f'{label}@{scale}',[x-h,y-h,x+h,y+h]))
cols='osm_type, osm_id, tags, bbox, ST_AsWKB(geometry) AS geometry'; report={'duckdb':subprocess.check_output([a.duckdb,'--version'],text=True).strip(),'input':str(a.input),'queries':dict(queries),'variants':{}}
# Diagnose large geometries without dropping any.
(a.out/'large_geometries.csv').write_text('osm_type,osm_id,xmin,ymin,xmax,ymax,span_x,span_y\n'+run(f'SELECT osm_type,osm_id,bbox.xmin,bbox.ymin,bbox.xmax,bbox.ymax,bbox.xmax-bbox.xmin AS sx,bbox.ymax-bbox.ymin AS sy FROM read_parquet({source}) ORDER BY greatest(sx,sy) DESC NULLS LAST LIMIT 100;')+'\n')
rows=[]; groups=[]
for name,order in orders.items():
 for size in sizes:
  if name=='baseline' and size!=122880: continue
  key=f'{name}_{size}'; path=a.out/(key+'.parquet'); temp=path.with_suffix('.tmp'); temp.unlink(missing_ok=True)
  start=time.monotonic(); run(f"COPY (SELECT osm_type,osm_id,tags,bbox,geometry FROM read_parquet({source}) ORDER BY {order}) TO {q(temp.resolve())} (FORMAT PARQUET,CODEC 'zstd',COMPRESSION_LEVEL 6,PARQUET_VERSION v2,ROW_GROUP_SIZE {size});"); elapsed=time.monotonic()-start; temp.replace(path)
  target=q(path.resolve())
  for l,r in ((source,target),(target,source)):
   if run(f'SELECT count(*) FROM (SELECT {cols} FROM read_parquet({l}) EXCEPT ALL SELECT {cols} FROM read_parquet({r}));')!='0': raise RuntimeError(f'Integrity failure: {key}')
  f=pq.ParquetFile(path); m=f.metadata; gs=[]
  for i in range(m.num_row_groups):
   g=m.row_group(i); c={g.column(j).path_in_schema:g.column(j) for j in range(g.num_columns)}
   try:
    b=[c['bbox.xmin'].statistics.min,c['bbox.ymin'].statistics.min,c['bbox.xmax'].statistics.max,c['bbox.ymax'].statistics.max]; b=list(map(float,b)); assert all(map(math.isfinite,b))
   except (KeyError,AttributeError,TypeError,ValueError,AssertionError): b=None
   n=g.num_rows; z=sum(g.column(j).total_compressed_size for j in range(g.num_columns)); gs.append((b,n,z)); groups.append([key,i,n,z,*(b or [None]*4)])
  results=[]
  for label,b in queries:
   hits=[g for g in gs if g[0] is None or (g[0][2]>=b[0] and g[0][0]<=b[2] and g[0][3]>=b[1] and g[0][1]<=b[3])]; v=[len(hits),sum(g[1] for g in hits),sum(g[2] for g in hits)]; rows.append([key,label,*v]); results.append(v)
  spans=[(b[2]-b[0],b[3]-b[1]) for b,n,z in gs if b]; geo=json.loads((m.metadata or {}).get(b'geo',b'null'))
  if not geo: raise RuntimeError(f'Missing GeoParquet metadata: {key}')
  if report['variants'] and geo!=next(iter(report['variants'].values()))['geo']: raise RuntimeError(f'Geo metadata mismatch: {key}')
  report['variants'][key]={'rows':m.num_rows,'row_groups':m.num_row_groups,'file_bytes':path.stat().st_size,'footer_bytes':m.serialized_size+8,'column_chunks':sum(m.row_group(i).num_columns for i in range(m.num_row_groups)), 'grid_p95_bytes':sorted(v[2] for v in results[50:])[math.ceil(.95*len(results[50:]))-1],'seconds':elapsed,'integrity':'passed','geo':geo,'missing_bbox_stats':sum(b is None for b,n,z in gs),'median_span':[statistics.median(s[j] for s in spans) for j in (0,1)] if spans else None,'buenos_aires_001_bytes':results[0][2],'grid_mean_bytes':statistics.mean(v[2] for v in results[50:]),'grid_median_bytes':statistics.median(v[2] for v in results[50:]),'named_mean_bytes':statistics.mean(v[2] for v in results[:50])}
  report['variants'][key]['by_scale']={str(scale):{'mean_bytes':statistics.mean(v[2] for (label,_),v in zip(queries,results) if label.endswith('@'+str(scale))),'p95_bytes':(lambda z:z[math.ceil(.95*len(z))-1])(sorted(v[2] for (label,_),v in zip(queries,results) if label.endswith('@'+str(scale))))} for scale in (0.01,0.1,0.5,2,5)}
  print(key, 'MB',round(path.stat().st_size/1e6,2),'Buenos Aires 0.01 MB',round(results[0][2]/1e6,2),'grid mean MB',round(report['variants'][key]['grid_mean_bytes']/1e6,2),flush=True)
  (a.out/'report.partial.json').write_text(json.dumps(report,indent=2))
for filename,header,data in [('queries.csv',['variant','query','candidate_groups','candidate_rows','candidate_compressed_bytes'],rows),('row_groups.csv',['variant','row_group','rows','compressed_bytes','xmin','ymin','xmax','ymax'],groups)]:
 with (a.out/filename).open('w',newline='') as f: w=csv.writer(f); w.writerow(header); w.writerows(data)
(a.out/'report.json').write_text(json.dumps(report,indent=2)); (a.out/'report.partial.json').unlink(missing_ok=True)
reference=report['variants']['baseline_122880']
ranked=sorted(report['variants'],key=lambda k:report['variants'][k]['grid_mean_bytes'])
with (a.out/'ranking.csv').open('w',newline='') as f:
 w=csv.writer(f); w.writerow(['variant','grid_mean_bytes','grid_reduction_pct','named_mean_bytes','grid_p95_bytes','file_bytes','footer_bytes','column_chunks','row_groups','seconds'])
 for k in ranked:
  v=report['variants'][k]; w.writerow([k,v['grid_mean_bytes'],100*(1-v['grid_mean_bytes']/reference['grid_mean_bytes']),v['named_mean_bytes'],v['grid_p95_bytes'],v['file_bytes'],v['footer_bytes'],v['column_chunks'],v['row_groups'],v['seconds']])
print('Best grid mean:',ranked[0]); print('Report:',a.out/'report.json')
