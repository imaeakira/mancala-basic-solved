"""R29: real UI, fixed-seed rounds, shared hint result and late-answer guards.
Native mode tests real Storage/reload. --bridge carries only serialized Storage
into a fresh document, as in R25, on hosts that block localhost navigation.
"""
import os
import json
import re
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT
from kids_visual_support import visual_check
from test_kids_r20_teacher_browser import patch_table
from test_kids_r21_browser import setup, ready, ring, make_mistake, finish, stars
from model import sow
from hint_r33b_support import wait_ranks

OUT=ROOT/'evidence/r29/screens'
SIZES=[(320,568),(390,844),(412,839),(1366,657)]
KEY='mancala-kids-always-hint-v1'
ROUND='mancala-kids-round-v1'
BASE={'teacherMet':True,'sound':False,'speed':'instant','speedVersion':2}

def click(p,name):p.get_by_role('button',name=name,exact=True).click()
def toggle(p,on):
    t=p.locator('.always-hint');expect(t).to_have_attribute('aria-pressed',str(on).lower());expect(t).to_have_text('ヒント ずっと：'+('オン' if on else 'オフ'));return t

def advice(p):
    expect(p.get_by_role('button',name='ヒント',exact=True)).to_be_enabled(timeout=30000)
    expect(p.locator('.hint-note')).not_to_be_empty(timeout=30000)
    expect(p.locator('.hint-note')).not_to_contain_text('さがしている',timeout=30000)
    wait_ranks(p, 'kids', expected=None)  # Compare the full advice only after it settles.
    return (p.locator('.hint-note').inner_text(),p.locator('.kid-pit.marked').evaluate_all('xs=>xs.map(x=>Number(x.dataset.slot))'))

def clear(p):
    expect(p.locator('.hint-note')).to_be_empty();expect(p.locator('.kid-pit.marked')).to_have_count(0)

def controls(p):
    def check():
        d=p.locator('.actions-row.has-auto-hint').evaluate('''e=>({w:innerWidth,scroll:document.documentElement.scrollWidth,r:[...e.children].map(x=>{const b=x.getBoundingClientRect();return [b.left,b.right,b.width,b.height]})})''')
        assert len(d['r'])==4 and d['scroll']<=d['w'] and all(l>=-0.1 and r<=d['w']+0.1 and w>=44 and h>=44 for l,r,w,h in d['r']),d
    visual_check(p,check)

def shot(p,label,name,target=None):
    if target:p.locator(target).scroll_into_view_if_needed()
    p.screenshot(path=str(OUT/f'{label}_{name}.png'),animations='disabled')

def track(p,h):
    patch_table(p,h,'''const original=target.actions;window.__hintCalls={};window.__hintGate=false;window.__hintWait=[];
    target.actions=async function(board,...args){if(args[0]?.tableEvidence){const key=board.join(',');window.__hintCalls[key]=(window.__hintCalls[key]||0)+1;
    if(window.__hintGate)await new Promise(r=>window.__hintWait.push({key,release:r}));}return original.call(this,board,...args)};''')

def counts(p):return p.evaluate('window.__hintCalls')

def reload_page(p,b,h,vp):
    if not h.bridge:p.reload();return p
    saved=h.saved(p);r=p.evaluate('(k)=>JSON.parse(sessionStorage.getItem(k)||"null")',ROUND);pref=p.evaluate('(k)=>localStorage.getItem(k)',KEY);p.close()
    q=b.new_page(viewport=vp,has_touch=True,reduced_motion='reduce');source=h.code
    try:
        # Restore the saved preference before the application loads, not live JS state.
        h.code=f'localStorage.setItem({json.dumps(KEY)},{json.dumps(pref)});\n'+source
        h.boot(q,stored=saved,round_record=r)
    finally:h.code=source
    return q

def no_toggle(p):expect(p.locator('.always-hint')).to_have_count(0)

def win_after_mistake(p,h):
    setup(p,h,0,2);ready(p);before=stars(p)
    for _ in range(140):
        p.wait_for_function('''()=>!!document.querySelector('.kid-pit.playable')||[...document.querySelectorAll('button')].some(b=>b.textContent==='もういっかい！')''',timeout=20000)
        if p.get_by_role('button',name='もういっかい！',exact=True).count():break
        p.locator('.kid-pit.playable').first.click()
    else:raise AssertionError('match did not finish')
    expect(p.locator('.game-message')).to_contain_text('きみの かち');expect(p.locator('.active-game')).to_have_attribute('data-analysis-pending','0',timeout=90000)
    expect(p.locator('.round-tip')).to_be_hidden();expect(p.get_by_role('button',name='ここから やってみる！',exact=True)).to_have_count(0)
    assert stars(p)>before;expect(p.get_by_role('button',name='ふりかえり',exact=True)).to_be_visible();expect(p.get_by_role('button',name='もういっかい！',exact=True)).to_be_visible()

