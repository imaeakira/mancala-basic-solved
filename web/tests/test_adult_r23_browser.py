"""R23: unified research, adult-only record transfer, connected stop button.
Normal navigation uses real storage; --bridge uses a same-document storage double.
"""
import json
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go
from test_adult_visual_browser import launch, freeze, advance, pending, thaw
from test_adult_r21_browser import start_puzzle

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/adult_r23'
BRIDGE='--bridge' in sys.argv
SOLVED='mancala-adult-solved-v1'
MATCH='mancala-adult-match-v1'
CHILD='mancala-kids-r3'
QUESTIONS=json.loads((ROOT/'site/content/puzzles.json').read_text(encoding='utf-8'))['puzzles']
KEYS=[q['id']+':'+','.join(map(str,q['board'])) for q in QUESTIONS[:3]]
START={'version':1,'rules':'mancala-basic-48','start':[4]*12,'initialTurn':0,'human':0,'level':0,'moves':[3]}
OTHER={**START,'human':1,'level':3,'moves':[3,6]}

def record(keys,match):
    return dict(kind='mancala-adult-record',version=1,rules='mancala-basic-48',solved=keys,match=match)


def boot(h,p,stored=None,tab='play'):
    script='''data=>{const values=new Map(Object.entries(data));Object.defineProperty(window,'localStorage',{configurable:true,value:{getItem:k=>values.get(k)??null,setItem:(k,v)=>values.set(k,String(v)),removeItem:k=>values.delete(k)}})}'''
    if BRIDGE:p.evaluate(script,stored or {})
    elif stored:
        p.add_init_script(script='''(()=>{const data='''+json.dumps(stored)+''';for(const [k,v] of Object.entries(data))localStorage.setItem(k,v)})()''')
    h.boot(p,tab)


def snapshot(p):
    return p.evaluate('keys=>keys.map(k=>localStorage.getItem(k))',[SOLVED,MATCH,CHILD])

def same_record(a,b):
    return a[2]==b[2] and all((json.loads(x) if x is not None else None)==(json.loads(y) if y is not None else None) for x,y in zip(a[:2],b[:2]))


def save_shot(p,tag,target=None):
    if target is not None:target.evaluate('e=>e.scrollIntoView({block:"start",behavior:"instant"})')
    p.screenshot(path=str(OUT/(tag+'.png')),animations='disabled')


def check_research(p,tag):
    go(p,'research');expect(p.locator('.board-editor input')).to_have_count(12)
    expect(p.locator('.research-modes,.tree-view')).to_have_count(0)
    expect(p.get_by_role('button',name='手順探索',exact=True)).to_have_count(0)
    expect(p.get_by_role('button',name='自由盤面',exact=True)).to_have_count(0)
    save_shot(p,tag+'_research')
    go(p,'results');opening=p.locator('.result-opening-view');expect(opening).to_have_attribute('data-depth','0')
    expect(opening.locator('.result-branch:enabled')).to_have_count(1)
    p.locator('#result-first .result-first-choice[data-path="36"]').click()
    expect(opening).to_have_attribute('data-depth','2');expect(opening.locator('.result-branch:enabled')).to_have_count(6)
    opening.get_by_role('button',name='1手戻る',exact=True).click();expect(opening).to_have_attribute('data-depth','1')
    expect(opening.locator('.result-branch.is-win:enabled')).to_have_count(2)
    opening.get_by_role('button',name='初期盤面',exact=True).click();expect(opening).to_have_attribute('data-depth','0')
    opening.get_by_label('探索範囲').select_option('all');opening.get_by_role('button',name='範囲を切り替える').click();expect(opening.locator('.result-branch:enabled')).to_have_count(6)
    opening.locator('.result-branch[data-number="1"]').click();expect(opening).to_have_attribute('data-depth','1')
    expected=opening.locator('.board [data-number]').evaluate_all('xs=>xs.sort((a,b)=>+a.dataset.number-+b.dataset.number).map(x=>+x.dataset.count)')
    opening.get_by_role('button',name='自由盤面で調べる',exact=True).click();expect(p.locator('.research-free-board .board')).to_be_visible()
    p.wait_for_function('xs=>JSON.stringify([...document.querySelectorAll(".research-free-board .board [data-number]")].sort((a,b)=>+a.dataset.number-+b.dataset.number).map(x=>+x.dataset.count))===JSON.stringify(xs)',arg=expected)
    print('PASS',tag,'free-board-only and unified opening with both ranges / back / handoff',flush=True)


