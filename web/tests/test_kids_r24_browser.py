"""R24 real UI, same post-answer contract for three learning activities.
Use --bridge where native localhost navigation is blocked.
"""
from kids_visual_support import visual_check, visual_expect
import json
import os
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT
from test_kids_r21_browser import setup, finish
from webdata import Reader
from model import sow

OUT=ROOT/'evidence/r24/screens'
PUZZLES=json.loads((ROOT/'site/content/kids-puzzles.json').read_text(encoding='utf-8'))['puzzles']
TIPS=json.loads((ROOT/'site/content/kids-tips.json').read_text(encoding='utf-8'))['cards']
READER=Reader(ROOT/'site/data')
BASE={'teacherMet':False,'sound':False,'speed':'instant','speedVersion':2}
TIP_IDS=list(TIPS)


def click(p,label,exact=True):
    p.get_by_role('button',name=label,exact=exact).click()


def screen(p,name):
    expect(p.locator('#kids')).to_have_attribute('data-screen',name)


def shot(p,label,name,target=None):
    OUT.mkdir(parents=True,exist_ok=True)
    if target:
        # Ensure the requested object is actually in the viewport.
        p.locator(target).first.evaluate('e=>e.scrollIntoView({block:"center"})')
    else:
        p.evaluate('scrollTo(0,0)')
    p.screenshot(path=str(OUT/f'{label}_{name}.png'),animations='disabled')


def practice(p,h,title):
    h.home(p);click(p,'れんしゅう',False);click(p,title,False)


def assert_primary(p,label):
    primary=p.locator('.actions-row .primary-action')
    expect(primary).to_have_count(1);expect(primary).to_have_text(label);expect(primary).to_be_enabled()
    expect(p.get_by_role('button',name=label,exact=True)).to_have_count(1)
    assert not p.locator('.actions-row .primary-action:disabled').count()
    return primary


def landing(p):
    ring=list(map(int,p.locator('.kid-pit .count').all_text_contents()))
    source=int(p.locator('.kid-pit.source').get_attribute('data-slot'))
    return sow(tuple(ring[:6]+ring[7:13]),source)[2]


def answer(p,slot,correct):
    p.locator(f'[data-slot="{slot}"]').click()
    expect(p.locator('.game-message')).to_contain_text('せいかい' if correct else 'おしい')


def quiz_slots(i):
    acts=READER.actions(tuple(PUZZLES[i]['board']))
    return next(a['hole']-1 for a in acts if a['value']==1),next((a['hole']-1 for a in acts if a['value']==0),None)


def tip_slots(i):
    q=TIPS['start4'][i]
    return q['wins'][0],next((j for j,n in enumerate(q['board'][:6]) if n and j not in q['wins']),None)


