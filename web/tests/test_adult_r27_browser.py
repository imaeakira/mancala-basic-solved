"""R27 compact play/training, settings, stable touch, undo/history/hints.
Normal HTTP and native Storage by default; --bridge is an explicit fallback.
"""
import json
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go
from test_adult_visual_browser import launch
from test_adult_r23_browser import boot
from adult_r27_support import open_match_settings, open_history
from adult_test_wait import wait_predicate

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/adult_r27'
BRIDGE='--bridge' in sys.argv
KEY='mancala-adult-game-settings-v1'
SIZES=[(320,740),(390,844),(412,839),(1366,900)]


def button(p,name):return p.get_by_role('button',name=name,exact=True)
def ring(p):return p.locator('.board [data-slot]').evaluate_all('xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(e=>+e.dataset.count)')
def settled(p):expect(p.locator('#coverage')).to_be_hidden(timeout=15000)
def shot(p,name,full=False):p.screenshot(path=str(OUT/(name+'.png')),full_page=full,animations='disabled')
def geometry(p):
    return p.evaluate('''()=>{const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,b:r.bottom}};
      return {viewport:[innerWidth,innerHeight],scroll:document.documentElement.scrollWidth,stage:rect(document.querySelector('.game-stage')),board:rect(document.querySelector('.game-stage .board')),controls:[...document.querySelectorAll('.match-primary-controls button')].map(e=>({text:e.textContent,...rect(e)})),height:document.documentElement.scrollHeight}}''')


def initial(p,tab,w):
    settled(p);p.evaluate('scrollTo(0,0)');report=geometry(p)
    assert p.locator('.match-settings').get_attribute('open') is None
    assert p.locator('.match-history').get_attribute('open') is None
    expect(p.locator('.match-primary-controls button')).to_have_count(4)
    expect(p.locator('#page input[type=file]')).to_have_count(0)
    assert not any(x in p.locator('#page').inner_text() for x in ['待った','棋譜を書き出す','棋譜を読み込む','下段はあなたの陣です。穴とゴールの番号は公式マニュアルと同じです。','答えを表示すると、現在の手番から見た各手の勝敗を確認できます。'])
    assert p.locator('.match-primary-controls').evaluate('e=>e.previousElementSibling.matches(".game-stage")')
    assert p.locator('.match-hints').evaluate('e=>!!(e.compareDocumentPosition(document.querySelector(".match-history"))&Node.DOCUMENT_POSITION_FOLLOWING)')
    assert report['scroll']<=w and report['stage']['b']<=report['controls'][0]['y']
    assert all(r['h']>=44 and r['w']>=44 and r['x']>=0 and r['x']+r['w']<=w+0.5 for r in report['controls']),report
    assert report['board']['b']<=p.viewport_size['height'],report
    assert max(r['b'] for r in report['controls'])<=p.viewport_size['height'],report
    expect(button(p,'1手戻す')).to_be_disabled()
    expect(p.locator('.match-settings summary')).to_contain_text('求めた時だけ')
    return dict(tab=tab,**report)


def exercise(p,tab,w):
    # Three real repeated touches without re-locating between presses; check board changes.
    name='練習用の盤面' if tab=='practice' else '途中盤面から開始'
    p.evaluate('scrollTo(0,0)');target=button(p,name);target.scroll_into_view_if_needed();r=target.bounding_box();positions=[];previous=ring(p)
    for _ in range(3):
        if w==390:p.touchscreen.tap(r['x']+r['width']/2,r['y']+r['height']/2)
        else:target.click()
        assert wait_predicate(lambda:ring(p)!=previous), (tab,w,previous)
        previous=ring(p);now=target.bounding_box();positions.append(now)
        if w==390:assert abs(now['x']-r['x'])<=1 and abs(now['y']-r['y'])<=1,(r,positions)
    # Hint result is before the folded history, and uses the original table.
    button(p,'ヒントを表示').click();expect(p.locator('.match-hints .actions .tag').first).not_to_have_text('未確認',timeout=15000)
    expect(button(p,'答えを隠す')).to_be_enabled();button(p,'答えを隠す').click();expect(p.locator('.match-hints')).to_be_empty()
    # Back to starting board; choose a move retaining the turn, then undo.
    button(p,'新規対局開始').click();before=ring(p)
    p.locator('.board [data-slot="2"]').click();expect(p.locator('.history span')).to_have_count(1,timeout=15000)
    open_history(p);expect(p.locator('.history span').first).to_be_visible();expect(p.locator('.history span').first).to_contain_text('3番')
    if w==390:
        p.locator('.match-history').scroll_into_view_if_needed();shot(p,tab+'_history_390')
    button(p,'1手戻す').click();assert ring(p)==before;expect(p.locator('.history')).to_have_text('まだ手を選んでいません。');expect(button(p,'1手戻す')).to_be_disabled()
    return positions


