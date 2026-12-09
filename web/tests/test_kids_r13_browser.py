"""R13 real UI: stickers, routes, spending, equipment, board lessons and 48-stone tips.
Native mode uses the browser's own storage and modules; --bridge is for restricted hosts.
"""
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
    out = ROOT/'evidence/r13/screens'
    out.mkdir(parents=True, exist_ok=True)
    errors, requests = [], []
    files = ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs')
    code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (ROOT/'site'/n).read_text(encoding='utf-8'), flags=re.M).replace('export ', '') for n in files)
    content = json.loads((ROOT/'site/content/kids-tips.json').read_text(encoding='utf-8'))
    legacy = {'wins':[20,1,0,0],'sideWins':[2,1],'badges':['tip:count','tip:two','tip:guard','opening4:1'],'challengeWins':[0,1],'challengeGames':[1,2],'layout':'stacked','avatar':'mint','sound':False,'speed':'instant'}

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

    def book(p):
        home(p)
        p.get_by_role('button',name='シールちょう',exact=False).first.click()
        expect(p.locator('#kids')).to_have_attribute('data-screen','stickers')

    def shot(p, name, full=True):
        p.screenshot(path=str(out/f'{name}.png'), full_page=full, animations='disabled')

    def choose(p, h):
        p.locator(f'.kid-pit[data-slot="{h}"]').click()

    def ring(p):
        return p.locator('.kid-pit .count').evaluate_all('xs=>xs.map(x=>Number(x.textContent))')

    def mark(p):
        return sorted(p.locator('.kid-pit.marked').evaluate_all('xs=>xs.map(x=>Number(x.dataset.slot))'))

    def finish_tip(p, tip, label, repeat=False):
        home(p)
        p.get_by_role('button',name='れんしゅう あそびかた・クイズ').click()
        p.get_by_role('button',name='こつ カード',exact=False).click()
        start = saved(p)
        p.locator(f'[data-tip="{tip}"]').click()
        before = len(requests)
        for i, q in enumerate(content['cards'][tip]):
            expect(p.locator('.kid-board')).to_be_visible()
            expected = q['board'][:6]+[q['goals'][0]]+q['board'][6:]+[q['goals'][1]]
            assert ring(p)==expected
            p.get_by_role('button', name='ヒント', exact=True).click()
            assert mark(p)==q['wins']
            bad=next(h for h in range(6) if q['board'][h] and h not in q['wins'])
            choose(p,bad);expect(p.locator('.game-message')).to_contain_text('おしい')
            p.get_by_role('button',name='やりなおす',exact=True).click()
            expect(p.locator(f'[data-slot="{q["wins"][0]}"]')).to_be_enabled()
            assert ring(p)==expected
            if i==0 and tip=='trap' and not repeat:shot(p,label+'_tip')
            choose(p,q['wins'][0]);expect(p.locator('.game-message')).to_contain_text('せいかい')
            if i+1<len(content['cards'][tip]):
                p.get_by_role('button',name='つぎの もんだい').click()
            elif not repeat:
                expect(p.locator('.sticker-reward')).to_contain_text('シールを もらった！')
                assert p.locator(f'.sticker-reward svg[data-sticker="{tip}"]').count()==1
                if tip=='trap':shot(p,label+'_reward')
        end=saved(p)
        assert end['badges'].count(f'tip48:{tip}')==1
        assert len(end['badges'])==len(start['badges'])+int(not repeat)
        assert not any('/data/' in r for r in requests[before:]), requests[before:]
        p.get_by_role('button',name='シールちょうへ').click()
        expect(p.locator(f'[data-tip="{tip}"]')).to_have_class(re.compile(r'\bearned\b'))

    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,h,label in [(390,844,'phone'),(1366,657,'pc')]:
                p=b.new_page(viewport={'width':w,'height':h},has_touch=w<500,reduced_motion='reduce',device_scale_factor=1)
                boot(p,legacy)
                expect(p.locator('#stars')).to_have_text('★ 25')
                book(p)
                assert p.locator('.sticker-art.unearned').count()>0 and p.locator('.badge-tile.earned svg').count()>0
                assert p.locator('[data-sticker-id^=legacy]').count()==0;assert all(x in saved(p)['badges'] for x in legacy['badges'])
                assert p.locator('.tip-card.earned').count()==0
                assert p.locator('[data-sticker-id=friend0]').evaluate('e=>e.tagName')=='BUTTON'
                shot(p,label+'_book')
                # Both locked and earned stickers are links into the correct game.
                for i in range(4):
                    book(p);p.locator(f'[data-sticker-id=friend{i}]').click()
                    expect(p.locator(f'[data-opponent="{i}"]')).to_have_attribute('aria-pressed','true')
                    expect(p.locator('[data-size="4"]')).to_have_attribute('aria-pressed','true')
                for ident, side in [('first','first'),('second','second'),('challenge0','first'),('challenge1','second')]:
                    book(p);p.locator(f'[data-sticker-id={ident}]').click()
                    expect(p.locator(f'[data-start-side={side}]')).to_have_attribute('aria-pressed','true')
                    assert ('ちょうせん' in p.locator('h1').text_content())==ident.startswith('challenge')
                # Use actual generated examples, exercise one full card per viewport;
                # PC also verifies all remaining cards and one repeat.
                for tip in (['trap'] if label=='phone' else ['trap','start4','reply4','guard','goals']):
                    finish_tip(p,tip,label)
                    if tip=='trap':shot(p,label+'_book_mixed')
                if label=='pc':finish_tip(p,'trap',label,True)
                book(p);shot(p,label+'_book_after')
                total=int(p.locator('#stars').text_content().split()[-1]);home(p)
                shop_button=p.get_by_role('button',name='ショップ',exact=False)
                assert shop_button.evaluate('e=>e.parentElement.lastElementChild===e')
                shop_button.click();expect(p.locator('#spendable-stars')).to_have_text(f'★ {total}');shot(p,label+'_shop')
                p.locator('[data-buy=ribbon]').click();expect(p.locator('.shop-notice')).to_contain_text('かったよ')
                p.locator('[data-buy=mintCandy]').click();expect(p.locator('#spendable-stars')).to_have_text(f'★ {total-15}')
                assert p.locator('[data-buy=ribbon]').is_disabled()
                assert int(p.locator('#stars').text_content().split()[-1])==total
                st=saved(p);assert st['owned']==['ribbon','mintCandy'] and st['accessory']=='none'
                assert st['wins']==legacy['wins'] and st['sideWins']==legacy['sideWins'] and all(x in st['badges'] for x in legacy['badges'])
                p.get_by_role('button',name='きせかえへ').click()
                expect(p.locator('[data-stone-theme].dress-choice')).to_have_count(4)
                expect(p.locator('[data-board-theme].dress-choice')).to_have_count(4) # R14: the same purchase also unlocks its board
                expect(p.locator('[data-accessory].dress-choice')).to_have_count(2)
                p.locator('[data-accessory=ribbon].dress-choice').click();p.locator('[data-stone-theme=mintCandy].dress-choice').click();p.locator('[data-board-theme=melonBoard].dress-choice').click();expect(p.locator('.dress-me [data-accessory=ribbon]')).to_be_visible()
                assert saved(p)['accessory']=='none' # draft only
                shot(p,label+'_dress',False)
                # The dedicated character preview and accessory choice can both be seen.
                p.locator('.dress-preview').scroll_into_view_if_needed();shot(p,label+'_dress_preview',False)
                p.get_by_role('button',name='けってい',exact=True).click();expect(p.locator('#kids')).to_have_attribute('data-screen','home')
                expect(p.get_by_role('button',name='きせかえ',exact=False).locator('[data-accessory=ribbon]')).to_be_visible();shot(p,label+'_home_accessory')
                st=saved(p);assert st['accessory']=='ribbon' and st['stoneTheme']=='mintCandy' and st['boardTheme']=='melonBoard' and st['layout']=='side'
                p.get_by_role('button',name='すぐ あそぶ！',exact=False).click();expect(p.locator('.player').last.locator('[data-accessory=ribbon]')).to_be_visible()
                assert p.locator('.player').first.locator('[data-accessory]').count()==0
                expect(p.locator('#kids')).to_have_attribute('data-stone-theme','mintCandy');expect(p.locator('#kids')).to_have_attribute('data-board-theme','melonBoard');assert p.locator('.board-wrap').get_attribute('data-layout')=='side';assert p.locator('[data-layout-choice]').count()==0;shot(p,label+'_game_accessory',False)
                # Cancel a change, then verify saved state on a newly loaded page.
                home(p);p.get_by_role('button',name='きせかえ',exact=False).click();p.locator('[data-accessory=none].dress-choice').click();p.get_by_role('button',name='‹ もどる').click();assert saved(p)['accessory']=='ribbon'
                if bridge:
                    z=b.new_page(viewport={'width':w,'height':h},reduced_motion='reduce');boot(z,saved(p));p.close();p=z
                else:
                    p.reload()
                expect(p.get_by_role('button',name='きせかえ',exact=False).locator('[data-accessory=ribbon]')).to_be_visible()
                assert int(p.locator('#stars').text_content().split()[-1])==total
                # All four tutorial boards respond to a wrong hole; 2/3 answer by goal.
                p.get_by_role('button',name='れんしゅう あそびかた・クイズ').click();p.get_by_role('button',name='あそびかた 4つの ステップ').click()
                choose(p,0);expect(p.locator('.game-message')).to_contain_text('ひかっている');choose(p,1);p.get_by_role('button',name='つぎへ').click()
                for i,target in [(2,6),(3,13)]:
                    expect(p.locator('.guess-target')).to_have_count(14);assert p.locator('.actions-row button').count()==0
                    before=ring(p);choose(p,2);expect(p.locator('.game-message')).to_contain_text('ゴールを おしてね');assert ring(p)==before
                    choose(p,13 if target==6 else 6);expect(p.locator('.game-message')).to_contain_text('おしい');assert ring(p)==before
                    shot(p,label+f'_lesson{i}',False);choose(p,target);expect(p.locator('.game-message')).to_contain_text('もういっかい');assert ring(p)[target]==1
                    p.get_by_role('button',name='つぎへ').click()
                choose(p,13);expect(p.locator('.game-message')).to_contain_text('ひかっている');choose(p,5);expect(p.locator('.game-message')).to_contain_text('かち');expect(p.locator('.sticker-reward svg[data-sticker=lesson]')).to_be_visible()
                print(f'PASS {label}: mixed book, all route presets, tips/reward, purchases, committed appearance/readback, 4 board lessons, fixed side')
                p.close()
            # Use production SVGs and exact geometry: every wearable piece must be
            # on the body, with its actual fill/stroke, not merely its bounding box.
            art=subprocess_art()
            p=b.new_page(viewport={'width':1366,'height':900});p.set_content('<meta charset=utf-8><main id="g"></main>')
            geom=p.evaluate('''items=>{let cases=0,min=1;const host=document.querySelector('#g');for(const m of items){host.innerHTML=m;const svg=host.firstElementChild,body=svg.querySelector('[data-character-body]');const parts=[...svg.querySelector('[data-accessory]').children];for(const piece of parts){let n=0,inside=0;const r=piece.getBBox();for(let x=Math.floor(r.x)-2;x<=r.x+r.width+2;x++)for(let y=Math.floor(r.y)-2;y<=r.y+r.height+2;y++){const pt=new DOMPoint(x+.5,y+.5);if(!(getComputedStyle(piece).fill!=='none'&&piece.isPointInFill(pt))&&!piece.isPointInStroke(pt))continue;n++;if(body.isPointInFill(pt))inside++}if(!n||inside/n<.70)throw Error(svg.dataset.character+' '+piece.outerHTML+' '+inside+'/'+n);min=Math.min(min,inside/n)}for(const size of [24,48,96,220]){svg.style.width=size+'px';svg.style.height=size+'px';const r=svg.getBoundingClientRect();if(Math.abs(r.width-size)>1||Math.abs(r.height-size)>1)throw Error('size');cases++}}return {cases,min}}''',art)
            assert geom['cases']==12*3*5*4,geom
            print('PASS 12 avatars x 3 accessories x 5 moods x 4 scales:',geom)
            assert not errors,errors
            b.close()
    finally:
        server.shutdown();server.server_close()


def subprocess_art():
    import subprocess
    code="""import {seedSVG,KID_AVATARS} from './site/kids-art.mjs';console.log(JSON.stringify(Object.values(KID_AVATARS).flatMap(c=>['ribbon','glasses','flower'].flatMap(accessory=>['happy','think','joy','oops','cheer'].map(m=>seedSVG({...c,accessory},m))))))"""
    return json.loads(subprocess.check_output(['node','--input-type=module','-e',code],cwd=ROOT).decode('utf-8'))


if __name__=='__main__':
    run()
