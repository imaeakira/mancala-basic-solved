"""R11 regression: native navigation by default, explicit --bridge in restricted sandboxes.
Frame clock and table request gate are test-only. Bridge has no origin storage;
its storage double is carried to a fresh document to exercise the same read/write path.
"""
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go, entry_geometry, rect_in_view
from test_adult_visual_browser import launch, freeze, advance, pending, thaw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/adult_r11'
BRIDGE = '--bridge' in sys.argv
KEY = 'mancala-adult-solved-v1'
DATA = json.loads((ROOT / 'site/content/puzzles.json').read_text(encoding='utf-8'))['puzzles']


def shot(page, name, target=None):
    if target is not None:
        target.evaluate('e=>e.scrollIntoView({block:"start"})')
    page.screenshot(path=str(OUT / (name + '.png')), animations='disabled')


def ring(board):
    return board.locator('[data-slot]').evaluate_all(
        'xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)')


def boot(harness, page, tab, saved=None):
    if BRIDGE:
        page.evaluate('''([key,saved])=>{
            const store=new Map(saved===null?[]:[[key,saved]]);
            Object.defineProperty(window,'localStorage',{configurable:true,value:{
                getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,String(v)),
                removeItem:k=>store.delete(k)
            }});
        }''', [KEY, saved])
    harness.boot(page, tab)


def stage_id(page, problem):
    expect(page.locator('.puzzle-stage')).to_have_attribute('data-problem-id', problem['id'])
    assert ring(page.locator('.puzzle-stage .board')) == problem['board'][:6] + [0] + problem['board'][6:] + [0]


def puzzle_list(harness, browser, width, height, tag):
    context = browser.new_context(viewport={'width':width,'height':height}, reduced_motion='reduce', has_touch=width<500, is_mobile=width<500)
    p=context.new_page();boot(harness,p,'puzzles')
    groups={level:[q for q in DATA if q['level']==level] for level in (1,2,3)}
    first,last=groups[1][0],groups[1][-1]
    stage_id(p,first)
    for label in ('前の問題','次の問題','問題一覧'):
        assert rect_in_view(p.get_by_role('button',name=label,exact=True)),(tag,label)
    entry_geometry(p,'puzzles')
    shot(p,tag+'_puzzle_navigation')
    p.get_by_role('button',name='前の問題',exact=True).click();stage_id(p,last)
    p.get_by_role('button',name='次の問題',exact=True).click();stage_id(p,first)
    p.get_by_role('button',name='次の問題',exact=True).click();stage_id(p,groups[1][1])
    p.get_by_role('button',name='前の問題',exact=True).click();stage_id(p,first)
    # Wrong first move is not a solved record. Then correct a fresh attempt.
    bad=next(a['hole'] for a in first['actions'] if a['value']==0)
    p.locator(f'.board [data-slot="{bad-1}"]').click()
    expect(p.locator('.puzzle-primary > .status')).to_contain_text('不正解')
    p.get_by_role('button',name='問題一覧',exact=True).click()
    dialog=p.get_by_role('dialog',name='問題一覧')
    expect(dialog.locator(f'[data-problem-id="{first["id"]}"]')).to_have_attribute('data-solved','false')
    dialog.locator(f'[data-problem-id="{first["id"]}"]').click();stage_id(p,first)
    p.locator(f'.board [data-slot="{first["winning"][0]-1}"]').click()
    expect(p.locator('.puzzle-primary > .status')).to_contain_text('正解')
    p.get_by_role('button',name='問題一覧',exact=True).click()
    expect(dialog).to_be_visible();expect(dialog.locator('.puzzle-list-body section')).to_have_count(3)
    expect(dialog.locator(f'[data-problem-id="{first["id"]}"]')).to_have_attribute('data-solved','true')
    expect(dialog.locator(f'[data-problem-id="{first["id"]}"]')).to_contain_text('✓')
    shot(p,tag+'_puzzle_list')
    dialog.get_by_role('checkbox',name='未正解の問題だけ表示').check()
    expect(dialog.locator(f'[data-problem-id="{first["id"]}"]')).to_have_count(0)
    expect(dialog.locator('[data-problem-id]')).to_have_count(len(DATA)-1)
    q=groups[2][min(2,len(groups[2])-1)]
    dialog.locator(f'[data-problem-id="{q["id"]}"]').click();stage_id(p,q)
    expect(p.locator('.puzzle-stage .meta strong')).to_contain_text(f'第{groups[2].index(q)+1}問 / {len(groups[2])}問')
    saved=p.evaluate('key=>localStorage.getItem(key)',KEY);assert saved and len(json.loads(saved))==1
    if BRIDGE:
        p.close();p=context.new_page();boot(harness,p,'puzzles',saved)
    else:
        p.reload()
    expect(p.locator('.puzzle-stage')).to_be_visible()
    p.get_by_role('button',name='問題一覧',exact=True).click()
    expect(p.get_by_role('dialog').locator(f'[data-problem-id="{first["id"]}"]')).to_have_attribute('data-solved','true')
    context.close();print('PASS',tag,'puzzle prev/next wrap, select level, wrong/correct, unsolved filter, persistence',flush=True)


