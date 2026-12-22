import os,json,csv,subprocess,threading,random,time
from pathlib import Path
from range_server_v8 import RangeServer
files=Path(os.environ['FILES']);out=Path(os.environ['OUT']);out.mkdir(parents=True,exist_ok=False)
queries=json.loads(Path(os.environ['QUERIES']).read_text())['queries']
labels=[k for k in queries if k.split('@')[0] in ('Buenos_Aires','Tandil','rural_Patagonia') and k.split('@')[-1] in ('0.01','0.5','5','5.0')];assert len(labels)==9,labels
server=RangeServer(files);threading.Thread(target=server.serve_forever,daemon=True).start()
names=['baseline_122880','hilbert_large_last_1_122880']; jobs=[(n,k,op,mode,d,r) for n in names for k in labels for op in ('ids','geometry') for mode,d,r in [('local',0,0),('http',0,0),('http',0,500),('http',30,500)]];random.Random(42).shuffle(jobs)
rows=[];events=[];checks={};errors=[]
try:
 for i,(n,k,op,mode,d,r) in enumerate(jobs):
  print(f'{i+1}/{len(jobs)} {n} {k} {op} {mode} {d}ms {r}Mbps',flush=True)
  server.delay=d/1000;server.rate=r*1e6/8;server.next_send=0;mark=server.mark()
  source=str(files/(n+'.parquet')) if mode=='local' else f'http://127.0.0.1:{server.server_port}/{n}.parquet'
  cmd=['java','--enable-preview','-Xmx8g','-jar','java/target/parquetry-bench.jar',source,op,*map(str,queries[k])]
  p=subprocess.Popen(cmd,stdout=subprocess.PIPE,text=True)
  for line in p.stdout:
   if not line.startswith('V9,'):continue
   _,phase,ms,count,s,x=line.strip().split(',');time.sleep(.02);ev=server.since(mark);mark+=len(ev)
   row=dict(variant=n,query=k,operation=op,mode=mode,delay_ms=d,mbps=r,phase=phase,ms=float(ms),rows=int(count),checksum_sum=s,checksum_xor=x,http_bytes=sum(e['bytes'] for e in ev),http_requests=len(ev));rows.append(row)
   for e in ev:events.append(dict(job=i,phase=phase,**e))
   if phase!='open':
    key=(k,op);value=(count,s,x);old=checks.setdefault(key,value)
    if old!=value:errors.append(dict(job=i,key=key,expected=old,actual=value))
  if p.wait():raise RuntimeError(f'Java failed at job {i}')
  if len(rows)!=3*(i+1):raise RuntimeError('missing Java output')
  for name,data in [('trials.csv',rows),('http_requests.csv',events)]:
   if data:
    with (out/name).open('w') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
finally:
 server.shutdown();(out/'query_integrity.json').write_text(json.dumps(dict(checked_keys=len(checks),mismatches=errors),indent=2))
if errors:raise SystemExit('integrity mismatch')
