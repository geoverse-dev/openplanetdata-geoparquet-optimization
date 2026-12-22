import argparse,csv,json,random,statistics,subprocess,threading,time,math,sys
from pathlib import Path
from range_server import RangeServer
NAMES=['baseline_122880']+[f'hilbert_large_last_1_{n}' for n in (122880,61440,30720,15360)]
def q(s): return "'"+str(s).replace("'","''")+"'"
def write(path,rows):
    if not rows:return
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def main():
    p=argparse.ArgumentParser(); p.add_argument('--files',type=Path,required=True); p.add_argument('--queries',type=Path,required=True); p.add_argument('--out',type=Path,required=True); p.add_argument('--duckdb',default='duckdb'); p.add_argument('--mode',choices=['quick','full'],default='quick'); p.add_argument('--threads',type=int,default=8); p.add_argument('--memory',default='48GB'); p.add_argument('--repeats',type=int,default=2); a=p.parse_args()
    a.files=a.files.resolve(); a.out=a.out.resolve(); a.out.mkdir(parents=True,exist_ok=True); (a.out/'spill').mkdir(exist_ok=True)
    for n in NAMES:
        if not (a.files/(n+'.parquet')).is_file(): p.error('Missing '+n+'.parquet')
    report=json.loads(a.queries.read_text()); queries=report['queries']; rng=random.Random(42)
    if a.mode=='quick':
        labels=[k for k in queries if k.split('@')[0] in ('Buenos_Aires','Tandil','rural_Patagonia') and k.split('@')[1] in ('0.01','0.5','5')]
    else: labels=list(queries)
    if not labels: p.error('No queries selected')
    subprocess.run([a.duckdb,'-c','INSTALL spatial; INSTALL httpfs;'],check=True)
    setup=f"LOAD spatial; LOAD httpfs; SET threads={a.threads}; SET memory_limit={q(a.memory)}; SET temp_directory={q(a.out/'spill')};"
    server=RangeServer(a.files); threading.Thread(target=server.serve_forever,daemon=True).start()
    rows=[]; requests=[]; expected={}; errors=[]
    def execute(variant,mode,label,kind,sql,rep):
        mark=server.mark(); start=time.perf_counter()
        # Fresh CLI process per trial; OS cache is not cleared.
        profile=a.out/'profile.tmp.json'; profile.unlink(missing_ok=True)
        cmd=[a.duckdb,'-csv','-noheader','-c',setup+f"PRAGMA enable_profiling='json'; SET profiling_output={q(profile)};"+sql+';']
        result=subprocess.run(cmd,capture_output=True,text=True); elapsed=time.perf_counter()-start
        if result.returncode: raise RuntimeError(result.stderr+'\n'+sql)
        prof=json.loads(profile.read_text()) if profile.exists() else {}; profile.unlink(missing_ok=True)
        events=server.since(mark); key=(label,kind); value=result.stdout.strip()
        if kind!='metadata':
            if key in expected and expected[key]!=value: errors.append(dict(variant=variant,mode=mode,query=label,kind=kind,expected=expected[key],actual=value))
            else: expected[key]=value
        row=dict(variant=variant,mode=mode,query=label,kind=kind,repeat=rep,process_seconds=elapsed,query_seconds=prof.get('latency'),peak_buffer_bytes=prof.get('system_peak_buffer_memory'),duckdb_bytes_read=prof.get('total_bytes_read'),http_bytes=sum(e['bytes'] for e in events),http_requests=len(events),http_ranges=sum(bool(e['range']) for e in events),result=value)
        rows.append(row)
        for e in events: requests.append(dict(variant=variant,mode=mode,query=label,kind=kind,repeat=rep,**e))
    def flush():
        write(a.out/'local_benchmark.csv',[r for r in rows if r['mode']=='local']); write(a.out/'http_benchmark.csv',[r for r in rows if r['mode']=='http']); write(a.out/'http_requests.csv',requests)
        (a.out/'query_integrity.json').write_text(json.dumps(dict(mismatches=errors,checked_keys=len(expected)),indent=2))
    try:
        for rep in range(a.repeats):
            jobs=[(v,m,'metadata','metadata') for v in NAMES for m in ('local','http')]+[(v,m,l,k) for v in NAMES for m in ('local','http') for l in labels for k in ('bbox','intersects','features','highway')]; rng.shuffle(jobs)
            for i,(v,m,l,k) in enumerate(jobs):
                path=q(a.files/(v+'.parquet') if m=='local' else f'http://127.0.0.1:{server.server_port}/{v}.parquet'); source=f'read_parquet({path})'
                if k=='metadata': sql=f'SELECT count(*) FROM parquet_file_metadata({path})'
                else:
                    x,y,X,Y=map(float,queries[l]); bbox=f'bbox.xmax >= {x} AND bbox.xmin <= {X} AND bbox.ymax >= {y} AND bbox.ymin <= {Y}'; exact=f'{bbox} AND ST_Intersects(geometry, ST_MakeEnvelope({x},{y},{X},{Y}))'
                    if k=='bbox': sql=f'SELECT count(*) FROM {source} WHERE {bbox}'
                    elif k=='intersects': sql=f'SELECT count(*) FROM {source} WHERE {exact}'
                    elif k=='features': sql=f'SELECT count(*), bit_xor(hash(osm_type,osm_id,tags,bbox,ST_AsWKB(geometry))) FROM {source} WHERE {exact}'
                    else: sql=f"SELECT count(*), bit_xor(hash(osm_type,osm_id,tags)) FROM {source} WHERE {exact} AND map_contains(tags,'highway')"
                execute(v,m,l,k,sql,rep)
                if i%20==0: print(f'repeat {rep+1}: {i+1}/{len(jobs)} {v} {m} {k}',flush=True); flush()
    finally: server.shutdown(); server.server_close(); flush()
    ranking=[]
    for m in ('local','http'):
        for k in ('metadata','bbox','intersects','features','highway'):
            for v in NAMES:
                r=[x for x in rows if (x['mode'],x['kind'],x['variant'])==(m,k,v)]; t=[x['query_seconds'] if x['query_seconds'] is not None else x['process_seconds'] for x in r]; t.sort()
                if r: ranking.append(dict(mode=m,kind=k,variant=v,n=len(r),median_seconds=statistics.median(t),p95_seconds=t[math.ceil(.95*len(t))-1],mean_http_bytes=statistics.mean(x['http_bytes'] for x in r),mean_http_requests=statistics.mean(x['http_requests'] for x in r)))
    write(a.out/'ranking.csv',ranking); (a.out/'report.json').write_text(json.dumps(dict(duckdb=subprocess.check_output([a.duckdb,'--version'],text=True).strip(),mode=a.mode,queries=len(labels),trials=len(rows),mismatches=len(errors),ranking=ranking),indent=2)); print('Done:',a.out)
    if errors: sys.exit('Integrity mismatches: inspect query_integrity.json')
if __name__=='__main__': main()
