"""R14 real UI: paired cosmetics, legacy ownership, home art and contrast.
Native mode uses the browser's own storage and modules; --bridge is for restricted hosts.
"""
from kids_visual_support import visual_check
import json
import os
import re
import shutil
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from serve import Handler


class Quiet(Handler):
    def log_message(self, *args):
        pass


def run():
    bridge = '--bridge' in sys.argv
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT/'site')))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    key = 'mancala-kids-r3'
    out = ROOT/'evidence/r14/screens'
    out.mkdir(parents=True, exist_ok=True)
    errors, requests = [], []
    files = ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs')
    code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (ROOT/'site'/n).read_text(encoding='utf-8'), flags=re.M).replace('export ', '') for n in files)
    legacy = {'wins':[45,4,3,2],'sideWins':[6,8],'badges':['lesson','tip:count'],'challengeWins':[1,2],'challengeGames':[2,3],'avatar':'gem','boardTheme':'sky','stoneTheme':'mintCandy','accessory':'ribbon','sound':False,'speed':'instant','speedVersion':2,'owned':['ribbon','mintCandy']}

    def boot(p, stored):
        p.on('pageerror', lambda e: errors.append(str(e)))
        if not bridge:
            p.on('request', lambda r: requests.append(r.url))
            p.route('**/*', lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
            p.add_init_script(f'''(()=>{{Math.random=()=>0;if(!localStorage.getItem({json.dumps(key)}))localStorage.setItem({json.dumps(key)},{json.dumps(json.dumps(stored))})}})()''')
            p.goto(url)
            return
        def http(path, headers):
            target = urllib.parse.urljoin(url, path)
            assert target.startswith(url), target
            requests.append(target)
            try:
                r = urllib.request.urlopen(urllib.request.Request(target, headers=headers), timeout=5)
            except urllib.error.HTTPError as e:
                r = e
            with r:
                return dict(status=r.status, headers=dict(r.headers.items()), body=list(r.read()))
        p.expose_function('__http', http)
        html = (ROOT/'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">','<style>'+(ROOT/'site/kids.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="kids.mjs"></script>','')
        p.set_content(html)
        p.evaluate('''([key,stored])=>{const m=new Map([[key,JSON.stringify(stored)]]);Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.fetch=async(path,opt={})=>{const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})};Math.random=()=>0}''',[key,stored])
        p.add_script_tag(content=code)

    def saved(p):
        return p.evaluate('(key)=>JSON.parse(localStorage.getItem(key))',key)

    def home(p):
        p.locator('#home-link').click()
        expect(p.locator('#kids')).to_have_attribute('data-screen','home')

    sets=[('mintCandy','melonBoard',2),('berryCandy','berryBoard',3),('sunCandy','sunBoard',4)]
    stones=['candy','jewel','pearl']+[x[0] for x in sets]
    records=[]
    def shop(p):
        p.get_by_role('button',name='ショップ',exact=False).click()
        expect(p.locator('#kids')).to_have_attribute('data-screen','shop')
    def dress(p):
        p.get_by_role('button',name='きせかえ',exact=False).click()
        expect(p.locator('#kids')).to_have_attribute('data-screen','dress')
    def choose(p,field,value):
        b=p.locator(f'[data-{field}={value}].dress-choice');b.click();expect(b).to_have_attribute('aria-pressed','true')
        expect(p.locator('#kids')).to_have_attribute(f'data-{field}',value)
    def shot(p,name,full=False):
        p.screenshot(path=str(out/f'{name}.png'),full_page=full,animations='disabled')
    def check_board(p,board,stone):
        # Real preview geometry, contrast of labels and stone outlines, same palette as swatch.
        def visual_read():
            d=p.locator('.dress-preview .kid-board').evaluate('''b=>{const root=b.closest('.shell'),cs=e=>getComputedStyle(e),rgb=s=>s.match(/[\\d.]+/g).map(Number),L=c=>c.slice(0,3).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4}).reduce((a,x,i)=>a+x*[.2126,.7152,.0722][i],0),ratio=(a,b)=>{const x=L(rgb(a)),y=L(rgb(b));return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};const cells=[...b.querySelectorAll('.kid-pit')];const read=c=>{const r=c.getBoundingClientRect(),bg=cs(c).backgroundColor,labels=[...c.querySelectorAll('.count,.pit-number,.goal-label')],stones=[...c.querySelectorAll('.marble')];return {w:r.width,h:r.height,text:Math.min(...labels.map(e=>ratio(cs(e).color,bg))),edge:stones.length?Math.min(...stones.map(e=>ratio(cs(e).borderTopColor,bg))):99,visible:labels.every(e=>{const t=e.getBoundingClientRect();return t.width>0&&t.height>0&&t.left>=r.left-.6&&t.right<=r.right+.6&&t.top>=r.top-.6&&t.bottom<=r.bottom+.6})}};return {board:root.dataset.boardTheme,stone:root.dataset.stoneTheme,background:cs(b).backgroundImage,preview:cs(root.querySelector(`.board-swatch[data-preview-board="${root.dataset.boardTheme}"]`)).backgroundImage,cells:cells.map(read)}}''')
            assert d['board']==board and d['stone']==stone and d['background']==d['preview'],d
            assert len(d['cells'])==14
            assert all(c['w']>=43.5 and c['h']>=43.5 and c['visible'] for c in d['cells']),d
            assert min(c['text'] for c in d['cells'])>=4.5,d
            assert min(c['edge'] for c in d['cells'])>=3,d
            return d
        d = visual_check(p, visual_read)
        records.append({'board':board,'stone':stone,'viewport':p.viewport_size,'textContrast':round(min(c['text'] for c in d['cells']),2),'edgeContrast':round(min(c['edge'] for c in d['cells']),2)})
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,h,label in [(390,844,'phone390'),(1366,657,'pc1366')]:
                p=b.new_page(viewport={'width':w,'height':h},has_touch=w<500,reduced_motion='reduce',device_scale_factor=1)
                boot(p,legacy)
                expect(p.locator('#kids')).to_have_attribute('data-screen','home');expect(p.locator('#stars')).to_have_text('★ 56')
                def read_art():
                    art=p.locator('.home-options .home-card .mascot').evaluate_all('xs=>xs.map(x=>({kind:x.querySelector("svg").dataset.character,width:x.getBoundingClientRect().width,height:x.getBoundingClientRect().height}))')
                    assert [x['kind'] for x in art]==['sprout','star','drop','book'],art
                    assert max(x['width'] for x in art)-min(x['width'] for x in art)<1 and max(x['height'] for x in art)-min(x['height'] for x in art)<1,art
                    return art
                art = visual_check(p, read_art)
                assert p.locator('.home-extras .card-icon').count()==0
                assert p.locator('.home-extras .home-illustration').evaluate_all('xs=>xs.map(x=>x.dataset.homeArt)')==['book','shop']
                assert p.locator('.home-extras .home-illustration svg[data-sticker=daily]').count()==0
                assert p.locator('.home-extras .home-illustration svg[data-sticker=lesson]').count()==1
                assert p.locator('.home-extras .home-illustration .set-swatch').count()==1
                assert p.locator('.home-extras .home-card').last.inner_text().startswith('ショップ')
                shot(p,label+'_home',True);p.locator('.home-extras').scroll_into_view_if_needed();shot(p,label+'_home_cards');shop(p)
                expect(p.locator('[data-shop-kind=set]')).to_be_visible();assert 'ごいし' not in p.locator('#kids').inner_text()
                expect(p.locator('#spendable-stars')).to_have_text('★ 52');expect(p.locator('[data-buy=mintCandy]')).to_have_text('もっている')
                for stone,board,price in sets:
                    item=p.locator('.shop-item').filter(has=p.locator(f'[data-buy={stone}]'))
                    assert item.locator(f'.board-swatch[data-preview-board={board}]').count()==1 and item.locator(f'.stone-swatch[data-preview-stone={stone}]').count()==1
                shot(p,label+'_shop',True)
                p.get_by_role('button',name='きせかえへ').click();expect(p.locator('[data-board-theme=melonBoard].dress-choice')).to_have_count(1)
                assert p.locator('[data-board-theme=berryBoard].dress-choice').count()==0
                expect(p.locator('[data-stone-theme=mintCandy].dress-choice')).to_have_attribute('aria-pressed','true')
                choose(p,'board-theme','melonBoard');p.get_by_role('button',name='‹ もどる').click();expect(p.locator('#kids')).to_have_attribute('data-screen','shop');expect(p.locator('#spendable-stars')).to_have_text('★ 52')
                p.locator('[data-buy=berryCandy]').click();expect(p.locator('#spendable-stars')).to_have_text('★ 34');expect(p.locator('[data-buy=berryCandy]')).to_be_disabled()
                p.locator('[data-buy=sunCandy]').click();expect(p.locator('#spendable-stars')).to_have_text('★ 4');expect(p.locator('[data-buy=sunCandy]')).to_be_disabled()
                expect(p.locator('#stars')).to_have_text('★ 56');st=saved(p)
                assert st['owned']==['ribbon','mintCandy','berryCandy','sunCandy'];assert st['boardTheme']=='sky' and st['stoneTheme']=='mintCandy'
                for k in ('wins','sideWins','badges','challengeWins','challengeGames','avatar','accessory'):assert st[k]==legacy[k]
                p.get_by_role('button',name='きせかえへ').click();expect(p.locator('[data-board-theme].dress-choice')).to_have_count(6);expect(p.locator('[data-stone-theme].dress-choice')).to_have_count(6)
                for _,board,_ in sets:
                    choose(p,'board-theme',board)
                    for stone in stones:
                        choose(p,'stone-theme',stone);check_board(p,board,stone)
                choose(p,'board-theme','berryBoard');choose(p,'stone-theme','berryCandy');assert saved(p)['boardTheme']=='sky' and saved(p)['stoneTheme']=='mintCandy'
                shot(p,label+'_dress_choices');p.locator('.dress-preview').scroll_into_view_if_needed();shot(p,label+'_dress_preview')
                p.get_by_role('button',name='けってい',exact=True).click();expect(p.locator('#kids')).to_have_attribute('data-screen','home');st=saved(p);assert st['boardTheme']=='berryBoard' and st['stoneTheme']=='berryCandy'
                if bridge:
                    z=b.new_page(viewport={'width':w,'height':h},has_touch=w<500,reduced_motion='reduce');boot(z,st);p.close();p=z
                else:p.reload()
                expect(p.locator('#kids')).to_have_attribute('data-screen','home');expect(p.locator('#kids')).to_have_attribute('data-board-theme','berryBoard');expect(p.locator('#kids')).to_have_attribute('data-stone-theme','berryCandy')
                p.get_by_role('button',name='すぐ あそぶ！',exact=False).click();expect(p.locator('#kids')).to_have_attribute('data-screen','game');expect(p.locator('#kids')).to_have_attribute('data-board-theme','berryBoard');expect(p.locator('#kids')).to_have_attribute('data-stone-theme','berryCandy')
                assert p.locator('.kid-pit .count').evaluate_all('xs=>xs.map(x=>+x.textContent)')==[1]*6+[0]+[1]*6+[0]
                assert p.locator('.kid-pit.playable').count()==6
                p.locator('.kid-pit[data-slot="5"]').click()
                expect(p.locator('.kid-pit[data-slot="6"] .count')).to_have_text('1')
                assert p.locator('.kid-pit .count').evaluate_all('xs=>xs.map(x=>+x.textContent)')==[1]*5+[0,1]+[1]*6+[0]
                expect(p.locator('#kids')).to_have_attribute('data-board-theme','berryBoard');expect(p.locator('#kids')).to_have_attribute('data-stone-theme','berryCandy')
                shot(p,label+'_game')
                # Clear records via the existing explicit confirmation. Paid board and stones must both reset.
                p.locator('#parent').click();p.once('dialog',lambda d:d.accept());p.get_by_role('button',name='ほしと れんしゅうの きろくを けす').click()
                expect(p.locator('#kids')).to_have_attribute('data-screen','home');expect(p.locator('#stars')).to_have_text('★ 0');st=saved(p);assert st['owned']==[] and st['boardTheme']=='wood' and st['stoneTheme']=='candy'
                print('PASS',label,'home art, old ownership, new purchases, 18 design combinations, cancel/commit, reload, actual move, explicit reset',flush=True);p.close()
            assert not errors,errors;assert all(r.startswith(url) for r in requests),requests;b.close()
        (out.parent/'palette_checks.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
        print('PASS',len(records),'palette/geometry/contrast checks; no off-site requests or page errors; mode='+('bridge' if bridge else 'direct'))
    finally:server.shutdown();server.server_close()

if __name__=='__main__':run()
