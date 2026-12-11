"""R24 public links and mobile header: direct local navigation by default.
--bridge is the restricted-runner alternative. Both modes use the actual
publication builder and serve only local bytes; no real external site is opened.
"""
import json
import re
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright
from adult_test_wait import wait_predicate
from test_adult_r24 import ROOT, SITE, ARTICLE, GITHUB, DATASET, PINNED, publish
from test_adult_visual_browser import launch
from serve import Handler

BRIDGE = '--bridge' in sys.argv
OUT = ROOT/'evidence/adult_r24'
LINKS = [('紹介記事（note）',ARTICLE),('研究資料（GitHub）',GITHUB),('勝敗表（Hugging Face）',DATASET)]


class Quiet(Handler):
    def log_message(self, *args):
        pass


class Site:
    def __init__(self, directory):
        self.dir = directory
        self.server = ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(directory)))
        self.thread = threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}/'
        self.requests = []
        self.errors = []

    def close(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()

    def http(self, path, headers):
        self.requests.append(path)
        # Published table bytes are simulated by the bundled v2 table. No remote calls.
        if path.startswith(PINNED+'data/'):
            target = self.url+'data/v2/'+path[len(PINNED+'data/'):]
        else:
            target = urllib.parse.urljoin(self.url,path)
        if not target.startswith(self.url):
            return dict(status=503,headers={},body=[])
        try:
            response = urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=8)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return dict(status=response.status,headers=dict(response.headers.items()),body=list(response.read()))

    def boot(self,p,adult,tab=None):
        page = 'adult.html' if adult else 'index.html'
        css = 'style.css' if adult else 'kids.css'
        module = 'app.mjs' if adult else 'kids.mjs'
        p.on('pageerror',lambda e:self.errors.append(str(e)))
        def route(r):
            url = r.request.url
            if url.startswith(self.url):
                self.requests.append(url);r.continue_()
            elif url.startswith(PINNED+'data/'):
                headers = {k:v for k,v in r.request.headers.items() if k.lower()=='range'}
                response = self.http(url,headers)
                safe_headers = {k:v for k,v in response['headers'].items() if k.lower() not in ('transfer-encoding','connection','content-encoding','content-length')}
                safe_headers['Access-Control-Allow-Origin']='*'
                safe_headers['Access-Control-Expose-Headers']='Content-Range, Accept-Ranges'
                r.fulfill(status=response['status'],headers=safe_headers,body=bytes(response['body']))
            else:
                self.requests.append(url);r.abort()
        p.route('**/*',route)
        if not BRIDGE:
            p.goto(self.url+page+("#"+tab if tab else ""))
        else:
            p.expose_function('__http',self.http)
            html = (self.dir/page).read_text(encoding='utf-8').replace(f'<link rel="stylesheet" href="{css}">','<style>'+(self.dir/css).read_text(encoding='utf-8')+'</style>').replace(f'<script type="module" src="{module}"></script>','')
            p.set_content(html)
            p.evaluate('''()=>{const stores=[new Map(),new Map()];['localStorage','sessionStorage'].forEach((k,i)=>{const m=stores[i];Object.defineProperty(window,k,{configurable:true,value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k)}})});window.fetch=async(path,opt={})=>{const r=await window.__http(String(path),opt.headers||{});return new Response(Uint8Array.from(r.body),{status:r.status,headers:r.headers})}}''')
            if tab:p.evaluate('tab=>location.hash=tab',tab)
            names = ('model.mjs','data.mjs','ai.mjs','config.mjs')+ (('app.mjs',) if adult else ('kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs'))
            code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (self.dir/name).read_text(encoding='utf-8'),flags=re.M).replace('export ', '') for name in names)
            p.add_script_tag(content=code)
        if adult:
            if tab=='records':expect(p.locator('#adult-record-transfer')).to_be_visible()
            else:expect(p.locator('.board')).to_be_visible()
            expect(p.locator('#coverage')).to_be_hidden(timeout=15000)
        else:
            expect(p.locator('#kids')).to_have_attribute('data-screen','home')

    def check_no_outside(self):
        assert not self.errors,self.errors
        unexpected = [u for u in self.requests if urllib.parse.urlsplit(u).scheme in ('http','https') and not u.startswith((self.url,PINNED+'data/'))]
        assert not unexpected,unexpected
        # The landing pages are never loaded by rendering a link list.
        assert all(url not in self.requests for _,url in LINKS),self.requests


def check_links(p,selector,expected,adult):
    details=p.locator(selector)
    if not expected:
        expect(details).to_have_count(0)
        expect(details.locator('a')).to_have_count(0)
        return
    expect(details).to_be_visible()
    expect(details.locator('a')).to_have_count(len(expected))
    assert details.evaluate('e=>e.tagName')=='SECTION'
    expect(details.locator('h2')).to_have_text('記事・公開資料へのリンク')
    expect(details.locator('details,summary')).to_have_count(0)
    if not adult:
        expect(p.locator('.parent-help > section.parent-box.parent-public-links')).to_have_count(1)
    for i,(text,url) in enumerate(expected):
        a=details.locator('a').nth(i)
        expect(a).to_be_visible();expect(a).to_have_text(text)
        expect(a).to_have_attribute('href',url)
        expect(a).to_have_attribute('target','_blank')
        expect(a).to_have_attribute('rel','noopener noreferrer')
    wait_predicate(lambda:details.evaluate('e=>e.scrollWidth<=e.clientWidth+1'))


