"""R23: real UI at 390x844 and 1366x657; real local table and controlled delay.
Use --bridge only in an environment that blocks native localhost navigation.
"""
import json
import os
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT
from test_kids_r20_teacher_browser import patch_table
from test_kids_r22_browser import shop_order, KINDS
from webdata import Reader
from model import sow

OUT=ROOT/'evidence/r23/screens'
TIPS=json.loads((ROOT/'site/content/kids-tips.json').read_text(encoding='utf-8'))['cards']
READER=Reader(ROOT/'site/data')
STORED={'sound':False,'speed':'instant','speedVersion':2,'teacherMet':True}

def click(p,name,exact=True):
    p.get_by_role('button',name=name,exact=exact).click()

def screen(p,name):
    expect(p.locator('#kids')).to_have_attribute('data-screen',name)

def shot(p,label,name,full=False,target=None,motion=False):
    OUT.mkdir(parents=True,exist_ok=True)
    if target:
        p.locator(target).first.scroll_into_view_if_needed()
    else:p.evaluate('scrollTo(0,0)')
    p.screenshot(path=str(OUT/f'{label}_{name}.png'),full_page=full,animations='allow' if motion else 'disabled')

def setup(p,h,level=3,n=1,side='first',challenge=False,start=False):
    h.home(p);click(p,'ヒントなしで ちょうせん' if challenge else 'じぶんで えらぶ',False)
    p.locator(f'[data-opponent="{level}"]').click();p.locator(f'[data-size="{n}"]').click();p.locator(f'[data-start-side="{side}"]').click()
    if start:click(p,'はじめる！');screen(p,'game')

def practice(p,h,name):
    h.home(p);click(p,'れんしゅう',False);click(p,name,False)

def book(p,h):
    h.home(p);click(p,'シールちょう',False);screen(p,'stickers')

def ready(p):
    expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=30000)

def target(p):
    ring=list(map(int,p.locator('.kid-pit .count').all_text_contents()))
    source=int(p.locator('.kid-pit.source').get_attribute('data-slot'))
    return sow(tuple(ring[:6]+ring[7:13]),source)[2]

def position(p,kind):
    expect(p.locator('.position-line')).to_have_attribute('data-outcome',kind,timeout=15000)
    expect(p.locator('.position-line')).to_be_visible()

