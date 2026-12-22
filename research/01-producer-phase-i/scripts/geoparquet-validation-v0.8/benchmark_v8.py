import argparse,csv,json,random,statistics,subprocess,threading,time,math
from pathlib import Path
from range_server_v8 import RangeServer
NAMES=['baseline_122880','hilbert_large_last_1_122880']
KINDS=['bbox','intersects','features','highway']
def q(s): return "'"+str(s).replace("'","''")+"'"
def main():
 p=argparse.ArgumentParser()
 for n in ['files','queries','out']: p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--duckdb',default='duckdb');p.add_argument('--memory',default='48GB');p.add_argument('--threads',type=int,default=8);p.add_argument('--repeats',type=int,default=5);p.add_argument('--mode',choices=['quick','full'],default='quick');p.add_argument('--delays',default='0,10,30,80');p.add_argument('--rates',default='100,500,1000');a=p.parse_args()
 a.out=a.out.resolve();a.files=a.files.resolve();a.out.mkdir(parents=True,exist_ok=True);(a.out/'profiles').mkdir(exist_ok=True);(a.out/'spill').mkdir(exist_ok=True)
 if (a.out/'trials.csv').exists(): p.error('Use a new output directory')
 for v in NAMES:
  if not (a.files/(v+'.parquet')).is_file(): p.error('Missing '+v)
 queries=json.loads(a.queries.read_text())['queries'];labels=[k for k in queries if not k.startswith('grid_')]
 if a.mode=='quick': labels=[k for k in labels if k.split('@')[0] in ('Buenos_Aires','Tandil','rural_Patagonia') and k.split('@')[1] in ('0.01','0.5','5')]
 if not labels: p.error('No queries')
 delays=[int(x) for x in a.delays.split(',')];assert all(x>=0 for x in delays)
 subprocess.run([a.duckdb,'-c','INSTALL spatial; INSTALL httpfs;'],check=True)
 setup=f"LOAD spatial; LOAD httpfs; SET threads={a.threads}; SET memory_limit={q(a.memory)}; SET temp_directory={q(a.out/'spill')};"
 rates=[int(x) for x in a.rates.split(',')]; assert all(x>0 for x in rates)
 server=RangeServer(a.files);threading.Thread(target=server.serve_forever,daemon=True).start()
 jobs=[(v,m,d,b,l,k,r) for v in NAMES for m,d,b in [('local',0,0)]+[('http',d,b) for d in delays for b in rates] for l,k in [('metadata','metadata')]+[(l,k) for l in labels for k in KINDS] for r in range(a.repeats)]
 random.Random(42).shuffle(jobs);rows=[];expected={};errors=[]
 def sql_for(path,l,k):
  if k=='metadata':return f'SELECT count(*) FROM parquet_file_metadata({path})'
  x,y,X,Y=map(float,queries[l]);bbox=f'bbox.xmax >= {x} AND bbox.xmin <= {X} AND bbox.ymax >= {y} AND bbox.ymin <= {Y}';exact=f'{bbox} AND ST_Intersects(geometry, ST_MakeEnvelope({x},{y},{X},{Y}))';src=f'read_parquet({path})'
  if k=='bbox':return f'SELECT count(*) FROM {src} WHERE {bbox}'
  if k=='intersects':return f'SELECT count(*) FROM {src} WHERE {exact}'
  if k=='features':return f'SELECT count(*), bit_xor(hash(osm_type,osm_id,tags,bbox,ST_AsWKB(geometry))) FROM {src} WHERE {exact}'
  return f"SELECT count(*), bit_xor(hash(osm_type,osm_id,tags)) FROM {src} WHERE {exact} AND map_contains(tags,'highway')"
 def append(file,records):
  if not records:return
  new=not file.exists()
  with file.open('a',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(records[0]));
   if new:w.writeheader()
   w.writerows(records)
 try:
  for i,(v,m,d,b,l,k,r) in enumerate(jobs):
   server.delay=d/1000;server.rate=b*1000000/8;server.next_send=0;path=q(a.files/(v+'.parquet') if m=='local' else f'http://127.0.0.1:{server.server_port}/{v}.parquet');sql=sql_for(path,l,k)
   proc=subprocess.Popen([a.duckdb,'-csv','-noheader','-batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=None,text=True,bufsize=1)
   try:
    proc.stdin.write(setup+'\n');proc.stdin.flush()
    for phase in ['cold','warm']:
     profile=a.out/'profiles'/f'{i:06d}-{phase}.json';mark=server.mark();start=time.perf_counter();sentinel=f'END_V8_{i}_{phase}'
     proc.stdin.write(f"PRAGMA enable_profiling='json'; SET profiling_output={q(profile)}; {sql}; PRAGMA disable_profiling; SELECT '{sentinel}';\n");proc.stdin.flush();lines=[]
     while True:
      line=proc.stdout.readline()
      if not line:raise RuntimeError('DuckDB exited before marker')
      if line.strip()==sentinel:break
      lines.append(line.strip())
     elapsed=time.perf_counter()-start
     if not profile.exists():raise RuntimeError('Missing profile: '+str(profile))
     prof=json.loads(profile.read_text());events=server.since(mark);value='\n'.join(lines);key=(l,k)
     if k!='metadata':
      if key in expected and expected[key]!=value:errors.append(dict(job=i,phase=phase,query=l,kind=k,expected=expected[key],actual=value))
      else:expected[key]=value
     row=dict(job=i,variant=v,mode=m,delay_ms=d,mbps=b,query=l,kind=k,repeat=r,phase=phase,wall_seconds=elapsed,query_seconds=prof.get('latency'),cpu_seconds=prof.get('cpu_time'),peak_buffer_bytes=prof.get('system_peak_buffer_memory'),duckdb_bytes_read=prof.get('total_bytes_read'),http_bytes=sum(e['bytes'] for e in events),http_requests=len(events),result=value)
     
     def operators(node,depth=0):
      yield dict(job=i,phase=phase,variant=v,mode=m,delay_ms=d,mbps=b,query=l,kind=k,depth=depth,operator=node.get('operator_name','ROOT'),seconds=node.get('operator_timing'),cpu_seconds=node.get('cpu_time'),rows=node.get('operator_cardinality'),rows_scanned=node.get('operator_rows_scanned'),extra=json.dumps(node.get('extra_info',{})))
      for child in node.get('children',[]): yield from operators(child,depth+1)
     append(a.out/'operators.csv',list(operators(prof)))
     rows.append(row);append(a.out/'trials.csv',[row]);append(a.out/'http_requests.csv',[dict(job=i,phase=phase,delay_ms=d,mbps=b,**e) for e in events]);
   finally:
    proc.stdin.close();proc.wait(timeout=30);proc.stdout.close()
   if i%10==0:print(f'{i+1}/{len(jobs)} pairs: {v} {m} {d}ms {b}Mbps {l} {k}',flush=True)
 finally:
  server.shutdown();server.server_close();(a.out/'query_integrity.json').write_text(json.dumps(dict(mismatches=errors,checked_keys=len(expected)),indent=2))
 groups={}
 for row in rows:groups.setdefault(tuple(row[x] for x in ('variant','mode','delay_ms','mbps','kind','phase')),[]).append(row)
 ranking=[]
 for key,rr in sorted(groups.items()):
  t=sorted(x['query_seconds'] if x['query_seconds'] is not None else x['wall_seconds'] for x in rr);ranking.append(dict(zip(('variant','mode','delay_ms','mbps','kind','phase'),key),n=len(rr),median_seconds=statistics.median(t),p95_seconds=t[math.ceil(.95*len(t))-1],mean_http_bytes=statistics.mean(x['http_bytes'] for x in rr),mean_http_requests=statistics.mean(x['http_requests'] for x in rr),mean_wall_seconds=statistics.mean(x['wall_seconds'] for x in rr)))
 append(a.out/'ranking.csv',ranking);(a.out/'report.json').write_text(json.dumps(dict(mode=a.mode,queries=len(labels),trials=len(rows),mismatches=len(errors),duckdb=subprocess.check_output([a.duckdb,'--version'],text=True).strip(),ranking=ranking),indent=2))
 if errors:raise SystemExit('Integrity mismatches')
if __name__=='__main__':main()
