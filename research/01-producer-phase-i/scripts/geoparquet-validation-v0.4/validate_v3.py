#!/usr/bin/env python3
import argparse, csv, json, math, random, statistics, subprocess, time, importlib.util
from pathlib import Path
import pyarrow.parquet as pq
p=argparse.ArgumentParser(); p.add_argument('--repo',type=Path,required=True); p.add_argument('--input',type=Path,default=Path('data-uy/input.parquet')); p.add_argument('--out',type=Path,default=Path('results-uy-v3')); p.add_argument('--duckdb',default='duckdb'); p.add_argument('--memory',default='8GB'); p.add_argument('--threads',type=int,default=4); a=p.parse_args()
if not a.input.is_file(): p.error('Input parquet not found')
a.out.mkdir(parents=True,exist_ok=True); spill=a.out/'spill'; spill.mkdir(exist_ok=True)
def q(x): return "'"+str(x).replace("'","''")+"'"
setup=f"INSTALL spatial; LOAD spatial; SET memory_limit={q(a.memory)}; SET threads={a.threads}; SET temp_directory={q(spill.resolve())}; SET preserve_insertion_order=true;"
def run(sql): return subprocess.check_output([a.duckdb,'-csv','-noheader','-c',setup+sql],text=True).strip()
source=q(a.input.resolve()); spec=importlib.util.spec_from_file_location('layout',a.repo/'workflows/utils/geoparquet_layout.py'); layout=importlib.util.module_from_spec(spec); spec.loader.exec_module(layout)
base='bbox.xmin, bbox.ymin, bbox.xmax, bbox.ymax'; hilbert=layout.SPATIAL_ORDER
# Interleave 16-bit quantized bbox-center coordinates, using fixed world bounds.
x='CAST(floor(greatest(0,least(65535,((bbox.xmin+bbox.xmax)/2+180)*65535/360))) AS BIGINT)'; y='CAST(floor(greatest(0,least(65535,((bbox.ymin+bbox.ymax)/2+90)*65535/180))) AS BIGINT)'
morton='CASE WHEN bbox.xmin IS NULL OR bbox.xmax IS NULL OR bbox.ymin IS NULL OR bbox.ymax IS NULL THEN NULL ELSE ('+' + '.join(f'((({v} >> {i}) & 1) << {2*i+j})' for i in range(16) for j,v in enumerate((x,y)))+') END NULLS LAST, osm_type, osm_id'
sizes=(15360,30720,61440,122880,245760)
span='greatest(bbox.xmax-bbox.xmin,bbox.ymax-bbox.ymin)'
orders={'baseline':base,'hilbert':hilbert}
for threshold in (0.1,0.25,0.5,1,2):
 for name,order in (('hilbert',hilbert),('baseline',base)):
  orders[f'{name}_large_last_{threshold}']=f'CASE WHEN {span} > {threshold} THEN 1 ELSE 0 END, '+order
orders['hilbert_size_classes']=f'CASE WHEN {span} > 2 THEN 4 WHEN {span} > 0.5 THEN 3 WHEN {span} > 0.1 THEN 2 WHEN {span} > 0.01 THEN 1 ELSE 0 END, '+hilbert
# Named queries plus reproducible feature-centered samples inside an approximate Uruguay envelope.
queries=[('Montevideo',[-56.25,-34.95,-56.10,-34.80]),('Salto',[-58.05,-31.45,-57.90,-31.30]),('Punta_del_Este',[-55.05,-35.00,-54.90,-34.85]),('Durazno',[-56.08,-33.48,-55.93,-33.33]),('regional',[-57.0,-34.9,-55.0,-33.5])]
# Deterministic grid; includes some border/water cells, reported separately from named queries.
for i in range(10):
 for j in range(10):
  cx=-58.4+(i+.5)*5.3/10; cy=-34.9+(j+.5)*4.8/10; queries.append((f'grid_{i}_{j}',[cx-.075,cy-.075,cx+.075,cy+.075]))
cols='osm_type, osm_id, tags, bbox, ST_AsWKB(geometry) AS geometry'; report={'duckdb':subprocess.check_output([a.duckdb,'--version'],text=True).strip(),'input':str(a.input),'queries':dict(queries),'variants':{}}
# Diagnose large geometries without dropping any.
(a.out/'large_geometries.csv').write_text('osm_type,osm_id,xmin,ymin,xmax,ymax,span_x,span_y\n'+run(f'SELECT osm_type,osm_id,bbox.xmin,bbox.ymin,bbox.xmax,bbox.ymax,bbox.xmax-bbox.xmin AS sx,bbox.ymax-bbox.ymin AS sy FROM read_parquet({source}) ORDER BY greatest(sx,sy) DESC NULLS LAST LIMIT 100;')+'\n')
rows=[]; groups=[]
for name,order in orders.items():
 for size in sizes:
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
  report['variants'][key]={'rows':m.num_rows,'row_groups':m.num_row_groups,'file_bytes':path.stat().st_size,'footer_bytes':m.serialized_size+8,'column_chunks':sum(m.row_group(i).num_columns for i in range(m.num_row_groups)), 'grid_p95_bytes':sorted(v[2] for v in results[5:])[94],'seconds':elapsed,'integrity':'passed','geo':geo,'missing_bbox_stats':sum(b is None for b,n,z in gs),'median_span':[statistics.median(s[j] for s in spans) for j in (0,1)] if spans else None,'montevideo_bytes':results[0][2],'grid_mean_bytes':statistics.mean(v[2] for v in results[5:]),'grid_median_bytes':statistics.median(v[2] for v in results[5:]),'named_mean_bytes':statistics.mean(v[2] for v in results[:5])}
  print(key, 'MB',round(path.stat().st_size/1e6,2),'Montevideo MB',round(results[0][2]/1e6,2),'grid mean MB',round(report['variants'][key]['grid_mean_bytes']/1e6,2),flush=True)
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
