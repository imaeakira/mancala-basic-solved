"""Real DOM, real bundled table. --bridge is the existing restricted-host adapter."""
import json
import sys
from pathlib import Path
from time import perf_counter
from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go
from test_adult_r23_browser import boot
from test_adult_visual_browser import launch
from hint_r33b_support import wait_ranks, WATCHDOG_MS
from adult_r27_support import position_fixture, install_fixture_route, open_match_settings
from kids_r20_support import KidsBrowser
from test_kids_r20_teacher_browser import patch_table
from test_kids_r21_browser import setup, ready

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/win_hint_r1n/screens'
FIX=json.loads((ROOT/'tests/fixtures/win_hint_r1n.json').read_text(encoding='utf-8'))['fixtures']
BRIDGE='--bridge' in sys.argv
SIZES=[(320,740),(390,844),(412,839),(1366,900)]

def click(p,text):p.get_by_role('button',name=text,exact=True).click()
def geometry(p,selectors):
    d=p.evaluate('''sels=>({w:innerWidth,scroll:document.documentElement.scrollWidth,body:document.body.scrollWidth,items:sels.flatMap(s=>[...document.querySelectorAll(s)].map(e=>{let r=e.getBoundingClientRect();return {s,left:r.left,right:r.right,width:r.width,scroll:e.scrollWidth,client:e.clientWidth}}))})''',selectors)
    assert d['scroll']<=d['w'] and d['body']<=d['w'],d
    assert d['items'] and all(x['left']>=-1 and x['right']<=d['w']+1 and x['width']>0 and x['scroll']<=x['client']+2 for x in d['items']),d
    return d

def set_position(p,f,turn=0):
    position_fixture(p,dict(version=1,rules='mancala-basic-48',start=f['board'],initialTurn=turn,human=turn,moves=[]))

def adult_ranks(p,f):
    expected={x['hole']:x['rank'] for x in f['scores']}
    wait_ranks(p,'adult')
    assert p.locator('.match-hints [data-hint-rank]').count()==len(expected)
    actual=p.locator('.match-hints [data-hint-rank]').evaluate_all('xs=>Object.fromEntries(xs.map(x=>[x.dataset.hole,+x.dataset.hintRank]))')
    assert actual=={str(k):v for k,v in expected.items()},actual
    assert p.locator('.game-stage .pit.win').evaluate_all('xs=>xs.map(x=>+x.dataset.hole).sort((a,b)=>a-b)')==f['wins']
    assert sorted(p.locator('.game-stage .pit.win').evaluate_all('xs=>xs.filter(x=>x.querySelector(".hole-eval")?.textContent.includes("★")).map(x=>+x.dataset.hole)'))==sorted(k for k,v in expected.items() if v==1)
    assert p.locator('.match-hints .tag.wintext').count()==len(expected)

def kids_ranks(p,f):
    wait_ranks(p,'kids')
    assert p.locator('.kid-pit.marked').evaluate_all('xs=>xs.map(x=>+x.dataset.slot)')==f['wins']
    assert p.locator('.kid-pit.recommended').evaluate_all('xs=>xs.map(x=>+x.dataset.slot)')==[x['hole'] for x in f['scores'] if x['rank']==1]
    expect(p.locator('.kid-pit.recommended').first).to_have_attribute('aria-label',__import__('re').compile('おすすめ'))

def run():
    OUT.mkdir(parents=True,exist_ok=True);a=AdultHarness(bridge=BRIDGE);k=KidsBrowser(BRIDGE);measure=[]
    try:
        with sync_playwright() as pw:
            b=launch(pw)
            for w,h in SIZES:
                vp={'width':w,'height':h};p=b.new_page(viewport=vp,has_touch=w<650,reduced_motion='reduce');install_fixture_route(p);boot(a,p,tab='play');f=FIX['one_start'];set_position(p,f)
                t=perf_counter();click(p,'ヒントを表示');expect(p.locator('.match-hints .tag').first).to_be_visible(timeout=WATCHDOG_MS);primary=(perf_counter()-t)*1000;adult_ranks(p,f);rank=(perf_counter()-t)*1000
                geo=geometry(p,['.match-hints .action','.win-hint-rank','.game-stage .pit']);measure.append({'site':'adult','w':w,'primary_ms':primary,'ranking_ms':rank,'geometry':geo})
                if w in (390,1366):p.screenshot(path=str(OUT/f'adult_{w}.png'),full_page=True,animations='disabled')
                click(p,'答えを隠す');expect(p.locator('.game-stage .pit.win')).to_have_count(0);expect(p.locator('.match-hints')).to_be_empty()
                # Ranking unavailable while root values still readable: no false superiority.
                if BRIDGE:p.evaluate('()=>{table.hintValue=async()=>null}')
                else:p.evaluate('async()=>{const {Table}=await import("./data.mjs");Table.prototype.hintValue=async()=>null}')
                set_position(p,FIX['mixed']);click(p,'ヒントを表示');expect(p.locator('.game-stage .pit.win')).to_have_count(3,timeout=WATCHDOG_MS);wait_ranks(p,'adult','unavailable');expect(p.locator('.match-hints [data-hint-rank]')).to_have_count(0)
                open_match_settings(p);p.get_by_label('ヒント表示').select_option('off');expect(p.locator('.game-stage .pit.win')).to_have_count(0);p.close()
                q=b.new_page(viewport=vp,has_touch=w<650,reduced_motion='reduce');k.boot(q,stored={'sound':False,'speed':'instant','speedVersion':2});setup(q,k,0,1);ready(q)
                t=perf_counter();click(q,'ヒント');expect(q.locator('.kid-pit.marked').first).to_be_visible(timeout=WATCHDOG_MS);primary=(perf_counter()-t)*1000;kids_ranks(q,f);rank=(perf_counter()-t)*1000
                geo=geometry(q,['.kid-pit.recommended','.hint-note']);measure.append({'site':'kids','w':w,'primary_ms':primary,'ranking_ms':rank,'geometry':geo})
                if w==390:q.screenshot(path=str(OUT/'kids_390.png'),full_page=True,animations='disabled')
                click(q,'ヒント ずっと：オフ');kids_ranks(q,f);click(q,'ヒント ずっと：オン');expect(q.locator('.kid-pit.recommended')).to_have_count(0);expect(q.locator('.kid-pit.marked')).to_have_count(0)
                patch_table(q,k,'target.hintValue=async()=>null;');setup(q,k,0,1);ready(q);click(q,'ヒント');expect(q.locator('.kid-pit.marked')).to_have_count(2,timeout=WATCHDOG_MS);wait_ranks(q,'kids','unavailable');expect(q.get_by_role('button',name='ヒント',exact=True)).to_be_enabled();expect(q.locator('.kid-pit.recommended')).to_have_count(0);k.child_text(q);q.close()
                print('PASS',w,'adult/kids ranks, all original wins, hide, offline extra evidence, geometry',flush=True)
            assert not a.errors,a.errors;assert not k.errors,k.errors;b.close()
    finally:
        a.close();k.close();(OUT.parent/'browser_measure.json').write_text(json.dumps(measure,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':run()
