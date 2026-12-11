"""R18: home geometry, shared balances, navigation and parent help."""
from kids_visual_support import eventually_visual, visual_check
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
from model import sow, terminal, moves
from webdata import Reader


class Quiet(Handler):
    def log_message(self, *args):
        pass


def run():
    bridge = '--bridge' in sys.argv
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT/'site')))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    key = 'mancala-kids-r3'
    out = ROOT/'evidence/r18/screens'
    out.mkdir(parents=True, exist_ok=True)
    files = ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs')
    code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (ROOT/'site'/n).read_text(encoding='utf-8'), flags=re.M).replace('export ', '') for n in files)
    legacy = {'wins':[20,1,0,0],'bonusStars':279,'owned':['ribbon','apron'],'paid':{'ribbon':2,'apron':24},'foodSpent':36,'food':{'cakeFood':2},'avatar':'gem','growth':{'gem':8,'shell':3},'accessory':'ribbon','clothes':'apron','speedVersion':2,'speed':'instant','sound':False}
    errors=[]
    def boot(p, offline=False, stored=legacy):
        p.on('pageerror', lambda e: errors.append(str(e)))
        if not bridge:
            p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) and not (offline and '/data/' in r.request.url) else r.abort())
            p.add_init_script(f'''(()=>{{Math.random=()=>0;if(!localStorage.getItem({json.dumps(key)}))localStorage.setItem({json.dumps(key)},{json.dumps(json.dumps(stored))})}})()''')
            p.goto(url)
        else:
            def http(path, headers):
                target=urllib.parse.urljoin(url,path)
                assert target.startswith(url),target
                if offline and '/data/' in target:
                    return dict(status=503,headers={},body=[])
                try:
                    r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
                except urllib.error.HTTPError as e:
                    r=e
                with r:
                    return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
            p.expose_function('__http',http)
            html=(ROOT/'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">','<style>'+(ROOT/'site/kids.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="kids.mjs"></script>','')
            p.set_content(html)
            p.evaluate('''([key,stored])=>{const m=new Map([[key,JSON.stringify(stored)]]);Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.fetch=async(path,opt={})=>{const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})};Math.random=()=>0}''',[key,stored])
            p.add_script_tag(content=code)
        expect(p.locator('#kids')).to_have_attribute('data-screen','home')

    def button(p,label): return p.get_by_role('button',name=label,exact=True)
    def home(p): p.locator('#home-link').click();expect(p.locator('#kids')).to_have_attribute('data-screen','home')
    def saved(p): return p.evaluate('(key)=>JSON.parse(localStorage.getItem(key))',key)
    def shot(p,label,full=False):
        p.screenshot(path=str(out/f'{label}.png'),full_page=full,animations='disabled')
    def ready(p): expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=15000)
    def setup(p,challenge=False):
        home(p);p.get_by_role('button',name='ヒントなしで ちょうせん' if challenge else 'じぶんで えらぶ',exact=False).click()
    def choose(p,n,side,level=3):
        p.locator(f'[data-opponent="{level}"]').click();p.locator(f'[data-size="{n}"]').click();p.locator(f'[data-start-side="{side}"]').click()
    def screen(p,name): expect(p.locator('#kids')).to_have_attribute('data-screen',name)
    def back(p,name): button(p,'‹ もどる').click();screen(p,name)
    def click(p,name): p.get_by_role('button',name=name,exact=False).click()
    def balances(p,total,available):
        expect(p.locator('#stars')).to_have_text(f'★ {total}')
        expect(p.locator('#spendable-stars')).to_have_text(f'★ {available}')
        expect(p.locator('#stars')).to_have_attribute('aria-label',f'あつめた ほし {total}こ')
        expect(p.locator('#spendable-stars')).to_have_attribute('aria-label',f'つかえる ほし {available}こ')
        expect(p.locator('.topbar .star-caption')).to_have_text(['あつめた','つかえる'])
    @eventually_visual
    def header(p):
        d=p.evaluate('''()=>{const els=[...document.querySelectorAll('#home-link,.top-balances .stars,#sound')],rs=els.map(e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,w:r.width,h:r.height,hit:e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}});return {rects:rs,w:innerWidth,h:innerHeight,scrollWidth:document.documentElement.scrollWidth,top:document.querySelector('.topbar').getBoundingClientRect().top}}''')
        assert len(d['rects'])==4 and d['scrollWidth']<=d['w']+1 and abs(d['top'])<=1,d
        for x in d['rects']: assert x['x']>=-.5 and x['y']>=-.5 and x['right']<=d['w']+.5 and x['bottom']<=d['h']+.5 and x['hit'],d
        for i,x in enumerate(d['rects'][:-1]): assert x['right']<=d['rects'][i+1]['x']+1,d
        return d
    def scroll_bottom(p):
        p.evaluate('''()=>{window.scrollTo(0,document.documentElement.scrollHeight);document.body.scrollTop=document.body.scrollHeight}''');header(p)
    records=[]
    replays=json.loads((ROOT/'tests/fixtures/r15/replays.json').read_text(encoding='utf-8'))
    sizes=[(1366,657),(1280,720),(1536,730),(1440,900),(1920,970),(390,844),(360,640),(320,568),(844,390),(768,1024),(1024,768)]
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            p=b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce',device_scale_factor=1);boot(p)
            for w,h in sizes:
                p.set_viewport_size({'width':w,'height':h});home(p);balances(p,300,238);d=header(p)
                def visual_read():
                    g=p.evaluate('''()=>{const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,w:r.width,h:r.height,hit:e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}};return {hero:rect(document.querySelector('.home-hero')),avatar:rect(document.querySelector('.home-self .hero-art')),copy:rect(document.querySelector('.hero-copy')),cards:[...document.querySelectorAll('.home-options .home-card')].map(rect),scroll:scrollY,bodyScroll:document.body.scrollTop}}''')
                    assert g['scroll']==0 and g['bodyScroll']==0 and len(g['cards'])==4,g
                    assert g['copy']['right']<=g['avatar']['x']+1 and g['avatar']['w']>=(50 if w>h and h<=520 else 120),g
                    assert g['hero']['bottom']<=h and g['avatar']['right']<=w and g['avatar']['bottom']<=h,g
                    for x in g['cards']: assert x['x']>=0 and x['right']<=w+.5 and x['y']>=0 and x['bottom']<=h+.5 and x['hit'],(w,h,g)
                    extra=p.locator('.home-extras .home-card').evaluate_all('xs=>xs.map(x=>{const r=x.getBoundingClientRect();return {right:r.right,bottom:r.bottom}})');assert extra[-1]['right']==max(x['right'] for x in extra) and extra[-1]['bottom']==max(x['bottom'] for x in extra);assert p.locator('#kids .sticker-strip').count()==0 and 'しずく' not in p.locator('.home-hero').inner_text()
                    return g
                g = visual_check(p, visual_read)
                expect(p.locator('.home-self svg')).to_have_attribute('data-character','gem');expect(p.locator('.home-self svg')).to_have_attribute('data-growth','2')
                assert p.locator('.home-self [data-clothes=apron]').count()==1 and p.locator('.home-self [data-accessory=ribbon]').count()==1
                records.append({'viewport':[w,h],'header':d,'home':g});shot(p,f'home_{w}x{h}');print(f'PASS home {w}x{h}: hero {g["hero"]["h"]:.1f}px, card bottoms {[round(x["bottom"],1) for x in g["cards"]]}',flush=True)
            p.close()
            for w,h,label in [(390,844,'phone390'),(1366,657,'pc1366')]:
                p=b.new_page(viewport={'width':w,'height':h},has_touch=w<500,reduced_motion='reduce',device_scale_factor=1);boot(p);balances(p,300,238);header(p)
                click(p,'ショップ');screen(p,'shop');balances(p,300,238);shot(p,label+'_shop');scroll_bottom(p)
                p.locator('[data-buy=berryFood]').click();balances(p,300,235);header(p)
                button(p,'たべさせる').first.click();screen(p,'feed');balances(p,300,235);shot(p,label+'_feed');back(p,'shop')
                click(p,'きせかえへ');screen(p,'dress');p.locator('[data-avatar=shell].dress-choice').click();back(p,'shop');assert saved(p)['avatar']=='gem'
                home(p);click(p,'きせかえ');p.locator('[data-avatar=shell].dress-choice').click();button(p,'けってい').click();screen(p,'home');expect(p.locator('.home-self svg')).to_have_attribute('data-character','shell');balances(p,300,235)
                click(p,'ショップ');button(p,'たべさせる').first.click();p.locator('[data-feed=berryFood]').click();balances(p,300,235);assert saved(p)['growth']['shell']==4 and saved(p)['food']['berryFood']==0
                home(p);click(p,'すぐ あそぶ！');screen(p,'game');balances(p,300,235);header(p);shot(p,label+'_game')
                for step in replays[0]['steps']:
                    ready(p);assert [int(x) for x in p.locator('.kid-pit .count').all_text_contents()]==step['ring'];p.locator(f'.kid-pit[data-slot="{step["hole"]}"]').click()
                expect(p.locator('.game-message')).to_contain_text('きみの かち',timeout=20000);balances(p,301,236);shot(p,label+'_win')
                setup(p);choose(p,1,'first');expect(p.locator('.teacher-setup-note')).to_contain_text('まけそうな ときも、ねばるよ。');p.locator('.teacher-setup-note').scroll_into_view_if_needed();header(p);shot(p,label+'_teacher_setup');button(p,'はじめる！').click();screen(p,'game');expect(p.locator('.teacher-note')).to_contain_text('まけそうな ときも、ねばるよ。');shot(p,label+'_teacher_game');back(p,'setup');back(p,'home')
                click(p,'れんしゅう');screen(p,'practice');click(p,'あそびかた');screen(p,'lesson');back(p,'practice');home(p)
                click(p,'シールちょう');p.locator('[data-sticker-id=friend2]').click();screen(p,'setup');back(p,'stickers');home(p)
                click(p,'なかま・ずかん');screen(p,'collection');balances(p,301,236);back(p,'home')
                click(p,'れんしゅう');click(p,'かてる て クイズ');screen(p,'quiz-list');p.locator('[data-puzzle-index]').first.click();expect(p.locator('.kid-board')).to_be_visible();before=saved(p);home(p);assert saved(p)==before
                click(p,'れんしゅう');click(p,'こつ カード');p.locator('[data-tip=trap]').click();expect(p.locator('.kid-board')).to_be_visible();home(p);assert saved(p)==before
                click(p,'すぐ あそぶ！');p.emulate_media(reduced_motion='no-preference');p.locator('[data-speed=slow]').click();before=saved(p);p.locator('[data-slot="0"]').click();home(p);p.wait_for_timeout(550);screen(p,'home');assert saved(p)==before;balances(p,301,236);p.emulate_media(reduced_motion='reduce')
                p.locator('#parent').click();screen(p,'parent');header(p);expect(p.locator('.parent-help h2')).to_have_count(9);assert p.locator('.parent-pairs').first.locator('dt').count()==8;assert max(map(len,p.locator('.parent-help p').all_inner_texts()))<=150;assert p.locator('.parent-hints .hint-key').all_text_contents()==['みどり','むらさき','あお'];expect(p.locator('.parent-research-link')).to_have_attribute('href','adult.html');assert 'Hugging Face' in p.locator('.parent-help').inner_text();shot(p,label+'_parent_top');shot(p,label+'_parent_full',True);scroll_bottom(p);shot(p,label+'_parent_bottom');home(p);balances(p,301,236)
                print(f'PASS {label}: balances, purchase, feed, actual win, back/home, abandoned game/quiz/tip, parent help',flush=True);p.close()
            p=b.new_page(viewport={'width':320,'height':568},reduced_motion='reduce');boot(p,stored={**legacy,'bonusStars':123456});header(p);p.locator('#parent').click();p.once('dialog',lambda d:d.dismiss());button(p,'ほしと れんしゅうの きろくを けす').click();screen(p,'parent');assert saved(p)['bonusStars']==123456
            p.once('dialog',lambda d:d.accept());button(p,'ほしと れんしゅうの きろくを けす').click();screen(p,'home');balances(p,0,0);st=saved(p);assert st['owned']==[] and st['growth']['gem']==0 and st['avatar']=='gem' and st['food']['cakeFood']==0 and not st['sound'];header(p);p.close();b.close()
        assert not errors,errors
        (out.parent/'geometry.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
        print('PASS R18 all scenarios',flush=True)
    finally:
        server.shutdown();server.server_close()

if __name__=='__main__':run()