def header(p,width):
    # The brand and both links must fit in the same row, with real hit targets.
    geometry='''()=>{const r=e=>{const x=e.getBoundingClientRect();return [x.left,x.right,x.top,x.bottom,x.width,x.height]},h=document.querySelector('.header'),b=document.querySelector('.brand'),t=b.querySelector('strong'),e=b.querySelector('.eyebrow'),links=[...document.querySelectorAll('.header-links a')];return {header:r(h)[5],brand:r(b),title:r(t),eyebrow:r(e),links:links.map(r),hits:links.map(l=>{const x=l.getBoundingClientRect();return l.contains(document.elementFromPoint(x.x+x.width/2,x.y+x.height/2))}),overflow:document.documentElement.scrollWidth>innerWidth}}'''
    def valid():
        d=p.evaluate(geometry);b=d['brand'];t=d['title'];e=d['eyebrow'];links=d['links']
        return (not d['overflow'] and b[0]>=0 and b[1]<=links[0][0]+.1 and max(t[1],e[1])<=links[0][0]+.1
                and len(links)==2 and links[0][1]<=links[1][0]+.1 and all(r[1]<=width and r[2]<t[3] and r[3]>t[2] and r[4]>=44 and r[5]>=44 for r in links)
                and all(d['hits']) and e[5]>0 and d['header']<=(60 if width<=650 else 64)+.1)
    wait_predicate(valid)
    expect(p.locator('.kid-return')).to_have_attribute('href','./index.html')
    expect(p.locator('.records-entry')).to_have_attribute('href','#records')
    expect(p.locator('.brand strong')).to_have_text('マンカラ研究室')
    expect(p.locator('.brand .eyebrow')).to_have_text('MANCALA LAB / BASIC')
    return p.evaluate(geometry)


def shot(p,name,target=None):
    if target is not None:target.evaluate('e=>e.scrollIntoView({block:"center",behavior:"instant"})')
    p.screenshot(path=str(OUT/f'{name}.png'),animations='disabled')


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    metrics=[]
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        base=Path(tmp);full=base/'published';partial=base/'without_article';no_github=base/'without_github'
        publish(full);publish(partial,article='');publish(no_github,github='')
        browser=launch(pw);print('Browser',browser.version,'bridge' if BRIDGE else 'direct',flush=True)
        for name,directory,expected in [('published',full,LINKS),('without_article',partial,LINKS[1:]),('without_github',no_github,[LINKS[0],LINKS[2]]),('development',SITE,[])]:
            site=Site(directory)
            try:
                sizes=[(320,568),(390,844),(412,839),(1366,657)] if name=='published' else [(412,839)]
                for width,height in sizes:
                    p=browser.new_page(viewport={'width':width,'height':height},has_touch=width<900,is_mobile=width<900,device_scale_factor=1,reduced_motion='reduce')
                    site.boot(p,True)
                    if width<900 or width==1366:
                        metrics.append({'case':name,'width':width,**header(p,width)})
                    if name=='published':shot(p,f'adult_header_{width}')
                    expect(p.locator('.adult-transfer,.adult-public-links')).to_have_count(0)
                    p.locator('.records-entry').click();expect(p.locator('body')).to_have_attribute('data-tab','records')
                    expect(p.locator('.adult-transfer')).to_be_visible()
                    check_links(p,'.adult-public-links',expected,True)
                    if name=='published' and width in (412,1366):shot(p,f'adult_links_{width}',p.locator('.adult-public-links'))
                    p.locator('nav [data-tab=play]').click();expect(p.locator('body')).to_have_attribute('data-tab','play')
                    expect(p.locator('.adult-transfer,.adult-public-links')).to_have_count(0)
                    p.close()
                p=browser.new_page(viewport={'width':412,'height':839},has_touch=True,is_mobile=True,device_scale_factor=1,reduced_motion='reduce')
                site.boot(p,False)
                expect(p.locator('.parent-public-links')).to_have_count(0)
                p.locator('#parent').click();expect(p.locator('#kids')).to_have_attribute('data-screen','parent')
                parent=p.locator('.parent-help');expect(parent.locator('h2')).to_have_count(10 if expected else 9)
                save=parent.locator('.parent-box').filter(has=p.get_by_role('heading',name='保存と通信',exact=True))
                expect(save).not_to_contain_text('名前');expect(save).not_to_contain_text('年齢')
                for text in ('この端末の中だけに保存','どこにも送りません','広告やアクセス解析はなく','外部の画像やフォントも読み込みません'):
                    expect(save).to_contain_text(text)
                if name=='published':shot(p,'kids_privacy',save)
                check_links(p,'.parent-public-links',expected,False)
                if name=='published':shot(p,'kids_links',p.locator('.parent-public-links'))
                p.locator('#home-link').click();expect(p.locator('#kids')).to_have_attribute('data-screen','home');expect(p.locator('.parent-public-links')).to_have_count(0)
                p.close();site.check_no_outside();print('PASS',name,'header, standalone visible links, URLs/empty omission, parent copy and no external landing requests',flush=True)
            finally:site.close()
        browser.close()
    (OUT/'header_geometry.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('R24 BROWSER PASS',flush=True)

if __name__=='__main__':run()
