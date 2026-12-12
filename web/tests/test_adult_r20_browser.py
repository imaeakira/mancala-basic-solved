"""R20: real practice starts, matching board sizes, published labels and parent help.
Normal local navigation by default; --bridge for the restricted runner.
"""
import json
import re
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go
from test_adult_visual_browser import launch
from kids_r20_support import KidsBrowser
from model import INITIAL, sow, terminal
from webdata import Reader

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/adult_r20'
BRIDGE='--bridge' in sys.argv
LABELS=['対局','ルール確認','勝ち筋練習','最善手クイズ','自由研究','研究結果']
SOURCE=(ROOT/'site/app.mjs').read_text(encoding='utf-8')
POOL={tuple(r['board']):r for r in json.loads(re.search(r'ADULT_PRACTICE_POSITIONS=Object.freeze\((\[.*?\])\);',SOURCE).group(1))}
READER=Reader(ROOT/'site/data')
RING='b=>[...b.querySelectorAll("[data-number]")].sort((a,b)=>+a.dataset.number-+b.dataset.number).map(x=>+x.dataset.count)'


def shot(p,tag,target=None):
    if target is not None:
        target.evaluate('e=>e.scrollIntoView({block:"center"})')
    p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    p.screenshot(path=str(OUT/(tag+'.png')),animations='disabled')


def verify_board(board):
    row=POOL[tuple(board)]
    b=list(INITIAL)
    for h in row['path']:
        assert terminal(b) is None
        b=list(sow(b,int(h)-1)[0])
    assert b==board and terminal(b) is None and 12<=sum(b)<=20
    acts=READER.actions(b)
    assert all(a['value'] in (0,1) for a in acts),acts
    wins=[a['hole'] for a in acts if a['value']==1]
    assert 0<len(wins)<len(acts) and wins==row['wins'],(row,acts)
    return acts


def practice_clicks(p,tab,tag,count):
    go(p,tab)
    p.evaluate('seed=>{Math.random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32)}',12345 if tab=='practice' else 67890)
    selector='.game-stage .board' if tab=='practice' else '.research-free-board .board'
    loc=p.locator(selector);expect(loc).to_be_visible()
    previous=None;seen=set()
    for i in range(count):
        p.get_by_role('button',name='練習用の盤面',exact=True).click()
        p.wait_for_function('''({selector,previous})=>{const b=document.querySelector(selector);if(!b)return false;const ring=('''+RING+''')(b);return ring.length===14&&JSON.stringify([...ring.slice(0,6),...ring.slice(7,13)])!==JSON.stringify(previous)&&ring.reduce((a,b)=>a+b,0)<=20}''',arg={'selector':selector,'previous':previous})
        ring=loc.evaluate(RING);board=ring[:6]+ring[7:13];assert ring[6]==ring[13]==0
        acts=verify_board(board);assert board!=previous;previous=board;seen.add(tuple(board))
        if tab=='practice':
            expect(p.locator('.match-meta')).to_contain_text(f'盤上 {sum(board)}石')
            expect(p.locator('.history')).to_have_text('まだ手を選んでいません。')
            if i<2 or i==count-1:
                p.get_by_role('button',name='ヒントを表示',exact=True).click()
                expect(p.locator('.actions .tag')).to_have_text(['勝ち' if a['value']==1 else '負け' for a in acts])
        else:
            expect(p.locator('.research-position-value')).to_have_text('手番側：勝ち')
            expect(p.locator('.research-free-actions .actions .tag')).to_have_text(['勝ち' if a['value']==1 else '負け' for a in acts])
        if i<2 and (tab=='practice' or i==0):shot(p,f'{tag}_{tab}_{i+1}',loc)
    assert len(seen)>=min(count,10),(tab,len(seen))
    print('PASS',tag,tab,count,'clicks',len(seen),'distinct; all replayed and verified',flush=True)


