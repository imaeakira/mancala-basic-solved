"""Local static preview server with single byte Range support; no app backend."""
import argparse,re,os,shutil
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
class Handler(SimpleHTTPRequestHandler):
    def send_head(self):
        self.limit=None
        request=self.headers.get('Range')
        path=self.translate_path(self.path)
        if not request or not os.path.isfile(path): return super().send_head()
        f=open(path,'rb'); size=os.fstat(f.fileno()).st_size
        m=re.fullmatch(r'bytes=(\d+)-(\d+)',request)
        if not m or not 0<=int(m[1])<=int(m[2])<size:
            f.close();self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.end_headers();return None
        lo,hi=map(int,m.groups()); self.limit=hi-lo+1;f.seek(lo);self.send_response(206);self.send_header('Content-Type',self.guess_type(path));self.send_header('Content-Length',str(self.limit));self.send_header('Content-Range',f'bytes {lo}-{hi}/{size}');self.send_header('Accept-Ranges','bytes');self.end_headers();return f
    def copyfile(self,source,outputfile):
        if self.limit is None:return shutil.copyfileobj(source,outputfile)
        remain=self.limit
        while remain:
            b=source.read(min(remain,65536))
            if not b:break
            outputfile.write(b);remain-=len(b)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=8765);p.add_argument('--directory',type=Path,default=Path(__file__).resolve().parent.parent/'site');a=p.parse_args();server=ThreadingHTTPServer(('127.0.0.1',a.port),partial(Handler,directory=str(a.directory)));print(f'http://127.0.0.1:{a.port}/',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