def transfer(p,tag):
    go(p,'play');expect(p.locator('.match-meta')).to_contain_text('47石')
    def records():
        p.locator('.records-entry').click();expect(p.locator('body')).to_have_attribute('data-tab','records');expect(p.locator('#adult-record-transfer')).to_be_visible()
    records();panel=p.locator('.adult-transfer')
    original=snapshot(p);save_shot(p,tag+'_transfer',panel.locator('h2'));save_shot(p,tag+'_transfer_input',panel.get_by_label('読み込む記録'))
    with p.expect_download() as download:panel.get_by_role('button',name='ファイルに書き出す',exact=True).click()
    d=download.value;assert d.suggested_filename=='mancala-adult-record.json';raw=d.path().read_text(encoding='utf-8');assert json.loads(raw)==record(KEYS[:2],START)
    panel.get_by_role('button',name='文字をコピーする',exact=True).click();expect(panel.get_by_label('書き出した記録')).to_have_value(raw)
    assert snapshot(p)==original
    pasted=panel.get_by_label('読み込む記録',exact=True);check=panel.get_by_role('button',name='貼り付けた記録を確認する');preview=panel.get_by_role('region',name='置き換える前の確認')
    for bad in ['{',(ROOT/'tests/fixtures/adult_r23/kids-record.json').read_text(encoding='utf-8'),json.dumps(record(KEYS[:2],{**START,'moves':[3,3]}))]:
        pasted.fill(bad);check.click();expect(panel.locator('.adult-transfer-status')).to_contain_text('読み込み失敗');expect(preview).to_be_hidden();assert snapshot(p)==original
    alternate=json.dumps(record([KEYS[2]],OTHER))
    panel.get_by_label('記録ファイルを選ぶ').set_input_files({'name':'other.json','mimeType':'application/json','buffer':alternate.encode('utf-8')})
    expect(preview).to_be_visible();expect(preview).to_contain_text('今の正解記録：2問 ／ 読み込む正解記録：1問');expect(preview).to_contain_text('2手・盤上46石');assert snapshot(p)==original
    save_shot(p,tag+'_preview',preview.locator('h3'))
    save_shot(p,tag+'_preview_confirm',preview.get_by_role('button',name='この記録に置き換える'))
    preview.get_by_role('button',name='やめる',exact=True).click();expect(preview).to_be_hidden();assert snapshot(p)==original
    panel.get_by_label('記録ファイルを選ぶ').set_input_files({'name':'other.json','mimeType':'application/json','buffer':alternate.encode('utf-8')});expect(preview).to_be_visible();assert snapshot(p)==original
    preview.get_by_role('button',name='この記録に置き換える',exact=True).click();expect(panel.locator('.adult-transfer-status')).to_have_text('記録を読み込みました。');go(p,'play');expect(p.locator('.match-meta')).to_contain_text('46石')
    a=snapshot(p);assert json.loads(a[0])==[KEYS[2]] and json.loads(a[1])==OTHER and a[2]==original[2]
    records();pasted.fill(raw);check.click();expect(preview).to_be_visible();preview.get_by_role('button',name='この記録に置き換える').click();expect(panel.locator('.adult-transfer-status')).to_have_text('記録を読み込みました。');go(p,'play');expect(p.locator('.match-meta')).to_contain_text('47石');assert same_record(snapshot(p),original)
    go(p,'puzzles');p.get_by_role('button',name='問題一覧',exact=True).click();expect(p.locator('dialog [data-solved="true"]')).to_have_count(2);p.get_by_role('button',name='閉じる',exact=True).click();go(p,'play')
    # An empty imported record clears both the saved continuation and live match.
    records();pasted.fill(json.dumps(record([],None)));check.click();expect(preview).to_contain_text('読み込む途中の対局：なし');preview.get_by_role('button',name='この記録に置き換える').click();expect(panel.locator('.adult-transfer-status')).to_have_text('記録を読み込みました。');go(p,'play');expect(p.locator('.match-meta')).to_contain_text('48石');assert snapshot(p)==['[]',None,original[2]]
    go(p,'puzzles');p.get_by_role('button',name='問題一覧',exact=True).click();expect(p.locator('dialog [data-solved="true"]')).to_have_count(0);p.get_by_role('button',name='閉じる',exact=True).click()
    print('PASS',tag,'file/clipboard text, invalid/children rejection, preview/cancel, replacement and empty record',flush=True)