def settings(p,tab,w):
    open_match_settings(p);d=p.locator('.match-settings');before=ring(p)
    if tab=='play':
        p.get_by_label('自分の手番').select_option('1');p.get_by_label('対局相手').select_option('2')
        expect(d.locator('summary')).to_contain_text('後手・中級')
    p.get_by_label('演出の速さ').select_option('instant');button(p,'音：オン').click()
    p.get_by_label('ヒント表示').select_option('off');expect(button(p,'ヒントを表示')).to_be_disabled()
    expect(d.locator('summary')).to_contain_text('演出：演出なし');expect(d.locator('summary')).to_contain_text('音：オフ');expect(d.locator('summary')).to_contain_text('ヒント：なし')
    assert ring(p)==before
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    targets=p.locator('.match-settings summary,.match-settings select,.match-settings button,.match-history summary').evaluate_all('''xs=>xs.map(e=>{const r=e.getBoundingClientRect();return [r.left,r.right,r.width,r.height]})''')
    assert all(left>=0 and right<=w+.5 and width>=44 and height>=44 for left,right,width,height in targets),targets
    if w==390:
        d.scroll_into_view_if_needed();shot(p,tab+'_settings_390')
    d.locator('summary').click();expect(d).not_to_have_attribute('open','');assert p.evaluate('localStorage.getItem("'+KEY+'")')
    return p.evaluate('key=>localStorage.getItem(key)',KEY)


def run():
    OUT.mkdir(parents=True,exist_ok=True);h=AdultHarness(bridge=BRIDGE);metrics=[]
    try:
        with sync_playwright() as pw:
            b=launch(pw)
            for w,ht in SIZES:
                for tab in ('play','practice'):
                    ctx=b.new_context(viewport={'width':w,'height':ht},device_scale_factor=1,is_mobile=w<650,has_touch=w<650,reduced_motion='reduce')
                    p=ctx.new_page();boot(h,p,tab=tab);m=initial(p,tab,w)
                    if w==390:shot(p,tab+'_first_390');shot(p,tab+'_full_390',True)
                    if w==1366 and tab=='play':shot(p,'play_pc_1366')
                    if w==390:m['repeated_positions']=exercise(p,tab,w)
                    raw=settings(p,tab,w)
                    if BRIDGE:
                        p.close();p=ctx.new_page();boot(h,p,stored={KEY:raw},tab=tab)
                    else:p.reload()
                    settled(p);expect(p.locator('.match-settings')).not_to_have_attribute('open','');expect(p.locator('.match-settings summary')).to_contain_text('ヒント：なし');expect(p.locator('.match-settings summary')).to_contain_text('音：オフ');expect(p.locator('.match-settings summary')).to_contain_text('演出：演出なし');expect(button(p,'ヒントを表示')).to_be_disabled()
                    if tab=='play':expect(p.locator('.match-settings summary')).to_contain_text('後手・中級')
                    go(p,'learn');go(p,tab);expect(p.locator('.match-settings')).not_to_have_attribute('open','');expect(p.locator('.match-settings summary')).to_contain_text('ヒント：なし')
                    open_match_settings(p);p.get_by_label('ヒント表示').select_option('always');expect(button(p,'答えを隠す')).to_be_enabled();expect(p.locator('.match-hints .actions').first).to_be_visible(timeout=15000)
                    p.get_by_label('ヒント表示').select_option('ask');expect(button(p,'ヒントを表示')).to_be_enabled()
                    metrics.append(m);print('PASS',tab,w,ht,'initial geometry, settings, storage reload, hint modes',flush=True);ctx.close()
            b.close();h.assert_local()
        (OUT/'geometry.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    finally:h.close()

if __name__=='__main__':run()