def run():
    h=KidsBrowser('--bridge' in sys.argv)
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,height in [(390,844),(1366,657)]:
                label=f'{w}x{height}';p=b.new_page(viewport={'width':w,'height':height},reduced_motion='reduce');h.boot(p,stored=BASE)
                setup(p,h,2,1);finish(p,True)
                notice=p.locator('.teacher-unlocked');expect(notice).to_contain_text('あたらしい ともだちに あえた！');expect(notice).to_contain_text('もりの せんせい')
                art=notice.locator('svg[data-character="book"]');expect(art).to_be_visible()
                def read_art():
                    r=art.bounding_box();assert r and r['width']>=56 and r['height']>=56,r
                    assert r['x']<notice.locator('strong').bounding_box()['x']
                visual_check(p,read_art);shot(p,label,'teacher_unlock','.teacher-unlocked')
                # Apply exactly the same primary-button and duplicate-label contract to all three.
                for kind in ['quiz','count','tip']:
                    if kind=='quiz':
                        practice(p,h,'かてる て クイズ');screen(p,'quiz-list');first=next(i for i in range(39) if PUZZLES[i]['level']==1 and quiz_slots(i)[1] is not None);last=max(i for i,q in enumerate(PUZZLES) if q['level']==1)
                        openq=lambda i:p.locator(f'[data-puzzle-index="{i}"]').click(); list_name='もんだいの いちらん';getslots=quiz_slots;question_screen='puzzle';end='もんだいの いちらん';
                    elif kind=='count':
                        practice(p,h,'さいごは どこ？');screen(p,'count-list');expect(p.locator('[data-count-question]')).to_have_count(24);shot(p,label,'count_list');first=0;last=23
                        openq=lambda i:p.locator(f'[data-count-question="{i}"]').click();list_name='もんだいの いちらん';getslots=lambda i:(landing(p),(landing(p)+1)%14);question_screen='count-practice';end='れんしゅうへ もどる'
                    else:
                        practice(p,h,'こつ カード');screen(p,'tips');first=next(i for i in range(7) if tip_slots(i)[1] is not None);last=7
                        openq=lambda i:p.locator(f'[data-tip-question="start4:{i}"]').click();list_name='こつの いちらん';getslots=tip_slots;question_screen='tip';end='こつの いちらん'
                    openq(first);screen(p,question_screen);expect(p.locator('.kid-board')).to_be_visible();expect(p.get_by_role('button',name='つぎの もんだい',exact=True)).to_be_enabled();expect(p.get_by_role('button',name='まえの もんだい',exact=True)).to_have_count(1)
                    if kind=='count':
                        expect(p.locator('[data-count-question]')).to_have_count(0);shot(p,label,'count_before')
                    good,bad=getslots(first);answer(p,bad,False);assert_primary(p,'やりなおす');click(p,'やりなおす');expect(p.locator('.kid-board')).to_be_visible();good,_=getslots(first);answer(p,good,True);assert_primary(p,'つぎの もんだい');shot(p,label,kind+'_correct','.actions-row .primary-action')
                    if kind=='quiz':
                        continuation=p.get_by_role('button',name='この ての さきを みる',exact=True);expect(continuation).to_be_enabled();assert not continuation.evaluate("e=>e.classList.contains('primary-action')");visual_expect(p, lambda: continuation.bounding_box()['height']<p.locator('.actions-row .primary-action').bounding_box()['height']);click(p,'この ての さきを みる');screen(p,'quiz-continuation');expect(p.locator('.kid-board')).to_be_visible();click(p,'もんだいへ もどる');expect(p.locator('.kid-board')).to_be_visible();answer(p,good,True);assert_primary(p,'つぎの もんだい')
                    if kind=='count':
                        expect(p.locator('.player').last.locator('.mascot')).to_have_attribute('data-mood','joy');expect(p.locator('.celebration .confetti')).to_have_count(18)
                    click(p,'つぎの もんだい');expect(p.locator('.kid-board')).to_be_visible()
                    if kind=='tip':expect(p.locator('.review-info .lesson-copy').first).to_contain_text(f'{first+2}もんめ')
                    else:
                        # Quiz numbers are per difficulty, not necessarily absolute indexes.
                        number=first+2 if kind=='count' else sum(q['level']==1 for q in PUZZLES[:first+2]);expect(p.locator('h1')).to_contain_text(f'{number}もんめ')
                    click(p,list_name)
                    if kind=='count':expect(p.locator(f'[data-count-question="{first}"]')).to_have_attribute('data-solved','true')
                    openq(last);expect(p.locator('.kid-board')).to_be_visible();good,_=getslots(last);answer(p,good,True);assert_primary(p,end);shot(p,label,kind+'_last','.actions-row .primary-action')
                    if kind=='count':
                        after=h.saved(p);click(p,list_name);expect(p.locator('[data-count-question="23"]')).to_have_attribute('data-solved','true');openq(last);expect(p.locator('.kid-board')).to_be_visible();answer(p,landing(p),True);assert h.saved(p)==after
                    if kind=='tip':
                        # Complete the remaining questions, including out of order. No early sticker.
                        assert 'tip48:start4' not in h.saved(p)['badges'];click(p,end)
                        remaining=[i for i in range(8) if i not in h.saved(p)['tipProgress']['start4']]
                        for j,i in enumerate(remaining):
                            openq(i);expect(p.locator('.kid-board')).to_be_visible();answer(p,tip_slots(i)[0],True)
                            if j==len(remaining)-1:
                                assert_primary(p,'シールちょうへ');expect(p.locator('.sticker-reward')).to_contain_text('シールを もらった！');shot(p,label,'tip_sticker','.sticker-reward');click(p,'シールちょうへ');screen(p,'stickers')
                            else:click(p,list_name)
                        assert 'tip48:start4' in h.saved(p)['badges']
                    h.balances(p);print('PASS',label,kind,'same primary policy, retry, next, final, reward',flush=True)
                h.child_text(p);p.close()
                # Test every special paid/gift product for three real persisted records.
                states=[('locked',BASE),('short',{**BASE,'teacherLongWin':True,'badges':['tip48:'+i for i in TIP_IDS]}),('buyable',{**BASE,'teacherLongWin':True,'bonusStars':1000,'badges':['tip48:'+i for i in TIP_IDS]+['puzzle:'+q['id'] for q in PUZZLES[:10]]})]
                for state,record in states:
                    p=b.new_page(viewport={'width':w,'height':height},reduced_motion='reduce');h.boot(p,stored=record);click(p,'ショップ',False);screen(p,'shop')
                    if state=='locked':assert 'せんせい' not in p.locator('#kids').inner_text();assert not p.locator('svg[data-character="book"]').count()
                    for item in ['royal','auroraCandy','nightCandy','cosmos','galaxy','crownFood']:
                        card=p.locator(f'[data-shop-item="{item}"]');buy=card.locator('.shop-buy');price=int(card.get_attribute('data-price'));text=card.inner_text();condition=card.locator('.shop-condition')
                        if state=='locked':
                            expect(condition).to_contain_text('（まだ）');assert f'★ {price}こで かえるよ' in text and 'ひつようだよ' in text;expect(buy).to_be_disabled()
                        elif state=='short':
                            expect(condition).to_contain_text('クリア！');available=int(p.locator('#spendable-stars').inner_text().split()[-1]);assert f'あと ★ {price-available}こで かえるよ' in text;expect(buy).to_be_disabled()
                        else:
                            expect(condition).to_contain_text('クリア！');assert f'★ {price}こで かえるよ' in text;expect(buy).to_be_enabled()
                    if state!='buyable':
                        for item in ['royal','galaxy']:shot(p,label,f'shop_{state}_{item}',f'[data-shop-item="{item}"]')
                    else:
                        p.locator('[data-buy=royal]').click();expect(p.locator('[data-buy=royal]')).to_have_text('もっている');assert 'royal' in h.saved(p)['owned']
                    for item in ['acorn','dusk','cocoa']:
                        card=p.locator(f'[data-shop-item="{item}"]');expect(card.locator('.shop-buy')).to_be_disabled();assert ('★は いらないよ' in card.inner_text() or 'なかまに なったよ' in card.inner_text())
                    h.balances(p);h.child_text(p);p.close()
                print('PASS',label,'teacher art, all six special purchases, three gifts, hidden teacher, real purchase',flush=True)
            assert not h.errors,h.errors;b.close()
    finally:h.close()


if __name__=='__main__':run()
