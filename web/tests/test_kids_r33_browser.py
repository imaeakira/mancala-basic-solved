"""R33. Exercise real turns and hold one comparison result past the UI deadline."""
import json
import sys
from playwright.sync_api import expect, sync_playwright
from adult_r27_support import install_fixture_route, match_select, position_fixture
from kids_r20_support import KidsBrowser, ROOT
from test_adult_r10_browser import AdultHarness
from test_adult_visual_browser import launch
from hint_r33b_support import wait_ranks, WATCHDOG_MS
from test_kids_r20_teacher_browser import patch_table
from test_kids_r21_browser import ready, ring
from test_kids_r29_browser import click, toggle
from test_win_hint_r1n_browser import FIX, adult_ranks

OUT = ROOT/'evidence/r33'
SIZES = [(320,568),(360,800),(375,812),(390,844),(412,839),(1366,900)]
BRIDGE = '--bridge' in sys.argv
# First hole, then Mame's first hole (the harness fixes Math.random at zero).
NEXT = [0,2,1,1,1,1,0,2,1,1,1,1]
# Measure actual SVGs, not just their outer wrappers. Shop art is made with CSS.
GEOMETRY = """cards => cards.map(c=>{
 const rect=e=>e.getBoundingClientRect(), mid=r=>(r.top+r.bottom)/2;
 const art=c.firstElementChild, box=rect(art), label=rect(c.lastElementChild), card=rect(c);
 const figures=[...art.querySelectorAll('svg,.set-swatch')].map(rect);
 const column=getComputedStyle(c).flexDirection==='column';
 return {title:c.querySelector('strong').textContent,
         card:[card.x,card.y,card.width,card.height], label:[label.top,label.height],
         groupDy:(column?(box.top+label.bottom)/2:mid(box))-mid(card),
         dy:figures.map(r=>mid(r)-mid(box))};
})"""


def home_measure(p):
    p.evaluate('()=>document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))')
    rows=p.locator('.home-card').evaluate_all(GEOMETRY)
    assert len(rows)==8 and all(r['dy'] for r in rows),rows
    assert all(abs(r['groupDy'])<0.1 for r in rows),rows
    for row in rows:
        if row['title']=='なかま・ずかん':
            assert len(row['dy'])==2
        assert all(abs(d)<0.1 for d in row['dy']),row
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    return rows


def parent(p, met, photo):
    p.locator('#parent').click()
    help_box=p.locator('.parent-help')
    name='もりの せんせい' if met else 'かくれた ともだち'
    expect(help_box.locator('dt').filter(has_text=name)).to_have_count(1)
    expect(help_box.locator('.parent-hints li').filter(has=p.locator('.purple'))).to_contain_text(
        '負けそうな時に粘る手。相手の勝てる手を少なくする目安で、勝ちを保証しません。'+name+'との対局では紫を表示しません。')
    expect(help_box).to_contain_text(name+'に4個ずつで勝つ')
    expect(help_box).not_to_contain_text('かくれた ともだち' if met else 'せんせい')
    expect(help_box).not_to_contain_text('隠れた相手')
    assert max(map(len,help_box.locator('p,li,dd').all_inner_texts()))<=150
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if photo:
        section=help_box.locator('.parent-box').filter(has=p.locator('.parent-hints'))
        section.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
        shot(p,'parent_after' if met else 'parent_before')


def shot(p,name,full=False):
    p.screenshot(path=str(OUT/'screens'/f'{name}.png'),full_page=full,animations='disabled')


def hold_one(p,h):
    patch_table(p,h,"""const read=target.hintValue;let first=true;
    window.__reads=0;
    target.hintValue=async function(...args){
      window.__reads++;
      const value=await read.apply(this,args);
      if(first){
        first=false;
        setTimeout(()=>window.__pastDeadline=true,430);
        await new Promise(resolve=>{window.__finishRead=resolve});
      }
      return value;
    };""")


def release(p):
    p.wait_for_function("()=>typeof window.__finishRead==='function' && !!window.__pastDeadline",timeout=WATCHDOG_MS)
    count=p.evaluate('window.__reads')
    p.evaluate('()=>{window.__finishRead()}')
    p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    assert p.evaluate('window.__reads')==count
    return count


def holes(p,kind):
    return p.locator('.kid-pit.'+kind).evaluate_all('xs=>xs.map(e=>+e.dataset.slot)')


def manual(p):
    p.locator('.home-card.primary').click()
    ready(p)
    toggle(p,False)
    p.locator('.kid-pit[data-slot="0"]').click()
    ready(p)
    assert not holes(p,'marked')
    click(p,'ヒント')
    wait_ranks(p,'kids')
    assert holes(p,'marked')==[1,4] and holes(p,'recommended')==[4]
    return ring(p),holes(p,'recommended')