def assert_public_text(page):
    bad=re.compile(r'気まま|届く|届か|初めの盤から|練習サイト')
    # Include collapsed details and all select options, not just visible text.
    for tab in ('play','learn','practice','puzzles','research','results'):
        go(page,tab)
        expect(page.locator('#page h1')).to_be_visible()
        if tab=='results':expect(page.locator('#result-first')).to_be_visible()
        elif tab=='puzzles':expect(page.locator('.puzzle-stage')).to_be_visible()
        assert not bad.search(page.locator('#page').text_content()),tab
    assert not bad.search(page.locator('meta[name=description]').get_attribute('content'))
    assert page.locator('#result-verification').get_by_text('ランダムに選ぶ模擬対局',exact=True).count()>=1
    for i,title in enumerate(page.locator('.result-section > h2').all_text_contents(),1):
        assert title.startswith(f'{i}. '),title
    expect(page.locator('.result-section > h2')).to_have_count(5)
    assert page.locator('.result-index button').all_text_contents()==page.locator('.result-section > h2').all_text_contents()
    assert page.locator('#page').evaluate("e=>{const w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);while(w.nextNode())if(w.currentNode.nodeValue.trim()==='null')return false;return true}")
    definitions=page.locator('.result-glossary-items li');expect(definitions).to_have_count(8)
    page.wait_for_function("""()=>{const xs=[...document.querySelectorAll('.result-glossary-items li')],b=xs.map(e=>e.getBoundingClientRect());return b.length===8&&Math.max(...b.map(r=>r.left))-Math.min(...b.map(r=>r.left))<1&&b.slice(0,-1).every((r,i)=>r.bottom<=b[i+1].top+1)}""")
    expect(page.locator('#result-heuristics').get_by_label('比べる盤の集め方')).to_have_count(0)
    expect(page.locator('#result-heuristics')).to_contain_text('選べる穴を毎回同じ確率で選')


def rule_check(page,tag):
    go(page,'learn');expect(page.locator('.board')).to_be_visible();freeze(page)
    page.locator('.board [data-slot="4"]').click()
    expect(page.locator('.board.sowing')).to_have_count(1)
    expect(page.locator('.lesson-panel > .status')).not_to_contain_text(re.compile('正解|そこではありません|答え：'))
    advance(page,0);advance(page,350)
    expect(page.locator('.board.sowing')).to_have_count(1)
    expect(page.locator('.lesson-panel > .status')).not_to_contain_text(re.compile('正解|そこではありません|答え：'))
    advance(page,2000)
    expect(page.locator('.board.sowing')).to_have_count(0)
    expect(page.locator('.lesson-panel > .status')).to_contain_text('正解')
    shot(page,tag+'_rule_answer');assert pending(page)==0;thaw(page)


def research_mode(page,mode):
    go(page,'research' if mode!='results' else 'results')
    if mode=='edit':
        page.get_by_role('button',name='自由盤面',exact=True).click()
        page.get_by_role('button',name='初期盤面',exact=True).click()
        expect(page.locator('.research-position-value')).to_have_count(1)
        # A single current-position value (not repeated in the actions panel).
        expect(page.locator('#page')).to_contain_text('手番側：')
        assert page.locator('#page').text_content().count('手番側：')==1
        return page.locator('#page'),page.locator('.board')
    if mode=='tree':
        page.get_by_role('button',name='手順探索',exact=True).click()
        host=page.locator('.tree-view');expect(host).to_have_attribute('data-depth','0')
        return host,host.locator('.board')
    host=page.locator('.result-opening-view');expect(host).to_have_attribute('data-depth','0')
    return host,host.locator('.board')


def reset_mode(page,mode,host):
    if mode=='edit':page.get_by_role('button',name='初期盤面',exact=True).click()
    elif mode=='tree':host.get_by_role('button',name='初期盤面に戻る',exact=True).click()
    else:host.get_by_role('button',name='初期盤面',exact=True).click()
    expect(host.locator('.board .pit:enabled').first).to_be_enabled()


