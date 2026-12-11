"""R17: equipped home, warnings, local hints and practice navigation."""
from kids_visual_support import eventually_visual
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
    out = ROOT/'evidence/r17/screens'
    out.mkdir(parents=True, exist_ok=True)
    files = ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs')
    code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (ROOT/'site'/n).read_text(encoding='utf-8'), flags=re.M).replace('export ', '') for n in files)
    legacy = {'wins':[20,1,0,0],'bonusStars':279,'badges':['tip:0','tip:3'],'owned':['ribbon','apron','flower'],'paid':{'ribbon':2,'apron':24,'flower':3},'avatar':'gem','growth':{'gem':8,'shell':3},'accessory':'ribbon','clothes':'apron','speedVersion':2,'speed':'instant','sound':False}
    reader = Reader(ROOT/'site/data')
    errors=[]
    def boot(p, offline=False):
        p.on('pageerror', lambda e: errors.append(str(e)))
        if not bridge:
            p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) and not (offline and '/data/' in r.request.url) else r.abort())
            p.add_init_script(f'''(()=>{{Math.random=()=>0;if(!localStorage.getItem({json.dumps(key)}))localStorage.setItem({json.dumps(key)},{json.dumps(json.dumps(legacy))})}})()''')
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
            p.evaluate('''([key,stored])=>{const m=new Map([[key,JSON.stringify(stored)]]);Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.fetch=async(path,opt={})=>{const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})};Math.random=()=>0}''',[key,legacy])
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
    def visible_box(p,selector):
        return p.locator(selector).evaluate("""x=>{const r=x.getBoundingClientRect();return {top:r.top,left:r.left,right:r.right,bottom:r.bottom,width:r.width,height:r.height,visible:!x.hidden}}""")
    def inside(p,selector):
        b=visible_box(p,selector);v=p.viewport_size;assert b['visible'] and b['left']>=-1 and b['right']<=v['width']+1 and b['top']>=-1 and b['bottom']<=v['height']+1,(selector,b,v);return b
    def hero(p,avatar,stage,accessory,clothes):
        svg=p.locator('.home-self .hero-art svg');expect(svg).to_have_attribute('data-character',avatar);expect(svg).to_have_attribute('data-growth',str(stage))
        if accessory!='none':assert svg.locator(f'[data-accessory={accessory}]').count()==1
        if clothes!='none':assert svg.locator(f'[data-clothes={clothes}]').count()==1
        # 12/11：画面の大きさを変えた直後は、絵が前の大きさのまま少しの間残る（第26回の前の版も同じ・画面の崩れではない）。
        # その場の1回で読むと、変わりきる前を読んで落ちる → 決まった形になるまで最大5秒待って比べる。
        for k in range(50):
            try:
                a=inside(p,'.home-self .hero-art');b=visible_box(p,'.hero-copy');assert b['right']<=a['left']+1,(a,b);assert a['width']>=(50 if p.viewport_size['width']>p.viewport_size['height'] and p.viewport_size['height']<=520 else 120),a
                break
            except AssertionError:
                if k==49:raise
                p.wait_for_timeout(100)
    @eventually_visual
    def warning(p,word):
        x=p.locator('.setup-decision .teacher-warning');expect(x).to_be_visible();expect(x).to_contain_text(word);expect(x).to_contain_text('まけない');inside(p,'.setup-decision .teacher-warning');inside(p,'.setup-decision .start');assert p.locator('[data-opponent="3"] .choice-reward').inner_text()==''
        assert p.locator('.setup-decision .start').evaluate('x=>{const r=x.getBoundingClientRect();return x.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}')
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,h,label in [(390,844,'phone390'),(1366,657,'pc1366')]:
                p=b.new_page(viewport={'width':w,'height':h},has_touch=w<500,reduced_motion='reduce',device_scale_factor=1);boot(p);initial=p.viewport_size
                hero(p,'gem',2,'ribbon','apron');shot(p,label+'_home_gem')
                for x,y in [(320,700),(349,780),(390,844),(844,390),(1366,657)]:
                    p.set_viewport_size({'width':x,'height':y});hero(p,'gem',2,'ribbon','apron')
                p.set_viewport_size(initial);p.get_by_role('button',name='きせかえ',exact=False).click();p.locator('[data-avatar=shell]').click();p.locator('[data-accessory=flower].dress-choice').click();button(p,'けってい').click();hero(p,'shell',1,'flower','apron');shot(p,label+'_home_shell')
                p.get_by_role('button',name='きせかえ',exact=False).click();p.locator('[data-avatar=berry]').click();p.locator('[data-clothes=none].dress-choice').click();button(p,'けってい').click();hero(p,'berry',0,'flower','none');shot(p,label+'_home_berry')
                for challenge in [False,True]:
                    setup(p,challenge);choose(p,4,'second');warning(p,'じぶんからなら');shot(p,label+('_challenge' if challenge else '')+'_warn4second');choose(p,3,'first');warning(p,'あいてからなら');shot(p,label+('_challenge' if challenge else '')+'_warn3first');choose(p,4,'random');warning(p,'あいてから');shot(p,label+('_challenge' if challenge else '')+'_warn_random');choose(p,4,'first');expect(p.locator('.setup-decision .teacher-warning')).to_be_hidden();choose(p,3,'random');warning(p,'じぶんから');p.evaluate('Math.random=()=>0');button(p,'はじめる！').click()
                    if challenge:expect(p.locator('.opening-note.teacher-warning')).to_contain_text('まけない');expect(p.locator('.opening-note')).to_contain_text('じゃんけん')
                    else:expect(p.locator('.opening-note')).to_be_hidden();expect(p.locator('.position-line')).to_have_attribute('data-outcome','teacher-loss');expect(p.locator('.teacher-note')).to_contain_text('こたえを よめない')
                    shot(p,label+('_challenge' if challenge else '')+'_game_warning')
                # Actual 4/second, including the handover from the teacher.
                setup(p);choose(p,4,'second');button(p,'はじめる！').click();ready(p);expect(p.locator('.position-line')).to_have_attribute('data-outcome','unknown');expect(p.locator('.teacher-note')).to_contain_text('こたえを よめない');shot(p,label+'_game_warn4second')
                # Ordinary matches do not show count prompts, even after several child moves.
                setup(p);choose(p,4,'first',0);button(p,'はじめる！').click();ready(p);button(p,'ヒント').click();expect(p.locator('.board-wrap')).to_have_class(re.compile('rule-hint'));expect(p.locator('.hint-note').filter(has_text='かてる ては まだ')).to_contain_text('ゴールまで いくつ？');assert p.locator('.kid-pit.marked').count()==0;shot(p,label+'_rule_hint')
                for i in range(4):
                    ready(p);p.locator('.kid-pit.playable').first.click()
                ready(p);assert p.locator('.count-prompt').count()==0;assert 'さいごは どこ？' not in p.locator('#kids').inner_text();shot(p,label+'_normal_game')
                # Exact 12-stone hint from bundled table.
                setup(p);choose(p,1,'first',0);button(p,'はじめる！').click();ready(p);button(p,'ヒント').click();expect(p.locator('.hint-note').filter(has_text='みどりに')).to_be_visible();assert set(p.locator('.kid-pit.marked').evaluate_all('xs=>xs.map(x=>+x.dataset.slot)'))=={0,4};shot(p,label+'_local_hint')
                home(p);p.get_by_role('button',name='シールちょう',exact=False).first.click();assert 'まえに あつめた シール' not in p.locator('#kids').inner_text();assert 'tip:0' in saved(p)['badges'];shot(p,label+'_book',True)
                home(p);p.get_by_role('button',name='れんしゅう',exact=False).first.click();p.get_by_role('button',name='こつ カード',exact=False).click();p.locator('[data-tip=trap]').click();ready(p);expect(p.locator('.review-info .lesson-copy').first).to_contain_text('8もんの うち 1もんめ');shot(p,label+'_tip')
                home(p);p.get_by_role('button',name='れんしゅう',exact=False).first.click();p.get_by_role('button',name='かてる て クイズ',exact=False).click();expect(p.locator('[data-puzzle-index]')).to_have_count(40)
                for level in range(1,4):
                    p.locator(f'[data-quiz-level="{level}"]').click();expect(p.locator(f'[data-quiz-level="{level}"]')).to_have_attribute('aria-pressed','true');p.locator('[data-puzzle-index]').first.click();ready(p);ring=p.locator('.kid-pit .count').evaluate_all('xs=>xs.map(x=>+x.textContent)');board=tuple(ring[:6]+ring[7:13]);n=sum(board);assert (n<=6 if level==1 else 7<=n<=12 if level==2 else 13<=n<=20);button(p,'ヒント').click();wins={a['hole']-1 for a in reader.actions(board) if a['value']==1};assert set(p.locator('.kid-pit.marked').evaluate_all('xs=>xs.map(x=>+x.dataset.slot)'))==wins;shot(p,label+f'_quiz_level{level}');button(p,'もんだいの いちらん').click()
                home(p);p.get_by_role('button',name='れんしゅう',exact=False).first.click();p.get_by_role('button',name='さいごは どこ？',exact=False).click();expect(p.locator('[data-count-question]')).to_have_count(24);p.locator('[data-count-question="0"]').click();expect(p.locator('.guess-target')).to_have_count(14);shot(p,label+'_count_practice')
                print('PASS',label,'three outfits, five viewports, both modes warnings, random start, local exact and rule hints, uninterrupted game, legacy badges, 3 quiz levels, 8-question tip, voluntary counting',flush=True);p.close()
            assert not errors,errors;b.close()
        print('PASS R17 browser; mode='+('bridge' if bridge else 'direct'),flush=True)
    finally:server.shutdown();server.server_close()

if __name__=='__main__':run()
