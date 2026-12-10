"""Shared native/bridge browser setup for the R20 child UI tests."""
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
from playwright.sync_api import expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from serve import Handler

KEY = 'mancala-kids-r3'
SIZES = [(1366,657),(1280,720),(1536,730),(1440,900),(1920,970),
         (390,844),(360,640),(320,568),(844,390),(768,1024),(1024,768)]


# Observe rendered child text, including short-lived feedback and accessible labels.
# A parent paragraph may use kanji; its controls are checked separately by the UI tests.
HAN_MONITOR = r"""(()=>{
 const han=/[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]|データ/u,seen=new Set();window.__kidsHan=[];
 const visible=e=>!!e&&e.getClientRects().length>0&&getComputedStyle(e).visibility!=='hidden'&&!e.closest('[hidden],[aria-hidden="true"],script,style,noscript');
 const excluded=e=>e.closest('#kids')&&document.querySelector('#kids')?.dataset.screen==='parent';
 function record(e,text,kind){if(!text||!han.test(text)||!visible(e)||excluded(e))return;const screen=document.querySelector('#kids')?.dataset.screen||'loading',key=screen+'|'+kind+'|'+text;if(seen.has(key))return;seen.add(key);const event={screen,kind,text:text.trim(),element:e.tagName.toLowerCase()};window.__kidsHan.push(event);window.__reportKidsHan?.(event).catch(()=>{})}
 window.__checkKidsHan=()=>{if(!document.body)return;const walk=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let node;while(node=walk.nextNode())record(node.parentElement,node.nodeValue,'text');for(const e of document.querySelectorAll('[aria-label],[title]')){record(e,e.getAttribute('aria-label'),'aria-label');record(e,e.getAttribute('title'),'title')}};
 new MutationObserver(window.__checkKidsHan).observe(document,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['aria-label','title','hidden','class','style','data-screen']});document.addEventListener('DOMContentLoaded',window.__checkKidsHan);window.__checkKidsHan();
})()"""


class Quiet(Handler):
    def log_message(self, *args):
        pass


class KidsBrowser:
    def __init__(self, bridge=False):
        self.bridge = bridge
        self.server = ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')))
        threading.Thread(target=self.server.serve_forever,daemon=True).start()
        self.url = f'http://127.0.0.1:{self.server.server_port}/'
        self.errors = []
        names = ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs')
        self.code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (ROOT/'site'/n).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for n in names)

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def boot(self, p, stored=None, offline=False, round_record=None):
        stored = {'sound':False,'speed':'instant','speedVersion':2} if stored is None else stored
        p.on('pageerror',lambda e:self.errors.append(str(e)))
        p.expose_function('__reportKidsHan',lambda event:self.errors.append('child text: '+json.dumps(event,ensure_ascii=False)))
        if not self.bridge:
            p.add_init_script(HAN_MONITOR)
        if not self.bridge:
            p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(self.url) and not (offline and '/data/' in r.request.url) else r.abort())
            p.add_init_script(f'''(()=>{{Math.random=()=>0;if(!localStorage.getItem({json.dumps(KEY)}))localStorage.setItem({json.dumps(KEY)},{json.dumps(json.dumps(stored))})}})()''')
            p.goto(self.url)
        else:
            def http(path, headers):
                target = urllib.parse.urljoin(self.url,path)
                if not target.startswith(self.url) or (offline and '/data/' in target):
                    return dict(status=503,headers={},body=[])
                try:
                    r = urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=8)
                except urllib.error.HTTPError as e:
                    r = e
                with r:
                    return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
            p.expose_function('__http',http)
            html = (ROOT/'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">','<style>'+(ROOT/'site/kids.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="kids.mjs"></script>','')
            p.set_content(html)
            p.evaluate(HAN_MONITOR)
            p.evaluate('''([key,saved])=>{const m=new Map([[key,JSON.stringify(saved)]]);window.__store=m;Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k)},configurable:true});window.fetch=async(path,opt={})=>{const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})};Math.random=()=>0}''',[KEY,stored])
            p.evaluate('''r=>{const m=new Map(r?[['mancala-kids-round-v1',JSON.stringify(r)]]:[]);Object.defineProperty(window,'sessionStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k)},configurable:true})}''',round_record)
            p.add_script_tag(content=self.code)
        expect(p.locator('#kids')).to_have_attribute('data-screen','game' if round_record else 'home')

    @staticmethod
    def saved(p):
        return p.evaluate('(key)=>JSON.parse(localStorage.getItem(key))',KEY)

    @staticmethod
    def home(p):
        p.locator('#home-link').click()
        expect(p.locator('#kids')).to_have_attribute('data-screen','home')

    @staticmethod
    def screenshot(p, name, full=False):
        out = ROOT/'evidence/r20/screens'
        out.mkdir(parents=True,exist_ok=True)
        before=p.evaluate('()=>scrollY')
        if full:
            p.evaluate('()=>{scrollTo(0,0);return new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))}')
        p.screenshot(path=str(out/f'{name}.png'),full_page=full,animations='disabled')
        if full:
            p.evaluate('(y)=>scrollTo(0,y)',before)

    @staticmethod
    def child_text(p):
        events = p.evaluate('()=>{window.__checkKidsHan?.();return window.__kidsHan||[]}')
        assert not events,events

    @staticmethod
    def balances(p):
        d = KidsBrowser.saved(p)
        total = sum(d.get('wins',[]))+len(d.get('badges',[]))+d.get('bonusStars',0)
        usable = max(0,total-sum(d.get('paid',{}).values())-d.get('foodSpent',0))
        expect(p.locator('#stars')).to_have_text(f'★ {total}')
        expect(p.locator('#spendable-stars')).to_have_text(f'★ {usable}')