def run():
    OUT.mkdir(parents=True,exist_ok=True);h=KidsBrowser('--bridge' in sys.argv)
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,height in SIZES:
                label=f'{w}x{height}';vp={'width':w,'height':height}
                p=b.new_page(viewport=vp,has_touch=True,reduced_motion='reduce');h.boot(p,stored=BASE);track(p,h)
                setup(p,h,0,1);ready(p);toggle(p,False);clear(p);controls(p);shot(p,label,'off','.actions-row')
                click(p,'ヒント');manual=advice(p);assert manual[1],manual;initial=counts(p);assert initial.get(','.join(['1']*12))==1,initial
                toggle(p,False).click();toggle(p,True);assert advice(p)==manual;controls(p);shot(p,label,'on','.actions-row');
                if w==320:shot(p,label,'on_note','.hint-note')
                toggle(p,True).click();clear(p);toggle(p,False).click();assert advice(p)==manual;click(p,'ヒント');assert advice(p)==manual;assert counts(p)==initial
                # Extra turn then hand over: each new child position is hinted with no click.
                prev=ring(p);board=tuple(prev[:6]+prev[7:13]);assert sow(board,5)[1]
                p.locator('[data-slot="5"]').click();ready(p);assert ring(p)!=prev;extra=advice(p);assert extra[0]
                prev=ring(p);board=tuple(prev[:6]+prev[7:13]);passing=next(i for i in range(6) if board[i] and not sow(board,i)[1]);p.locator(f'[data-slot="{passing}"]').click();ready(p);assert ring(p)!=prev;after=advice(p);assert after[0]
                # OFF leaves next turn manual-only; turning ON again reuses current hint.
                toggle(p,True).click();clear(p);toggle(p,False).click();assert advice(p)==after;assert p.evaluate('(k)=>localStorage.getItem(k)',KEY)=='true'
                expect(p.locator('.active-game')).to_have_attribute('data-analysis-pending','0',timeout=90000);before=ring(p);saved=h.saved(p);p=reload_page(p,b,h,vp);ready(p);assert ring(p)==before;toggle(p,True);advice(p);expect(p.locator('.active-game')).to_have_attribute('data-analysis-pending','0',timeout=90000);assert h.saved(p)==saved
                setup(p,h,0,1);ready(p);toggle(p,True);advice(p);toggle(p,True).click();clear(p)
                p.locator('[data-slot="5"]').click();ready(p);expect(p.locator('.position-line')).not_to_have_attribute('data-outcome','pending',timeout=30000);clear(p);click(p,'ヒント');advice(p)
                win_after_mistake(p,h);shot(p,label,'win','.game-message');click(p,'ふりかえり');expect(p.locator('.review-copy')).to_contain_text('あいてが かてる てを つづけると');expect(p.locator('[data-slot="5"]')).to_have_class(re.compile(r'\bmarked\b'));expect(p.locator('[data-slot="0"]')).to_have_class(re.compile(r'\blast\b'));h.child_text(p);p.close()
                print('PASS',label,'extra turn, opponent reply, cached toggle/manual, reload, next game, button geometry, victory and explicit proof review',flush=True)
            # Delay a real analysis. OFF before completion must not resurrect it;
            # re-enable uses its completed result. A move while delayed must not
            # let old marks overwrite the next board.
            p=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce');h.boot(p,stored=BASE);track(p,h)
            h.home(p);p.get_by_role('button',name='じぶんで えらぶ',exact=False).click();p.locator('[data-opponent="0"]').click();p.locator('[data-size="1"]').click();p.evaluate('window.__hintGate=true');click(p,'はじめる！');ready(p);toggle(p,False).click();p.wait_for_function('(window.__hintWait||[]).length>=1');toggle(p,True).click();clear(p)
            p.evaluate('window.__hintGate=false;window.__hintWait.splice(0).forEach(x=>x.release())');expect(p.get_by_role('button',name='ヒント',exact=True)).to_be_enabled(timeout=30000);clear(p);old=counts(p);toggle(p,False).click();advice(p);assert counts(p)==old
            # New round: hold initial and following extra-turn answers independently.
            # Finish the newer one first and release the stale result last.
            p.evaluate('window.__hintCalls={};window.__hintGate=true;window.__hintWait=[]');setup(p,h,0,1);ready(p);toggle(p,True)
            p.wait_for_function('(window.__hintWait||[]).some(x=>x.key===Array(12).fill(1).join(","))')
            p.locator('[data-slot="5"]').click();ready(p);r=ring(p);newkey=','.join(map(str,r[:6]+r[7:13]));assert newkey!=','.join(['1']*12)
            p.wait_for_function('key=>(window.__hintWait||[]).some(x=>x.key===key)',arg=newkey)
            p.evaluate('key=>{window.__hintGate=false;const release=window.__hintWait.filter(x=>x.key===key);window.__hintWait=window.__hintWait.filter(x=>x.key!==key);release.forEach(x=>x.release())}',newkey)
            current=advice(p);p.evaluate('window.__hintWait.splice(0).forEach(x=>x.release())');expect(p.locator('.active-game')).to_have_attribute('data-analysis-pending','0',timeout=90000);assert advice(p)==current;assert ring(p)==r;assert counts(p)[newkey]==1 and counts(p)[','.join(['1']*12)]==1
            print('PASS late hint for prior board cannot overwrite current auto hint',flush=True)
            # Opponent/challenge and practice are isolated even with ON persisted.
            setup(p,h,0,1,challenge=True);ready(p);no_toggle(p);expect(p.get_by_role('button',name='ヒント',exact=True)).to_have_count(0);expect(p.locator('.kid-pit.marked')).to_have_count(0)
            h.home(p);p.get_by_role('button',name='じぶんで えらぶ',exact=False).click();click(p,'ふたりで あそぶ');p.locator('[data-size="1"]').click();click(p,'はじめる！');ready(p);no_toggle(p);expect(p.get_by_role('button',name='ヒント',exact=True)).to_have_count(0)
            h.home(p);p.get_by_role('button',name='れんしゅう',exact=False).click();p.get_by_role('button',name='かてる て クイズ',exact=False).click();p.locator('[data-puzzle-index="0"]').click();no_toggle(p);expect(p.locator('.kid-pit.marked')).to_have_count(0);click(p,'ヒント');expect(p.locator('.kid-pit.marked').first).to_be_visible()
            # Actual reachable purple/blue position from the R4 regression. The
            # first read of this board is incomplete; ON renders blue without
            # retrying in a loop. Manual retry restores the real purple hint.
            toggle_state=p.evaluate('(k)=>localStorage.getItem(k)',KEY);assert toggle_state=='true'
            setup(p,h,0,2);ready(p);toggle(p,True).click();clear(p)
            patch_table(p,h,'''const previous=target.actions;window.__blueReads=0;target.actions=async function(board,...args){const a=await previous.call(this,board,...args);if(args[0]?.tableEvidence&&board.join(',')==='0,0,0,0,1,2,0,0,0,3,1,0'&&++window.__blueReads===1)return a.map(m=>({...m,value:null}));return a}''')
            sequence=[3,0,1,4,5,3,2,0,1,2,3,4,1,0,1,5,2,5,4,3,5,4,0,4,0,5,1,2,4,3]
            for slot in sequence:
                ready(p);p.locator(f'[data-slot="{slot}"]').click()
            ready(p);r=ring(p);assert r[:6]+r[7:13]==[0,0,0,0,1,2,0,0,0,3,1,0]
            toggle(p,False).click();blue=advice(p);assert 'あおく ひかる' in blue[0] and blue[1]==[4],blue;expect(p.locator('.board-wrap')).to_have_class(re.compile(r'\brule-hint\b'));assert p.evaluate('window.__blueReads')==1
            toggle(p,True).click();clear(p);toggle(p,False).click();assert advice(p)==blue;assert p.evaluate('window.__blueReads')==1
            click(p,'ヒント');purple=advice(p);assert 'むらさき' in purple[0] and purple[1]==[4],purple;expect(p.locator('.board-wrap')).to_have_class(re.compile(r'\bresist\b'));assert p.evaluate('window.__blueReads')==2
            print('PASS automatic blue, no repeated auto request, manual retry and purple advice',flush=True)
            # Certified teacher loss: keep notebook, direct recap retry and exactly one reward.
            setup(p,h,3,1);ready(p);toggle(p,True).click();make_mistake(p);finish(p,False);expect(p.locator('.active-game')).to_have_attribute('data-analysis-pending','0',timeout=90000);expect(p.locator('.round-tip h2')).to_have_text('ここが ポイント！');expect(p.locator('.round-tip')).to_contain_text('えらんだ ては、あいてが まちがえなければ かてなかったよ。');before=stars(p);notes=h.saved(p)['notes'];assert notes
            click(p,'ここから やってみる！');ready(p);finish(p,True);expect(p.locator('.active-game')).to_have_attribute('data-analysis-pending','0',timeout=90000);assert stars(p)==before+12;assert h.saved(p)['notes']==notes;expect(p.get_by_role('button',name='ここから やってみる！',exact=True)).to_have_count(0);h.balances(p);h.child_text(p);p.close()
            assert not h.errors,h.errors;b.close();print('PASS delayed OFF/ON, practice/challenge/friend isolation, certified loss replay wins and earns once',flush=True)
    finally:h.close()

if __name__=='__main__':run()