def geometry(p,tag,capture=True):
    expect(p.locator('.game-stage .board')).to_be_visible()
    # Compare only once the reference board has held its geometry for three frames.
    sizes=p.locator('.game-stage .board').evaluate('''b=>new Promise(resolve=>{let last='',stable=0;const check=()=>{const r=b.getBoundingClientRect(),now=JSON.stringify([r.width,r.height]);stable=now===last?stable+1:0;last=now;if(stable>=3)resolve(JSON.parse(now));else requestAnimationFrame(check)};requestAnimationFrame(check)})''')
    # R27 removes the landscape side rail and shortens the match board only
    # at 380–500px high. The research boards keep the previous rail-sized
    # geometry. Compare with that exact expected difference, not a looser test.
    w,h=p.viewport_size['width'],p.viewport_size['height']
    if w>=600 and 380<=h<=500 and w>h:
        rail=min(190,max(132,w*.22))+8
        old_row=min(72,max(52,h*.25-38))
        sizes=[sizes[0]-rail,sizes[1]+2*(old_row-44)+7]
    go(p,'results')
    for name in ('opening','mistakes'):
        selector=f'#result-{name} .board';board=p.locator(selector);expect(board).to_be_visible()
        p.wait_for_function('''({selector,sizes})=>{const b=document.querySelector(selector);if(!b)return false;const r=b.getBoundingClientRect();return Math.abs(r.width-sizes[0])<.1&&Math.abs(r.height-sizes[1])<.1&&document.documentElement.scrollWidth<=innerWidth+1}''',arg={'selector':selector,'sizes':sizes})
        dims=board.evaluate('''b=>{const r=b.getBoundingClientRect(),rs=[...b.querySelectorAll('.pit')].map(x=>x.getBoundingClientRect());return [r.width,r.height,Math.min(...rs.map(x=>x.width)),Math.min(...rs.map(x=>x.height))]}''')
        assert min(dims[2:])>=44,(tag,name,dims)
        print('PASS',tag,name,'same board dimensions',dims,flush=True)
        if capture:shot(p,f'{tag}_result_{name}',board)


def check_text(p,tab):
    expect(p.locator('h1')).to_have_text(LABELS[['play','learn','practice','puzzles','research','results'].index(tab)])
    text=p.locator('#page').inner_text().replace('この盤面を調べる','').replace('自由盤面で調べる','')
    assert not re.search(r'勝ち手|分析|計算|調査|指す|指せ|指し|指さ|着手|調べ',text),re.findall(r'.{0,15}(?:勝ち手|分析|計算|調査|指す|指せ|指し|指さ|着手|調べ).{0,15}',text)


def run():
    OUT.mkdir(parents=True,exist_ok=True);h=AdultHarness(bridge=BRIDGE);k=KidsBrowser(BRIDGE)
    try:
        with sync_playwright() as pw:
            b=launch(pw);print('Browser',b.version,'bridge' if BRIDGE else 'direct',flush=True)
            for tag,w,ht in [('pc',1366,657),('se',320,568),('pixel',412,839)]:
                opts=dict(viewport={'width':w,'height':ht},is_mobile=w<900,has_touch=w<900,device_scale_factor=1,reduced_motion='reduce')
                p=b.new_page(**opts);h.boot(p);expect(p).to_have_title('マンカラ研究室');expect(p.locator('nav [data-tab]')).to_have_text(LABELS);expect(p.locator('#coverage')).to_be_hidden();check_text(p,'play');shot(p,tag+'_tabs');geometry(p,tag);check_text(p,'results')
                practice_clicks(p,'practice',tag,20 if tag=='pc' else 2);check_text(p,'practice')
                practice_clicks(p,'research',tag,20 if tag=='pc' else 2);check_text(p,'research')
                expect(p.locator('.research-modes,.tree-view')).to_have_count(0);check_text(p,'research')
                go(p,'puzzles');expect(p.locator('.puzzle-stage .board')).to_be_visible();check_text(p,'puzzles');shot(p,tag+'_quiz')
                go(p,'learn');expect(p.locator('.lesson-stage .board')).to_be_visible();check_text(p,'learn');p.close()
                q=b.new_page(**opts);k.boot(q);q.locator('#parent').click();expect(q.locator('#kids')).to_have_attribute('data-screen','parent');intro=q.locator('.parent-help').get_by_text('、'.join(LABELS)+'を利用できます。',exact=True);expect(intro).to_be_visible();shot(q,tag+'_parent',intro);q.close()
            for tag,w,ht in [('pc_tall',1366,900),('tablet',768,1024),('landscape',844,390),('small_landscape',568,320)]:
                p=b.new_page(viewport={'width':w,'height':ht},is_mobile=w<900,has_touch=w<900,device_scale_factor=1,reduced_motion='reduce');h.boot(p);geometry(p,tag,capture=False);p.close()
            b.close()
        h.assert_local();assert not k.errors,k.errors;print('R20 BROWSER PASS',flush=True)
    finally:h.close();k.close()


if __name__=='__main__':run()