def run():
    h=KidsBrowser('--bridge' in sys.argv)
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,height,label in [(390,844,'phone390'),(1366,657,'pc1366')]:
                p=b.new_page(viewport={'width':w,'height':height},reduced_motion='no-preference');h.boot(p,stored=STORED)
                # Random hides only teacher, all n and both types; other rewards match both chosen sides.
                for challenge in [False,True]:
                    setup(p,h,challenge=challenge)
                    for n in [1,2,3,4]:
                        p.locator(f'[data-size="{n}"]').click()
                        p.locator('[data-start-side="first"]').click();expected=p.locator('.choice-reward').all_text_contents()[:3];assert all(expected)
                        p.locator('[data-start-side="second"]').click();assert p.locator('.choice-reward').all_text_contents()[:3]==expected
                        p.locator('[data-start-side="random"]').click();assert p.locator('.choice-reward').all_text_contents()==expected+['']
                        expect(p.locator('[data-opponent="3"] .choice-reward')).to_be_hidden()
                        if n==2:shot(p,label,'random_challenge' if challenge else 'random_normal',True)
                # Gate a real Table.actions to hold teacher/position. Never fabricate values for these checks.
                patch_table(p,h,'''const orig=target.actions;window.__hold=false;window.__delay=0;window.__seenThinking=false;
                    new MutationObserver(()=>{if(document.querySelector('.opponent-thinking'))window.__seenThinking=true}).observe(document.body,{subtree:true,attributes:true,childList:true});
                    target.actions=async function(...args){if(window.__hold)await new Promise(r=>{(window.__waiting??=[]).push(r)});if(window.__delay)await new Promise(r=>setTimeout(r,window.__delay));return orig.apply(this,args)};''')
                setup(p,h,side='second');p.evaluate('window.__delay=900');click(p,'はじめる！')
                expect(p.locator('.opponent-thinking .turn-chip')).to_have_text('かんがえているよ…',timeout=10000);shot(p,label,'teacher_thinking');ready(p);expect(p.locator('.opponent-thinking')).to_have_count(0)
                setup(p,h,side='second');p.evaluate('window.__delay=0;window.__seenThinking=false');click(p,'はじめる！');ready(p);assert not p.evaluate('window.__seenThinking'),'fast teacher should not flicker'
                setup(p,h,side='first');p.evaluate('window.__hold=true;window.__waiting=[]');click(p,'はじめる！');ready(p);p.wait_for_function('window.__waiting.length>=1');position(p,'win');expect(p.locator('.position-line')).to_have_text('いい てを つづければ かてるよ！');shot(p,label,'position_win',target='.position-line');p.locator('[data-slot="5"]').click();ready(p);expect(p.locator('.position-line')).to_have_attribute('data-outcome','pending')
                # Hint causes same-board show() before the analysis finishes.
                click(p,'ヒント');expect(p.locator('.position-line')).to_have_attribute('data-outcome','pending');expect(p.locator('.position-line')).to_have_text('いまの ようす：しらべているよ…',timeout=4000)
                assert 'わからない' not in p.locator('.position-line').inner_text();p.evaluate('window.__hold=false;window.__waiting.splice(0).forEach(r=>r())');position(p,'teacher-loss');expect(p.locator('.position-line')).to_have_text('せんせいに かてない')
                # Real opportunity after a weak opponent gives away its winning shape. The 1-stone game with Math.random=0 is deterministic.
                setup(p,h,level=0,n=1,side='second',start=True)
                for _ in range(35):
                    ready(p);expect(p.locator('.position-line')).not_to_have_attribute('data-outcome','pending',timeout=15000)
                    if 'チャンス！' in p.locator('.position-line').inner_text():break
                    p.locator('.kid-pit.playable').first.click()
                    p.wait_for_function('document.querySelector(".kid-pit.playable")||document.querySelector(".end-actions button")',timeout=20000)
                    if p.get_by_role('button',name='もういっかい！',exact=True).count():break
                else:raise AssertionError('no real chance fixture')
                expect(p.locator('.position-line')).to_contain_text('チャンス！');shot(p,label,'position_chance',target='.position-line')
                h.home(p);click(p,'ショップ',False);screen(p,'shop');assert p.locator('[data-shop-filter]').count()==0
                for kind in ['all',*KINDS]:p.locator(f'[data-shop-kind="{kind}"]').click();shop_order(p,kind)
                p.locator('[data-shop-kind="all"]').click();shot(p,label,'shop_all');shot(p,label,'shop_all_full',True)
                book(p,h);expect(p.locator('.tip-card')).to_have_count(5);expect(p.locator('.tip-card .sticker-art.unearned')).to_have_count(5);shot(p,label,'book_fresh',True)
                for id in TIPS:
                    p.locator(f'.tip-card[data-tip="{id}"]').click();screen(p,'tip');ready(p);expect(p.locator('.review-info .lesson-copy').first).to_contain_text('1もんめ');click(p,'‹ もどる');screen(p,'stickers')
                p.locator('[data-sticker-id="opening1"]').click();screen(p,'opening-practice');click(p,'‹ もどる');screen(p,'stickers')
                p.locator('[data-sticker-id="opening2"]').click();screen(p,'opening-practice');click(p,'‹ もどる');screen(p,'stickers')
                p.locator('[data-sticker-id="lesson"]').click();screen(p,'lesson');click(p,'‹ もどる');screen(p,'stickers')
                practice(p,h,'4こずつの はじめの れんしゅう');p.locator('[data-opening-side="first"]').click();screen(p,'opening-practice');click(p,'‹ もどる');screen(p,'opening-menu')
                practice(p,h,'こつ カード');p.locator('[data-tip="start4"]').click();screen(p,'tip');ready(p);click(p,'‹ もどる');screen(p,'tips')
                # Complete one full card, only then earn its sticker, no different reward policy.
                book(p,h);p.locator('.tip-card[data-tip="start4"]').click();ready(p)
                for i,q in enumerate(TIPS['start4']):
                    p.locator(f'[data-slot="{q["wins"][0]}"]').click();expect(p.locator('.game-message')).to_contain_text('せいかい')
                    if i<7:
                        assert 'tip48:start4' not in h.saved(p)['badges'];click(p,'つぎの もんだい');ready(p)
                click(p,'シールちょうへ');screen(p,'stickers');expect(p.locator('.tip-card.earned')).to_have_count(1);expect(p.locator('.tip-card .sticker-art.unearned')).to_have_count(4);shot(p,label,'book_partial',True)
                # Same-avatar seats have labels, different avatars are untouched.
                for same in [True,False]:
                    setup(p,h,level=0);click(p,'ふたりで あそぶ');p.locator('[data-friend-seat="0"][data-avatar="petal"]').click();p.locator(f'[data-friend-seat="1"][data-avatar="{"petal" if same else "shell"}"]').click();p.locator('[data-size="1"]').click();click(p,'はじめる！')
                    assert p.locator('.seat-mark').all_text_contents()==(['あと','さき'] if same else [])
                    if same:shot(p,label,'same_avatar')
                # Correct feedback uses the actual win effect; wrong feedback keeps retry and last brown cell.
                practice(p,h,'さいごは どこ？');screen(p,'count-list');p.locator('[data-count-question="0"]').click();screen(p,'count-practice');assert 'そだちが さいこうなら' not in p.locator('#kids').inner_text();assert p.get_by_role('button',name='まえの もんだい',exact=True).count()==1;assert p.get_by_role('button',name='つぎの もんだい',exact=True).count()==1;assert p.locator('[data-count-question]').count()==0;shot(p,label,'count_before')
                old=h.saved(p);t=target(p);p.locator(f'[data-slot="{t}"]').click();expect(p.locator('.game-message')).to_contain_text('せいかい');expect(p.locator('.player').last.locator('.mascot')).to_have_attribute('data-mood','joy');expect(p.locator('.celebration .confetti')).to_have_count(18);expect(p.locator('.actions-row .primary-action')).to_have_text('つぎの もんだい');p.wait_for_timeout(350);shot(p,label,'count_correct',target='.game-message',motion=True);click(p,'つぎの もんだい');expect(p.locator('h1')).to_contain_text('2もんめ')
                t=target(p);p.locator(f'[data-slot="{(t+1)%14}"]').click();expect(p.locator('.game-message')).to_contain_text('おしい');expect(p.locator('.actions-row .primary-action')).to_have_text('やりなおす');assert p.get_by_role('button',name='つぎの もんだい',exact=True).count()==0;expect(p.locator(f'[data-slot="{t}"]')).to_have_class(__import__('re').compile('last'));shot(p,label,'count_wrong',target='.game-message');click(p,'やりなおす');expect(p.locator('h1')).to_contain_text('2もんめ')
                click(p,'もんだいの いちらん');p.locator('[data-count-question="23"]').click();t=target(p);p.locator(f'[data-slot="{t}"]').click();expect(p.locator('.game-message')).to_contain_text('せいかい');expect(p.locator('.actions-row .primary-action')).to_have_text('れんしゅうへ もどる');assert not p.locator('#kids button.primary-action:disabled').count();after=h.saved(p);click(p,'もんだいの いちらん');p.locator('[data-count-question="23"]').click();p.locator(f'[data-slot="{t}"]').click();expect(p.locator('.game-message')).to_contain_text('せいかい');assert h.saved(p)==after
                h.home(p);p.locator('#parent').click();expect(p.locator('.parent-help')).not_to_contain_text('45個以上');expect(p.locator('.parent-help')).to_contain_text('20個以下の全局面');h.balances(p);h.child_text(p);p.close()
                print('PASS',label,'random rewards, teacher wait long/short, pending rerender, exact chance and win, shop, all sticker journeys, avatars, counting rewards/effects, parent copy',flush=True)
            # Test the actual supplied early table with a test-only published configuration.
            q=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce')
            if h.bridge:
                old=h.code;h.code=h.code.replace("const EARLY_BASE='';","const EARLY_BASE='./early/';");h.boot(q,stored=STORED);h.code=old
            else:
                h.boot(q,stored=STORED);config=(ROOT/'site/config.mjs').read_text(encoding='utf-8').replace("const EARLY_BASE='';","const EARLY_BASE='./early/';")
                q.route('**/config.mjs',lambda route:route.fulfill(status=200,content_type='text/javascript',body=config));q.reload();screen(q,'home')
            setup(q,h,level=0,n=4,start=True);position(q,'win');q.locator('[data-slot="0"]').click();q.wait_for_function('''()=>(JSON.parse(localStorage.getItem('mancala-kids-r3')||'{}').notes||[]).some(n=>n.hole===0&&n.board.every(x=>x===4))''',timeout=20000);q.close();print('PASS real early-table initial missed winning move recorded',flush=True)
            q=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce');h.boot(q,stored=STORED,offline=True);setup(q,h,level=0,n=3,start=True);position(q,'wait');q.locator('.kid-pit.playable').first.click();ready(q);position(q,'unknown');expect(q.locator('.position-line')).to_have_text('いまの かちまけは わからないよ');expect(q.locator('.active-game')).to_have_attribute('data-analysis-pending','0',timeout=20000);assert not h.saved(q).get('notes',[]);q.close();print('PASS genuine offline unknown, no false note',flush=True)
            assert not h.errors,h.errors;b.close()
    finally:h.close()

if __name__=='__main__':run()