def auto(p,h,reference,w):
    h.home(p)
    p.locator('.home-card.primary').click()
    ready(p)
    toggle(p,False).click()
    wait_ranks(p,'kids')
    assert holes(p,'recommended')==[0]
    hold_one(p,h)
    p.locator('.kid-pit[data-slot="0"]').click()
    ready(p)
    toggle(p,True)
    expect(p.locator('.kid-pit.marked')).to_have_count(2,timeout=WATCHDOG_MS)
    board=ring(p)
    assert board[:6]+board[7:13]==NEXT and board==reference[0]
    assert holes(p,'marked')==[1,4] and not holes(p,'recommended')
    expect(p.get_by_role('button',name='ヒント',exact=True)).to_be_enabled(timeout=WATCHDOG_MS)
    n=release(p)
    wait_ranks(p,'kids')
    assert holes(p,'recommended')==reference[1]
    star=p.locator('.kid-pit.recommended')
    assert 'おすすめ' in star.get_attribute('aria-label')
    assert '★' in star.locator('.pit-number').evaluate("e=>getComputedStyle(e,'::after').content")
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if w==390:
        shot(p,'always_star_390')
    click(p,'ヒント')
    assert holes(p,'recommended')==reference[1] and p.evaluate('window.__reads')==n


def stale(b,h,action):
    p=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce')
    h.boot(p)
    hold_one(p,h)
    p.locator('.home-card.primary').click()
    ready(p)
    toggle(p,False).click()
    expect(p.locator('.kid-pit.marked')).to_have_count(2,timeout=WATCHDOG_MS)
    p.wait_for_function('()=>!!window.__pastDeadline',timeout=WATCHDOG_MS)
    if action=='off':
        toggle(p,True).click()
    elif action=='move':
        p.locator('.kid-pit[data-slot="0"]').click()
        ready(p)
        wait_ranks(p,'kids')
    elif action=='home':
        h.home(p)
    else:
        click(p,'ヒント')
        wait_ranks(p,'kids')
    n=release(p)
    assert holes(p,'recommended')=={'off':[],'home':[],'move':[4],'retry':[0]}[action]
    if action=='off':
        expect(p.locator('.hint-note')).to_be_empty()
        assert not holes(p,'marked')
        toggle(p,False).click()
        wait_ranks(p,'kids')
        assert holes(p,'recommended')==[0] and p.evaluate('window.__reads')==n
    p.close()


def adult(p,h,hide=False):
    install_fixture_route(p)
    h.boot(p)
    f=FIX['one_start']
    position_fixture(p,dict(version=1,rules='mancala-basic-48',start=f['board'],initialTurn=0,human=0,moves=[]))
    hold_one(p,h)
    match_select(p,'ヒント表示','always')
    expect(p.locator('.game-stage .pit.win')).to_have_count(2,timeout=WATCHDOG_MS)
    expect(p.locator('.match-hints [data-hint-rank]')).to_have_count(0)
    if hide:
        match_select(p,'ヒント表示','off')
        release(p)
        expect(p.locator('.match-hints')).to_be_empty()
    else:
        release(p)
        adult_ranks(p,f)
        match_select(p,'ヒント表示','off')
    expect(p.locator('.game-stage .pit.win')).to_have_count(0)


def run():
    (OUT/'screens').mkdir(parents=True,exist_ok=True)
    k=KidsBrowser(BRIDGE)
    a=AdultHarness(BRIDGE)
    measurements={}
    try:
        with sync_playwright() as pw:
            b=launch(pw)
            for w,height in SIZES:
                options=dict(viewport={'width':w,'height':height},has_touch=w<=620,reduced_motion='reduce')
                for met in [False,True]:
                    p=b.new_page(**options)
                    k.boot(p,stored=dict(sound=False,speed='instant',speedVersion=2,teacherMet=met))
                    measurements[f'{w}_{met}']=home_measure(p)
                    if not met and w in (360,390):
                        shot(p,f'home_{w}',True)
                    parent(p,met,w==390)
                    if not met:
                        k.home(p)
                        reference=manual(p)
                        auto(p,k,reference,w)
                        k.child_text(p)
                    p.close()
                p=b.new_page(**options)
                adult(p,a)
                p.close()
                print('PASS',w,'all 8 drawings, parent before/after, manual and automatic, adult always',flush=True)
            p=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce')
            adult(p,a,hide=True)
            p.close()
            print('PASS adult hidden during delayed ranking',flush=True)
            for action in ['off','move','home','retry']:
                stale(b,k,action)
                print('PASS delayed result after',action,flush=True)
            b.close()
        assert not k.errors and not a.errors,(k.errors,a.errors)
        (OUT/'home.json').write_text(json.dumps(measurements,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    finally:
        k.close()
        a.close()


if __name__=='__main__':
    run()
