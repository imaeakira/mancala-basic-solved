"""R7 real Chromium operations, exact local table, screenshot evidence.
Use --bridge only when native navigation is blocked; requests reach the same local Range server.
"""
from kids_visual_support import visual_check, visual_expect
import json, os, re, shutil, sys, threading, urllib.error, urllib.parse, urllib.request
from functools import partial
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
from model import sow,terminal
from webdata import Reader
class Quiet(Handler):
    def log_message(self,*args):pass


def run():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/';bridge='--bridge' in sys.argv;errors=[];fixture=Reader(ROOT/'site/data')
    def boot(p,shared=None):
        p.on('pageerror',lambda e:errors.append(str(e)))
        if not bridge:
            p.add_init_script('Math.random=()=>0;window.__failFetch=false;const nativeFetch=window.fetch.bind(window);window.fetch=(...args)=>window.__failFetch?Promise.reject(Error("offline")):nativeFetch(...args)');p.goto(url);return
        def http(path,headers):
            target=urllib.parse.urljoin(url,path);assert target.startswith(url),target
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
            except urllib.error.HTTPError as e:r=e
            with r:return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
        p.expose_function('__http',http)
        html=(ROOT/'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">','<style>'+(ROOT/'site/kids.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="kids.mjs"></script>','')
        p.set_content(html)
        p.evaluate('''saved=>{const m=new Map(Object.entries(saved));Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.__store=m;window.__failFetch=false;window.fetch=async(path,opt={})=>{if(window.__failFetch)throw Error("offline");const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})};Math.random=()=>0}''',shared or {})
        code='\n'.join(re.sub(r'^import .*?;\s*$', '',(ROOT/'site'/n).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs'))
        p.add_script_tag(content=code)
    def home(p):p.locator('#home-link').click()
    def start(p,n=1,challenge=False,side='first'):
        home(p);p.get_by_role('button',name='ヒントなしで ちょうせん' if challenge else 'じぶんで えらぶ',exact=False).click();p.locator(f'[data-size="{n}"]').click();p.locator('[data-opponent="0"]').click();p.locator(f'[data-start-side="{side}"]').click();p.get_by_role('button',name='はじめる！').click();p.locator('[data-speed="instant"]').click()
    def ring(p):return [int(p.locator(f'.kid-pit[data-slot="{i}"] .count').text_content()) for i in range(14)]
    def pick(p,h):
        expect(p.locator(f'[data-slot="{h}"].playable')).to_be_enabled(timeout=15000);p.locator(f'[data-slot="{h}"]').tap()
    def ready(p):expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=15000)
    def shot(p,name,full=True):p.screenshot(path=str(ROOT/'evidence'/f'r7_{name}.png'),full_page=full,animations='disabled')
    def saved(p):return p.evaluate('JSON.parse(localStorage.getItem("mancala-kids-r3")||"{}")')
    def notebook(p):
        home(p);p.get_by_role('button',name='れんしゅう あそびかた・クイズ').click();p.get_by_role('button',name='みなおし ノート',exact=False).click()
    def no_advice(p):
        for name in ['ヒント','ひとつ もどす','はじめから','あててみる']:
            assert not p.get_by_role('button',name=name,exact=True).count(),name
        assert not p.locator('.kid-pit.marked').count();assert not p.locator('.chance-note').text_content();assert not p.locator('.praise-note').text_content();assert not p.locator('.hint-note').text_content()
        assert 'かてる ばん' not in p.locator('.opening-note').text_content()
    try:
      with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        p=b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce');boot(p)
        # An embedded opening excerpt still permits an ordinary review, but not the new notebook.
        start(p,2);expect(p.locator('.position-line')).to_have_attribute('data-outcome','win');expect(p.locator('.opening-note')).to_be_hidden();assert '。・' not in p.locator('.position-line').text_content();pick(p,0);ready(p);assert not saved(p)['notes'];print('PASS opening punctuation and no notebook entry from embedded opening excerpt')
        # R17: no interruptions in ordinary matches; counting is now explicitly selected.
        start(p);pick(p,0);ready(p);pick(p,1);ready(p);assert not p.locator('.count-prompt').count();assert not p.get_by_role('button',name='あててみる',exact=True).count()
        home(p);p.get_by_role('button',name='れんしゅう あそびかた・クイズ').click();p.get_by_role('button',name='さいごは どこ？',exact=False).click();p.locator('[data-count-question="0"]').click();expect(p.locator('.guess-target')).to_have_count(14);before=ring(p);source=int(p.locator('.kid-pit.source').get_attribute('data-slot'));target=(source+before[source])%14;shot(p,'counting_phone');p.locator(f'[data-slot="{target}"]').tap();expect(p.locator('.game-message')).to_contain_text('せいかい');assert ring(p)[target]==before[target]+1;assert p.locator('.kid-pit.last').get_attribute('data-slot')==str(target)
        p.get_by_role('button',name='つぎの もんだい').click();assert p.get_by_role('button',name='つぎの もんだい').count()==1;p.get_by_role('button',name='もんだいの いちらん',exact=True).click();p.locator('[data-count-question="2"]').click();expect(p.locator('.guess-target')).to_have_count(14);p.get_by_role('button',name='‹ もどる',exact=True).click();expect(p.locator('#kids')).to_have_attribute('data-screen','count-list');p.get_by_role('button',name='‹ もどる',exact=True).click();expect(p.locator('#kids')).to_have_attribute('data-screen','practice');print('PASS no counting interruptions; voluntary exact landing, all 14 targets, skip and return')
        # Same actual board, fixed left/right orientation. The physical left/right order must match rules.md.
        for w,h,label in [(1280,900,'desktop'),(844,390,'landscape'),(390,844,'narrow')]:
            q=b.new_page(viewport={'width':w,'height':h},has_touch=True,reduced_motion='reduce');boot(q);start(q);old=ring(q);assert q.locator('.board-wrap').get_attribute('data-layout')=='side';assert q.locator('[data-layout-choice]').count()==0;assert ring(q)==old
            def visual_read():
                def rect(s):return q.locator(f'[data-slot="{s}"]').bounding_box()
                left,right=rect(13),rect(6)
                assert left['x']<rect(0)['x']<rect(5)['x']<right['x'];assert left['x']<rect(12)['x']<rect(7)['x']<right['x'];assert rect(0)['y']>rect(12)['y'];assert right['y']==left['y'];assert all(rect(i)['width']>=44 for i in range(14))
            visual_check(q, visual_read)
            shot(q,'side_'+label,full=label!='landscape')
            visual_expect(q, lambda: q.evaluate('document.documentElement.scrollWidth<=innerWidth'));assert ring(q)==old;q.close()
        print('PASS real-board order and >=44px holes in desktop/landscape/portrait, fixed side preserves ring')
        # Challenge: no strategic UI on any turn, actual missed win from small complete table.
        start(p,1,True);no_advice(p);shot(p,'challenge_phone')
        for h in [0,1,3,2]:pick(p,h);ready(p);no_advice(p)
        pos=ring(p);board=pos[:6]+pos[7:13];assert board==[1,0,0,1,3,2,0,0,0,0,0,3];a=fixture.actions(tuple(board));wins=[x['hole']-1 for x in a if x['value']==1];assert wins==[4,5] and next(x for x in a if x['hole']==1)['value']==0
        pick(p,0);expect(p.locator(".kid-pit.playable, .end-actions button").first).to_be_visible(timeout=15000)
        for _ in range(150):
            if p.get_by_role('button',name='もういっかい！',exact=True).count():break
            ready(p);no_advice(p);p.locator('.kid-pit.playable').first.tap()
        else:raise AssertionError('challenge did not end')
        # 12/11：記録（notes）は裏の解析（勝敗表の読み）が終わってから残る。終局の直後に読むと、重い時だけ落ちた（試験の一式で1回）。
        # 第8回・第25回の試験と同じく、解析の待ちが0になってから読む。
        expect(p.locator('.active-game')).to_have_attribute('data-analysis-pending','0',timeout=90000);
        if 'きみの かち' in p.locator('.game-message').text_content():expect(p.locator('.round-tip')).to_be_hidden()
        else:expect(p.locator('.round-tip')).to_be_visible()
        state=saved(p);assert state['challengeGames']==[1,0];assert state['challengeWins']==[int('きみの かち' in p.locator('.game-message').text_content()),0];assert state['wins']==[0,0,0,0] and state['sideWins']==[0,0]
        assert any(n['board']==board and n['hole']==0 for n in state['notes']);visual_expect(p, lambda: p.locator('.end-actions button').evaluate_all('xs=>xs.every(x=>x.scrollWidth<=x.clientWidth)'));shot(p,'challenge_end');p.get_by_role('button',name='ふりかえり',exact=True).click();expect(p.locator('h1')).to_have_text('たいせんの ふりかえり');assert p.locator('.kid-pit.marked').count()>0;print('PASS complete challenge: no hint/undo/chance/praise during play, separate record, exact end review, unbroken end buttons')
        # Reopen the browser and preserve notebook. Force one real fetch failure, then retry successfully.
        if bridge:
            shared=p.evaluate('Object.fromEntries(window.__store)');q=b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce');boot(q,shared)
        else:p.reload();q=p
        notebook(q);notes=saved(q)['notes'];i=next(i for i,n in enumerate(notes) if n['board']==board);q.evaluate('()=>{window.__failFetch=true}');q.locator('.note-item').nth(i).click();expect(q.locator('.practice-panel')).to_contain_text('ノートに のこしておく');assert saved(q)['notes']==notes;q.evaluate('()=>{window.__failFetch=false}');q.get_by_role('button',name='もういっかい',exact=True).click();expect(q.locator('.kid-board')).to_be_visible();assert ring(q)[:6]+ring(q)[7:13]==board;assert q.locator('.kid-pit.marked').count()==0;assert q.locator('.kid-pit.last').get_attribute('data-slot')=='0';shot(q,'notebook_phone');q.locator('[data-slot="0"]').tap();expect(q.locator('.game-message')).to_contain_text('おしい');assert saved(q)['notes']==notes;q.get_by_role('button',name='ヒント',exact=True).click();assert sorted(map(int,q.locator('.kid-pit.marked').evaluate_all('xs=>xs.map(x=>x.dataset.slot)')))==wins;q.locator('[data-slot="4"]').tap();expect(q.locator('.game-message')).to_contain_text('できた もんだい');assert not any(n['board']==board for n in saved(q)['notes']);assert saved(q)['challengeGames']==[1,0];print('PASS actual missed win stored, readback, offline retry retains note, wrong choice retains, exact correct choice removes')
        assert not errors,errors;b.close()
    finally:server.shutdown();server.server_close()
if __name__=='__main__':run()