def compare_motion(page,mode,tag,reduced=False):
    host,board=research_mode(page,mode)
    speed=host.get_by_label('演出の速さ')
    speed.select_option('normal')
    chosen=2 if mode=='results' else 0  # result root's prepared winning move starts at official hole 3
    pit=board.locator(f'[data-slot="{chosen}"]')
    expect(pit).to_be_enabled();before=ring(board)
    freeze(page);pit.click()
    if not reduced:
        expect(board).to_have_class(re.compile('sowing'))
        advance(page,0);advance(page,330)
        assert ring(board)!=before and pending(page)==1
        expect(host.locator('.hand-count')).to_have_attribute('data-remaining','3')
        assert sum(ring(board))+3==sum(before)
        # Geometry screenshot includes the active board and moving stone.
        shot(page,tag+'_'+mode+'_sowing',board)
        if mode=='tree':
            advance(page,3000)  # natural completion through the shared clock
        else:
            host.get_by_role('button',name='演出を飛ばす',exact=True).click()
    expect(board).not_to_have_class(re.compile('sowing'));expect(board.locator('.pit:enabled').first).to_be_enabled()
    after=ring(board);assert after!=before and pending(page)==0
    reset_mode(page,mode,host);assert ring(board)==before
    speed.select_option('instant');board.locator(f'[data-slot="{chosen}"]').click()
    expect(board).not_to_have_class(re.compile('sowing'));expect(board.locator('.pit:enabled').first).to_be_enabled()
    assert ring(board)==after,(mode,after,ring(board));assert pending(page)==0
    reset_mode(page,mode,host);speed.select_option('normal');thaw(page)
    print('PASS',tag,mode,'reduced' if reduced else 'animated/complete-or-skip','and instant final board equal',flush=True)


def gated_lookup(page):
    # Resolve a request for the old free board while the new move is animating.
    go(page,'research');page.get_by_role('button',name='自由盤面',exact=True).click()
    page.evaluate('''async bridge=>{
      const T=bridge?Table:(await import('./data.mjs')).Table;
      const native=T.prototype.actions;
      window.__gates=[];window.__completed=0;
      T.prototype.actions=function(board){return new Promise(resolve=>window.__gates.push(async()=>{
          const result=await native.call(this,board);resolve(result);window.__completed++;
      }))};window.__restore=()=>{T.prototype.actions=native};
    }''',BRIDGE)
    for i,v in enumerate((0,0,1,0,1,2,0,0,0,2,0,2)):
        page.locator(f'.board-editor [data-board-index="{i}"]').fill(str(v))
    page.get_by_role('button',name='この盤面を調べる',exact=True).click()
    page.wait_for_function('window.__gates.length===1')
    board=page.locator('.board');before=ring(board);freeze(page)
    board.locator('[data-slot="2"]').click();expect(board).to_have_class(re.compile('sowing'))
    advance(page,0);advance(page,150)
    page.evaluate('window.__gates.shift()()');page.wait_for_function('window.__completed===1')
    expect(board).to_have_class(re.compile('sowing'))
    assert pending(page)==1
    page.get_by_role('button',name='演出を飛ばす',exact=True).click()
    expect(board).not_to_have_class(re.compile('sowing'));after=ring(board);assert after!=before
    page.wait_for_function('window.__gates.length===1')
    expect(page.locator('.research-position-value')).to_contain_text('確認中')
    page.evaluate('window.__gates.shift()()');page.wait_for_function('window.__completed===2')
    expect(page.locator('.research-position-value')).to_contain_text(re.compile('手番側：'))
    assert ring(board)==after and pending(page)==0
    page.evaluate('window.__restore()');thaw(page)
    print('PASS old table response cannot repaint animated board; next response preserves committed board',flush=True)


def run():
    OUT.mkdir(parents=True,exist_ok=True);h=AdultHarness(bridge=BRIDGE)
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            for width,height,tag in ((1366,657,'pc'),(390,844,'phone')):
                puzzle_list(h,browser,width,height,tag)
                p=browser.new_page(viewport={'width':width,'height':height})
                boot(h,p,'play');assert_public_text(p)
                shot(p,tag+'_numbered_sections',p.locator('#result-first'))
                shot(p,tag+'_glossary',p.locator('.result-glossary'))
                rule_check(p,tag)
                for mode in ('edit','tree','results'):compare_motion(p,mode,tag)
                if tag=='pc':gated_lookup(p)
                p.close()
                p=browser.new_page(viewport={'width':width,'height':height},reduced_motion='reduce')
                boot(h,p,'research')
                for mode in ('edit','tree','results'):compare_motion(p,mode,tag,reduced=True)
                p.close()
            h.assert_local();browser.close()
            print('BROWSER PASS R11: navigation/progress, all text, numbers/glossary, delayed verdict, 3 motion views, reduced/instant/skip, stale response',flush=True)
    finally:h.close()


if __name__=='__main__':run()
