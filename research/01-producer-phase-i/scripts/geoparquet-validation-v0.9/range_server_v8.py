import http.server, re, threading, time, socket
from pathlib import Path
class RangeServer(http.server.ThreadingHTTPServer):
    daemon_threads=True
    request_queue_size=128
    def __init__(self, root):
        self.delay=0; self.rate=0; self.next_send=0; self.rate_lock=threading.Lock(); self.root=Path(root); self.events=[]; self.lock=threading.Lock()
        super().__init__(('127.0.0.1',0),Handler)
    def mark(self):
        with self.lock: return len(self.events)
    def since(self,n):
        with self.lock: return list(self.events[n:])
class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def setup(self):
        super().setup()
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    def log_message(self,*args): pass
    def do_HEAD(self): self.serve(False)
    def do_GET(self): self.serve(True)
    def serve(self,body):
        start=time.perf_counter(); sent=0; status=200; r=self.headers.get('Range',''); name=self.path.lstrip('/')
        p=self.server.root/name
        if '/' in name or not name.endswith('.parquet') or not p.is_file(): self.send_error(404); return
        size=p.stat().st_size; lo=0; hi=size-1
        if r:
            m=re.fullmatch(r'bytes=(\d*)-(\d*)',r)
            if not m or not any(m.groups()): self.send_error(416); return
            a,b=m.groups(); lo=int(a) if a else max(0,size-int(b)); hi=min(size-1,int(b)) if a and b else size-1
            if lo>hi: self.send_error(416); return
            status=206
        time.sleep(self.server.delay)
        self.send_response(status); self.send_header('Accept-Ranges','bytes'); self.send_header('Content-Type','application/octet-stream'); self.send_header('Content-Length',str(hi-lo+1))
        if status==206: self.send_header('Content-Range',f'bytes {lo}-{hi}/{size}')
        self.end_headers()
        try:
            if body:
                with p.open('rb') as f:
                    f.seek(lo); left=hi-lo+1
                    while left:
                        data=f.read(min(left,64*1024))
                        if not data: break
                        
                        if self.server.rate:
                            with self.server.rate_lock:
                                now=time.monotonic(); end=max(now,self.server.next_send)+len(data)/self.server.rate; self.server.next_send=end
                            time.sleep(max(0,end-time.monotonic()))
                        self.wfile.write(data); sent+=len(data); left-=len(data)
        except (BrokenPipeError,ConnectionResetError): pass
        finally:
            with self.server.lock: self.server.events.append(dict(method=self.command,file=name,range=r,status=status,bytes=sent,seconds=time.perf_counter()-start,offset=lo))
