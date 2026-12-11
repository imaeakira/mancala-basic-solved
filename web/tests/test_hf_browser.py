"""Three local origins, HTTP redirects, CORS headers and v2 UI. --bridge for restricted runtimes."""
import sys,threading,tempfile,shutil,os,json,re,urllib.request,urllib.error,urllib.parse
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
from make_test_data import Solver
from make_reach_fixture import write_reach
from to_web import convert
from webdata import Reader
from model import N6,unrank
from playwright.sync_api import sync_playwright,expect
SEED=(0,0,1,0,1,2,0,0,0,2,0,2)
class Quiet(Handler):
    def log_message(self,*args):pass
class Cors(Quiet):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin','*');self.send_header('Access-Control-Expose-Headers','Content-Range,RateLimit,Content-Length');self.send_header('Access-Control-Allow-Headers','range');self.send_header('Access-Control-Allow-Methods','GET, OPTIONS');super().end_headers()
    def do_OPTIONS(self):self.send_response(200);self.end_headers()

def run():
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t);src=tmp/'raw';out=tmp/'web';Solver(8).write(src);write_reach(src,SEED,6);convert(src,out,dense_max=6);r=Reader(out);entry=next(b for b in r.blocks.values() if b['kind']=='sparse' and b['A'] and b['B'] and b['count']);A,B=entry['A'],entry['B'];ids={r.number_at(entry,j) for j in range(entry['count'])};miss=next(i for i in range(entry['positions']) if i not in ids);a,j=divmod(miss,N6[B]);absent=unrank(A,a)+unrank(B,j)
        site=tmp/'site';shutil.copytree(ROOT/'site',site);calls=[];state={'busy':False};servers=[]
        def start(handler,directory):
            s=ThreadingHTTPServer(('127.0.0.1',0),partial(handler,directory=str(directory)));threading.Thread(target=s.serve_forever,daemon=True).start();servers.append(s);return f'http://127.0.0.1:{s.server_port}'
        class CDN(Cors):
            def do_GET(self):calls.append(('cdn',self.path,self.headers.get('Range')));super().do_GET()
        cdn=start(CDN,out)
        class Resolve(Cors):
            def do_GET(self):
                calls.append(('resolve',self.path,self.headers.get('Range')))
                if self.path.startswith('/cache/'):
                    self.path=self.path.removeprefix('/cache');return super().do_GET()
                if state['busy']:
                    self.send_response(429);self.send_header('RateLimit','"resolvers";r=0;t=12');self.send_header('Content-Length','0');self.end_headers();return
                self.send_response(307 if self.path.endswith('.idx') or self.path.endswith('.json') else 302)
                self.send_header('Location',('/cache' if self.path.endswith(('.idx','.json')) else cdn)+self.path);self.send_header('Content-Length','0');self.end_headers()
        remote=start(Resolve,out);pages=start(Quiet,site);config=(site/'config.mjs').read_text(encoding='utf-8').replace("DATA_BASE='./data/'",f"DATA_BASE='{remote}/'").replace('FALLBACK_MAX=20','FALLBACK_MAX=6');(site/'config.mjs').write_text(config, encoding='utf-8')
        # Check both OPTIONS paths using an actual HTTP request.
        for url in (remote+'/v2/manifest.json',cdn+'/v2/manifest.json'):
            with urllib.request.urlopen(urllib.request.Request(url,method='OPTIONS',headers={'Origin':pages,'Access-Control-Request-Method':'GET','Access-Control-Request-Headers':'range'})) as res:assert res.status==200 and 'range' in res.headers['Access-Control-Allow-Headers']
        bridged='--bridge' in sys.argv
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox']);p=browser.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
                def boot(page):
                    if not bridged:page.goto(pages+'/adult.html#research');return
                    def bridge(path,headers):
                        url=urllib.parse.urljoin(pages+'/',path);headers={**headers,'Origin':pages}
                        try:resp=urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=5)
                        except urllib.error.HTTPError as e:resp=e
                        with resp:
                            h=dict(resp.headers.items());remote_url=resp.geturl();cross=not remote_url.startswith(pages+'/')
                            if cross and h.get('Access-Control-Allow-Origin') not in ('*',pages):raise ValueError('CORS blocked (simulated)')
                            return dict(status=resp.status,headers=h,body=list(resp.read()),url=remote_url)
                    page.expose_function('__http',bridge);html=(site/'adult.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="style.css">','').replace('<script type="module" src="app.mjs"></script>','');page.set_content(html);page.evaluate("location.hash='research';window.fetch=async(path,opt={})=>{const r=await window.__http(path,opt.headers||{});const res=new Response(Uint8Array.from(r.body),{status:r.status,headers:r.headers});Object.defineProperty(res,'url',{value:r.url});return res}")
                    code='\n'.join(re.sub(r'^import .*?;\s*$', '',(site/name).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for name in ('model.mjs','data.mjs','ai.mjs','config.mjs','app.mjs'));page.add_script_tag(content=code)
                def enter_seed(page):
                    for i,v in enumerate(SEED):page.locator(f'.board-editor [data-board-index="{i}"]').fill(str(v))
                    page.get_by_role('button',name='この盤面を調べる').click()
                boot(p);enter_seed(p);expect(p.locator('.research-position-value')).to_have_text('手番側：勝ち');assert any(a=='cdn' and ran for a,_,ran in calls);assert any(a=='resolve' and '/cache/' in path and ran for a,path,ran in calls);print('PASS real HTTP 302 cross-origin / 307 same-origin / Range / OPTIONS')
                for i,v in enumerate(absent):p.get_by_role('spinbutton',name=f'{"手番側" if i<6 else "相手"}の穴{i+1 if i<6 else i+2}番',exact=True).fill(str(v))
                p.get_by_role('button',name='この盤面を調べる').click();expect(p.locator('.research-position-value')).to_have_text('手番側：未収録');expect(p.get_by_text('初期局面から到達できない局面のため、表に載っていません',exact=True)).to_be_visible();print('PASS sparse absent visible, not loss')
                state['busy']=True;q=browser.new_page();boot(q);expect(q.locator('#coverage')).to_contain_text('表の置き場が混んでいます');enter_seed(q);expect(q.locator('.actions .tag').first).to_be_visible();before=len(calls)
                for i,v in enumerate((0,1,0,1,0,0,0,1,0,1,0,0)):q.get_by_role('spinbutton',name=f'{"手番側" if i<6 else "相手"}の穴{i+1 if i<6 else i+2}番',exact=True).fill(str(v))
                q.get_by_role('button',name='この盤面を調べる').click();expect(q.get_by_text('同梱表で確定',exact=False).first).to_be_visible();assert len(calls)==before;print('PASS 429 visible + local-first exact value without remote requests');assert not errors,errors;browser.close()
        finally:
            for s in servers:s.shutdown();s.server_close()
if __name__=='__main__':run()