def auto_stop(p,tag,speed):
    start_puzzle(p,speed)
    # Hold auto delays only; advance the genuine animation via the existing test clock.
    p.evaluate('''()=>{window.__timeouts=[];const native=window.setTimeout.bind(window);window.__nativeTimeout=native;window.setTimeout=(cb,ms,...args)=>ms===120?(window.__timeouts.push(()=>cb(...args)),0):native(cb,ms,...args);
      window.__stopIdentity=document.querySelector('.puzzle-auto');window.__detached=0;window.__watchStop=new MutationObserver(records=>{for(const r of records)for(const n of r.removedNodes)if(n===window.__stopIdentity||n.contains?.(window.__stopIdentity))window.__detached++});window.__watchStop.observe(document.body,{childList:true,subtree:true});}''')
    freeze(p);p.get_by_role('button',name='最後まで自動で進める',exact=True).click()
    stop=p.get_by_role('button',name='自動を止める',exact=True)
    expect(stop).to_be_enabled();p.wait_for_function('window.__timeouts.length===1');p.evaluate('window.__timeouts.shift()()')
    expect(p.locator('.match-meta')).to_contain_text('/ 2手')
    if speed!='instant':
        expect(p.locator('.board.sowing')).to_have_count(1);advance(p,0);advance(p,200)
        assert p.evaluate('window.__stopIdentity===document.querySelector(".puzzle-auto")&&window.__detached===0')
        if speed=='normal':save_shot(p,tag+'_auto',p.locator('.puzzle-stage'))
        advance(p,4000);expect(p.locator('.board.sowing')).to_have_count(0)
    else:expect(p.locator('.board.sowing')).to_have_count(0)
    # The next render and table response must leave the button connected.
    p.wait_for_function('window.__timeouts.length===1');assert p.evaluate('window.__stopIdentity===document.querySelector(".puzzle-auto")&&window.__detached===0')
    p.evaluate('window.__timeouts.shift()()');expect(p.locator('.match-meta')).to_contain_text('/ 3手')
    expect(stop).to_be_enabled();assert p.evaluate('window.__stopIdentity===document.querySelector(".puzzle-auto")&&window.__detached===0')
    stop.click()
    if speed!='instant':
        expect(stop).to_be_disabled();p.get_by_role('button',name='演出を飛ばす',exact=True).click()
    expect(p.get_by_role('button',name='最後まで自動で進める',exact=True)).to_be_visible()
    expect(p.locator('.match-meta')).to_contain_text('/ 3手');assert p.evaluate('window.__stopIdentity===document.querySelector(".puzzle-auto")&&window.__detached===0')
    p.evaluate('''()=>{while(window.__timeouts.length)window.__timeouts.shift()();window.__watchStop.disconnect();window.setTimeout=window.__nativeTimeout}''')
    assert pending(p)==0;thaw(p);p.wait_for_timeout(400);expect(p.locator('.match-meta')).to_contain_text('/ 3手')
    print('PASS',tag,speed,'stable connected stop across two moves and no extra move after stop',flush=True)


def run():
    OUT.mkdir(parents=True,exist_ok=True);h=AdultHarness(bridge=BRIDGE)
    try:
        with sync_playwright() as pw:
            b=launch(pw);print('Browser',b.version,'bridge' if BRIDGE else 'direct',flush=True)
            for tag,w,ht in [('pc',1366,657),('pixel',412,839)]:
                options=dict(viewport={'width':w,'height':ht},is_mobile=w<900,has_touch=w<900,device_scale_factor=1,accept_downloads=True)
                p=b.new_page(**options,reduced_motion='reduce');boot(h,p,{SOLVED:json.dumps(KEYS[:2]),MATCH:json.dumps(START),CHILD:'untouched'});check_research(p,tag);transfer(p,tag);p.close()
                p=b.new_page(**options);boot(h,p,tab='puzzles')
                for speed in ('slow','normal','fast','instant'):auto_stop(p,tag,speed)
                p.close()
            b.close();h.assert_local();print('R23 BROWSER PASS',flush=True)
    finally:h.close()

if __name__=='__main__':run()
