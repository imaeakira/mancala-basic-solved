"""R19: real UI, collection, deterministic shop, feeding, earned growth, home layout. Native or --bridge."""
from kids_visual_support import eventually_visual, visual_check, visual_expect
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
    out = ROOT/'evidence/r19/screens'
    out.mkdir(parents=True, exist_ok=True)
    files = ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs')
    code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (ROOT/'site'/n).read_text(encoding='utf-8'), flags=re.M).replace('export ', '') for n in files)
    legacy = {'wins':[20,1,0,0],'bonusStars':779,'owned':['ribbon','apron'],'paid':{'ribbon':2,'apron':24},'foodSpent':36,'food':{'cakeFood':2},'avatar':'gem','growth':{'gem':8,'shell':3},'accessory':'ribbon','clothes':'apron','speedVersion':2,'speed':'instant','sound':False}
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
    sizes=[(1366,657),(1280,720),(1536,730),(1440,900),(1920,970),(390,844),(360,640),(320,568),(844,390),(768,1024),(1024,768)]
    replays=json.loads((ROOT/'tests/fixtures/r15/replays.json').read_text(encoding='utf-8'))
    tips=json.loads((ROOT/'site/content/kids-tips.json').read_text(encoding='utf-8'))['cards']
    records=[]
    def dress(p,field,value):
        p.locator(f'[data-{field}={value}].dress-choice').click()
        expect(p.locator(f'[data-{field}={value}].dress-choice')).to_have_attribute('aria-pressed','true')
    def tab(p,name):p.locator(f'[data-shop-kind={name}]').click()
    def buy(p,id):p.locator(f'[data-buy={id}]').click()
    def complete(p,replay):
        click(p,'すぐ あそぶ！')
        for step in replay['steps']:
            ready(p);assert [int(x) for x in p.locator('.kid-pit .count').all_text_contents()]==step['ring'];p.locator(f'.kid-pit[data-slot="{step["hole"]}"]').click()
        expect(p.locator('.game-message')).to_contain_text('きみの かち',timeout=20000)
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            # Wide and tablet: all four secondary entrances, narrow: all four main entrances; same saved avatar art.
            p=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce',device_scale_factor=1);boot(p,stored={**legacy,'owned':legacy['owned']+['lagoon','meadow'],'paid':{**legacy['paid'],'lagoon':45,'meadow':25},'avatar':'lagoon','growth':{'lagoon':50},'background':'meadow'})
            for w,h in sizes:
                p.set_viewport_size({'width':w,'height':h});home(p);header(p)
                def visual_read():
                    g=p.evaluate('''()=>{const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,w:r.width,h:r.height,hit:e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}};return {hero:rect(document.querySelector('.home-hero')),avatar:rect(document.querySelector('.home-self .hero-art')),copy:rect(document.querySelector('.hero-copy')),cards:[...document.querySelectorAll('.home-options .home-card')].map(rect),extras:[...document.querySelectorAll('.home-extras .home-card')].map(rect)}}''')
                    assert g['copy']['right']<=g['avatar']['x']+1 and g['avatar']['w']>=(50 if w>h and h<=520 else 120),(w,h,g)
                    assert len(g['cards'])==4 and len(g['extras'])==4
                    for x in g['cards']+(g['extras'] if w>=768 and h>=521 else []):assert x['right']<=w+.5 and x['bottom']<=h+.5 and x['hit'],(w,h,g)
                    return g
                g = visual_check(p, visual_read)
                expect(p.locator('.home-self svg')).to_have_attribute('data-growth','5');expect(p.locator('.home-self svg')).to_have_attribute('data-character','lagoon')
                records.append({'size':[w,h],'geometry':g});shot(p,f'home_{w}x{h}_lagoon');print('PASS home',w,h,'main/extras bottom',max(x['bottom'] for x in g['cards']),max(x['bottom'] for x in g['extras']),flush=True)
            p.close()
            for w,h,label in [(390,844,'phone390'),(1366,657,'pc1366')]:
                p=b.new_page(viewport={'width':w,'height':h},has_touch=w<500,reduced_motion='reduce',device_scale_factor=1);boot(p);balances(p,800,738);header(p)
                click(p,'なかま・ずかん');screen(p,'collection');balances(p,800,738);assert p.locator('.collection-item').count()==12 and p.locator('.collection-item.locked').count()==6;shot(p,label+'_collection',True)
                for id in ['acorn','dusk','cocoa']:expect(p.locator(f'[data-companion={id}]')).to_have_class('collection-item locked')
                p.locator('[data-companion=amber] button').click();screen(p,'friendship');button(p,'この すがたに する').click();assert saved(p)['avatar']=='amber';header(p);shot(p,label+'_friendship')
                home(p);shot(p,label+'_home_amber');click(p,'ショップ');screen(p,'shop');balances(p,800,738);assert p.locator('.shop-item').count()==43
                for category in ['set','accessory','clothes','food','companion','background']:
                    tab(p,category);header(p);p.evaluate('window.scrollTo(0,0)');shot(p,label+'_shop_'+category,True)
                tab(p,'companion');expect(p.locator('[data-buy=acorn]')).to_be_disabled();buy(p,'lagoon');balances(p,800,693);expect(p.locator('[data-buy=lagoon]')).to_be_disabled()
                tab(p,'clothes');expect(p.locator('[data-buy=galaxy]')).to_be_disabled();buy(p,'sailor');balances(p,800,661)
                tab(p,'accessory');buy(p,'bowBlue');balances(p,800,643)
                tab(p,'set');buy(p,'roseCandy');balances(p,800,578)
                tab(p,'background');expect(p.locator('[data-buy=cosmos]')).to_be_disabled();buy(p,'sunset');balances(p,800,498)
                tab(p,'food');expect(p.locator('[data-buy=crownFood]')).to_be_disabled();buy(p,'melonFood');balances(p,800,487)
                assert p.locator('[data-shop-filter=buyable]').count()==0;assert p.locator('[data-buy=crownFood]').is_disabled()
                # Atomic draft, confirm, purchased background and all wearables.
                button(p,'きせかえへ').click();screen(p,'dress');dress(p,'avatar','lagoon');dress(p,'accessory','bowBlue');dress(p,'clothes','sailor');dress(p,'board-theme','roseBoard');dress(p,'stone-theme','roseCandy');dress(p,'background','sunset');assert saved(p)['avatar']=='amber';p.locator('.dress-preview').scroll_into_view_if_needed();shot(p,label+'_dress');button(p,'けってい').click();screen(p,'home');assert saved(p)['avatar']=='lagoon';expect(p.locator('#kids')).to_have_attribute('data-home-background','sunset');shot(p,label+'_home_lagoon')
                click(p,'なかま・ずかん');button(p,'なかよし・そだてる').click();screen(p,'friendship');expect(p.locator('.friendship-panel')).to_contain_text('メロン');button(p,'たべさせる').click();screen(p,'feed');expect(p.locator('[data-feed=melonFood]')).to_contain_text('だいすき！ +1');shot(p,label+'_feed_favorite',True);p.locator('[data-feed=melonFood]').click();expect(p.locator('.feed-result')).to_contain_text('しんかしたよ');assert saved(p)['growth']['lagoon']==4;assert saved(p)['memories']['lagoon']['fed']==1;balances(p,800,487);shot(p,label+'_evolve');back(p,'friendship');assert saved(p)['growth']['lagoon']==4
                # Real game adds growth and stars, only to active avatar. New skins remain on board.
                home(p);complete(p,replays[0]);assert saved(p)['growth']['lagoon']==6 and saved(p)['growth']['gem']==8;assert saved(p)['memories']['lagoon']['games']==1 and saved(p)['memories']['lagoon']['wins']==1;balances(p,801,488);expect(p.locator('#kids')).to_have_attribute('data-board-theme','roseBoard');expect(p.locator('.player').last.locator('[data-clothes=sailor]')).to_be_visible();shot(p,label+'_win_growth')
                # Correct actual quiz answer: adds one new star and one growth point, not on retry.
                home(p);click(p,'れんしゅう');click(p,'かてる て クイズ');p.locator('[data-puzzle-index]').first.click();ready(p);button(p,'ヒント').click();p.locator('.kid-pit.marked').first.click();expect(p.locator('.game-message')).to_contain_text('せいかい');assert saved(p)['growth']['lagoon']==7 and saved(p)['memories']['lagoon']['practice']==1;balances(p,802,489);shot(p,label+'_quiz_growth')
                # New avatar and preferences survive a true reload or the same persisted storage in bridge mode.
                current=saved(p)
                if bridge:
                    p.close();p=b.new_page(viewport={'width':w,'height':h},reduced_motion='reduce',device_scale_factor=1);boot(p,stored=current)
                else:p.reload()
                expect(p.locator('.home-self svg')).to_have_attribute('data-character','lagoon');expect(p.locator('.home-self svg')).to_have_attribute('data-growth','1');balances(p,802,489);click(p,'なかま・ずかん');expect(p.locator('[data-companion=lagoon]')).to_contain_text('いまの じぶん');button(p,'なかよし・そだてる').click();expect(p.locator('.memory-grid')).to_contain_text('1かい');shot(p,label+'_memory');home(p);setup(p);choose(p,1,'first');expect(p.locator('.teacher-setup-note')).to_contain_text('まけそうな ときも、ねばるよ。');p.locator('.teacher-setup-note').scroll_into_view_if_needed();shot(p,label+'_teacher_setup');home(p)
                # Each new question gives one growth/star; the eighth question also unlocks its card without extra stars.
                click(p,'れんしゅう');click(p,'こつ カード');p.locator('[data-tip=trap]').click();ready(p)
                for i,q in enumerate(tips['trap']):
                    ready(p);p.locator(f'.kid-pit[data-slot="{q["wins"][0]}"]').click();expect(p.locator('.game-message')).to_contain_text('せいかい')
                    if i+1<len(tips['trap']):button(p,'つぎの もんだい').click()
                assert saved(p)['growth']['lagoon']==15 and saved(p)['memories']['lagoon']['practice']==9;balances(p,810,497);shot(p,label+'_tip_growth')
                p.close()
                # An existing 8-point companion keeps its stage and can now actually evolve through 3–5.
                p=b.new_page(viewport={'width':w,'height':h},reduced_motion='reduce',device_scale_factor=1);boot(p,stored={**legacy,'avatar':'indigo','growth':{'indigo':8},'food':{'starFood':5},'foodSpent':200})
                click(p,'なかま・ずかん');button(p,'なかよし・そだてる').click();button(p,'たべさせる').click();header(p)
                for points,stage in [(19,3),(30,4),(41,4),(50,5)]:
                    p.locator('[data-feed=starFood]').click();expect(p.locator('.feed-panel .hero-art svg')).to_have_attribute('data-growth',str(stage));assert saved(p)['growth']['indigo']==points
                    if points!=41:
                        expect(p.locator('.feed-result')).to_contain_text('しんかしたよ');shot(p,label+f'_evolution_stage{stage}')
                    visual_expect(p, lambda: p.locator('.feed-panel .hero-art').evaluate('e=>getComputedStyle(e).animationName')=='none')
                assert saved(p)['food']['starFood']==1;expect(p.locator('[data-feed=starFood]')).to_be_disabled();home(p);shot(p,label+'_home_indigo_final');expect(p.locator('.home-self svg')).to_have_attribute('data-growth','5')
                p.set_viewport_size({'width':320,'height':568});click(p,'なかま・ずかん');header(p);button(p,'なかよし・そだてる').click();header(p);button(p,'たべさせる').click();header(p);p.close()
                print('PASS',label,'migration, catalog/filter, ownership, draft, backgrounds, favorite food, all new evolutions, real win/quiz/tip, persistence',flush=True)
            assert not errors,errors;b.close()
        (out.parent/'geometry.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
        print('PASS R19 all scenarios',flush=True)
    finally:server.shutdown();server.server_close()

if __name__=='__main__':run()
