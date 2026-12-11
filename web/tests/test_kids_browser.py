"""Child UI browser scenarios; --bridge for restricted navigation (real local HTTP fetches).
Bridge injects the exact JS module bodies and an in-memory Storage adapter; on normal hosts
run without --bridge for actual module loading and browser localStorage/reload.
"""
from kids_visual_support import eventually_visual, visual_expect
import json,os,re,shutil,sys,threading,urllib.request,urllib.error,urllib.parse
from functools import partial
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
from model import sow,terminal
from webdata import Reader
class Quiet(Handler):
    def log_message(self,*args):pass

def run():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/';bridge='--bridge' in sys.argv
    errors=[];requests=[];store={};fixture=Reader(ROOT/'site/data')
    def boot(p,shared=None):
        p.on('pageerror',lambda e:errors.append(str(e)))
        if not bridge:p.goto(url);return
        shared={} if shared is None else shared
        def http(path,headers):
            target=urllib.parse.urljoin(url,path);assert target.startswith(url),target;requests.append(target)
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
            except urllib.error.HTTPError as e:r=e
            with r:return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
        p.expose_function('__http',http)
        html=(ROOT/'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">','<style>'+(ROOT/'site/kids.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="kids.mjs"></script>','')
        p.set_content(html);p.evaluate('''saved=>{const m=new Map(Object.entries(saved));Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.__store=m;window.fetch=async(path,opt={})=>{if(window.__offline&&path.includes('/v2/'))throw Error('offline');if(window.__hold&&path.includes('/v2/'))await new Promise(r=>window.__release=r);const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})}}''',shared)
        code='\n'.join(re.sub(r'^import .*?;\s*$', '',(ROOT/'site'/n).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs'));p.add_script_tag(content=code)
    def home(p):p.locator('#home-link').click()
    def start(p):home(p);p.get_by_role('button',name='じぶんで えらぶ ともだち・たまの かず・ばん').click();p.locator('[data-opponent="0"]').click();p.locator('[data-size="2"]').click();p.get_by_role('button',name='はじめる！').click();p.locator('[data-speed="instant"]').click();p.evaluate('Math.random=()=>0');expect(p.locator('.kid-pit.playable')).to_have_count(6)
    def ring(p):return [int(p.locator(f'.kid-pit[data-slot="{i}"] .count').text_content()) for i in range(14)]
    def mark(p):return sorted(int(x) for x in p.locator('.kid-pit.marked').evaluate_all('(xs)=>xs.map(x=>x.dataset.slot)'))
    def expected_marks(board):
        values=fixture.actions(board);wins=[x['hole']-1 for x in values if x['value']==1]
        if wins or any(x['value'] is None for x in values):return wins
        scores=[(x['hole']-1,sum(r['value']==1 for r in fixture.actions(tuple(x['board'])))) for x in values if not x['same'] and terminal(x['board']) is None]
        return [h for h,c in scores if c==min(z[1] for z in scores)] if scores else []
    def star(p):return int(p.locator('#stars').text_content().split()[-1])
    def shot(p,name):p.screenshot(path=str(ROOT/'evidence'/('r6_regression_r3_'+name)),full_page=True,animations='disabled')
    @eventually_visual
    def layout(p):assert p.evaluate('document.documentElement.scrollWidth <= innerWidth');assert p.locator('.kid-pit:not(.goal)').evaluate_all('xs=>xs.every(x=>x.getBoundingClientRect().width>=44 && x.getBoundingClientRect().height>=44)')
    try:
      with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1);boot(p,store);expect(p.locator('h1')).to_contain_text('ようこそ');expect(p.get_by_role('link',name='おとなの けんきゅうしつ')).to_have_attribute('href','adult.html');shot(p,'kids_phone_home.png');visual_expect(p, lambda: p.evaluate('document.documentElement.scrollWidth <= innerWidth'));print('PASS child home and adult link')
        p.get_by_role('button',name='れんしゅう あそびかた・クイズ').click();p.get_by_role('button',name='あそびかた 4つの ステップ').click();layout(p);p.locator('[data-slot="1"]').tap();expect(p.locator('.game-message')).to_contain_text('1つずつ');assert ring(p)==[0,0,1,1,1,0,0,1,0,0,0,0,0,0];p.get_by_role('button',name='つぎへ').click();p.locator('[data-slot="13"]').click();expect(p.locator('.game-message')).to_contain_text('おしい');p.locator('[data-slot="6"]').click();expect(p.locator('.game-message')).to_contain_text('もういっかい');p.get_by_role('button',name='つぎへ').click();p.locator('[data-speed="fast"]').click();p.locator('[data-slot="13"]').click();expect(p.locator('.game-message')).to_contain_text('もういっかい');assert ring(p)[13]==1;p.get_by_role('button',name='つぎへ').click();p.locator('[data-slot="5"]').tap();expect(p.locator('.game-message')).to_contain_text('かち');assert 'もういっかい' not in p.locator('.game-message').text_content();assert star(p)==4;shot(p,'kids_phone_lesson.png');print('PASS four lessons, animation, both goals, terminal, reward')
        p.get_by_role('button',name='クイズへ').click();p.locator('[data-puzzle-index="0"]').click();expect(p.locator('.game-message')).to_contain_text('かてるかな');q=json.loads((ROOT/'site/content/kids-puzzles.json').read_text(encoding='utf-8'))['puzzles'][0];a=fixture.actions(tuple(q['board']));good=[x['hole']-1 for x in a if x['value']==1];bad=next(x['hole']-1 for x in a if x['value']==0);p.locator(f'[data-slot="{bad}"]').tap();expect(p.locator('.game-message')).to_contain_text('おしい');assert star(p)==4;p.get_by_role('button',name='ヒント',exact=True).click();assert mark(p)==good;shot(p,'kids_phone_quiz.png');p.locator(f'[data-slot="{good[0]}"]').tap();expect(p.locator('.game-message')).to_contain_text('せいかい');assert star(p)==5;print('PASS exact puzzle hints, incorrect retry, correct reward')
        if bridge:
            shared=p.evaluate('Object.fromEntries(window.__store)');r=b.new_page(viewport={'width':390,'height':844});boot(r,shared)
        else:p.reload();r=p
        expect(r.locator('#stars')).to_have_text('★ 5');print('PASS progress readback ('+('storage adapter' if bridge else 'native storage and reload')+')');
        # Normal 24-stone game with exact independent physical state at each human turn.
        start(p);layout(p);shot(p,'kids_phone_game.png');p.get_by_role('button',name='ヒント',exact=True).click();expect(p.locator('.hint-note')).to_contain_text('かてる て');assert mark(p)==[5];p.locator('[data-slot="0"]').tap();expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=10000);p.get_by_role('button',name='ヒント',exact=True).click();expect(p.locator('.hint-note')).to_contain_text('わからない');assert p.locator('.board-wrap.rule-hint').count()==1 and not p.locator('.board-wrap.resist').count();print('PASS opening excerpt; unavailable other board is not a losing hint');start(p)
        # Undo even if the bot has moved.
        p.locator('.kid-pit.playable').first.tap();expect(p.locator('.game-message')).to_contain_text('きみの ばん',timeout=8000);p.get_by_role('button',name='ひとつ もどす').click();assert ring(p)==[2]*6+[0]+[2]*6+[0];print('PASS undo restores both sides and goals')
        def play_to_end(p,first):
            start(p);base=star(p);board=(2,)*12;turn=0;goals=[0,0];checked_hint=False
            for _ in range(80):
                if terminal(board) is not None:break
                expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=10000)
                display=list(board[:6])+[goals[0]]+list(board[6:])+[goals[1]];assert ring(p)==display,(ring(p),display)
                if sum(board)<=10 and not checked_hint:
                    values=fixture.actions(board);p.get_by_role('button',name='ヒント',exact=True).click();expect(p.get_by_role('button',name='ヒント',exact=True)).to_be_enabled(timeout=8000);assert mark(p)==expected_marks(board);checked_hint=True
                h=next(i for i in (range(6) if first else range(5,-1,-1)) if board[i]);p.locator(f'[data-slot="{h}"]').tap()
                while True:
                    board,same,_,g=sow(board,h);goals[turn]+=g[0];goals[1-turn]+=g[1];turn=turn if same else 1-turn
                    if terminal(board) is not None or turn==0:break
                    h=next(i for i in range(6) if board[i])
            else:raise AssertionError('game did not end')
            expect(p.get_by_role('button',name='もういっかい！')).to_be_visible(timeout=10000);winner=turn if terminal(board)==1 else 1-turn;assert winner==(0 if first else 1)
            text=p.locator('.game-message').text_content();assert ('きみの かち' in text)==first;assert star(p)==base+3*int(first);assert 'もういっかい できる' not in text
            final=board if turn==0 else board[6:]+board[:6];assert ring(p)==list(final[:6])+[goals[0]]+list(final[6:])+[goals[1]]
            return winner
        play_to_end(p,True);shot(p,'kids_phone_win.png');print('PASS real 24-stone win, board state, one star')
        play_to_end(p,False);print('PASS real 24-stone loss, no false reward, replay available')
        # Deterministic sequence that reaches the bundled exact table in normal play.
        start(p);board=(2,)*12;turn=0;goals=[0,0]
        for h in [3,4,0,1,0,2,1,5,3,2,5,4,0,3]:
            expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=10000);p.locator(f'[data-slot="{h}"]').tap()
            while True:
                board,same,_,g=sow(board,h);goals[turn]+=g[0];goals[1-turn]+=g[1];turn=turn if same else 1-turn
                if terminal(board) is not None or turn==0:break
                h=next(i for i in range(6) if board[i])
        expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=10000);assert sum(board)<=10 and turn==0;assert ring(p)==list(board[:6])+[goals[0]]+list(board[6:])+[goals[1]]
        p.get_by_role('button',name='ヒント',exact=True).click();expect(p.get_by_role('button',name='ヒント',exact=True)).to_be_enabled();values=fixture.actions(board);assert mark(p)==expected_marks(board);print('PASS game exact hint in bundled-table endgame')
        if bridge:
            x=b.new_page(viewport={'width':390,'height':844});boot(x);x.evaluate('window.__holdActions=true; const original=table.actions.bind(table);table.actions=async p=>{if(window.__holdActions)await new Promise(r=>window.__release=r);return original(p)}; void 0');start(x);x.get_by_role('button',name='ヒント',exact=True).click();x.wait_for_function('typeof window.__release==="function"');home(x);x.evaluate('window.__holdActions=false;window.__release()');x.wait_for_timeout(500);expect(x.locator('h1')).to_contain_text('ようこそ');assert not x.locator('.kid-board').count();x.close();print('PASS delayed hint cannot overwrite new screen')
        # Cancel mid-animation; stale tasks must not modify the new screen.
        start(p);p.locator('[data-speed="slow"]').click();p.locator('[data-slot="0"]').tap();home(p);expect(p.locator('h1')).to_contain_text('ようこそ');p.wait_for_timeout(900);expect(p.locator('h1')).to_contain_text('ようこそ');assert not p.locator('.kid-board').count();print('PASS navigation cancels pending animation')
        for width,height,name in [(320,640,'narrow'),(768,1024,'tablet'),(1280,900,'desktop')]:
            x=b.new_page(viewport={'width':width,'height':height},device_scale_factor=1);boot(x);visual_expect(x, lambda: x.evaluate('document.documentElement.scrollWidth <= innerWidth'))
            if name!='narrow':shot(x,f'kids_{name}_home.png')
            x.get_by_role('button',name='じぶんで えらぶ ともだち・たまの かず・ばん').click();visual_expect(x, lambda: x.evaluate('document.documentElement.scrollWidth <= innerWidth'))
            if name!='narrow':shot(x,f'kids_{name}_setup.png')
            x.get_by_role('button',name='はじめる！').click();expect(x.locator('.kid-board')).to_be_visible();layout(x)
            if name!='narrow':shot(x,f'kids_{name}_game.png')
            x.close()
        assert not errors,errors;print('PASS 320/390/768/1280 layout, touch targets, screenshot and no page errors');b.close()
    finally:server.shutdown();server.server_close()
if __name__=='__main__':run()
