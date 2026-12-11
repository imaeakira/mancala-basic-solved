"""R26: actual navigation, scoped styling, home geometry and offline hint.
Normal localhost mode is authoritative; --bridge is the existing restricted-host adapter.
"""
from kids_visual_support import visual_check, visual_expect
import json
import os
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT
from test_kids_r20_teacher_browser import patch_table
from test_kids_r21_browser import setup, ready, finish, make_mistake
from test_kids_r24_browser import landing

OUT=ROOT/'evidence/r26/screens'
BASE={'sound':False,'speed':'instant','speedVersion':2,'teacherMet':True,
      'growth':{'petal':50},'food':{'berryFood':2}}

def click(p,label,exact=True):
    p.get_by_role('button',name=label,exact=exact).click()
def screen(p,name):
    expect(p.locator('#kids')).to_have_attribute('data-screen',name)
def back(p,name):
    click(p,'‹ もどる');screen(p,name)
def shot(p,label,name,selector=None):
    OUT.mkdir(parents=True,exist_ok=True)
    if selector:p.locator(selector).first.evaluate('e=>e.scrollIntoView({block:"center"})')
    p.screenshot(path=str(OUT/f'{label}_{name}.png'),animations='disabled')
def collection(p,h):
    h.home(p);click(p,'なかま・ずかん',False);screen(p,'collection')
def practice(p,h,label):
    h.home(p);click(p,'れんしゅう',False);click(p,label,False)
def book(p,h):
    h.home(p);click(p,'シールちょう',False);screen(p,'stickers')
def outline(p,selector):
    return p.locator(selector).first.evaluate('e=>{const s=getComputedStyle(e);return [s.outlineStyle,parseFloat(s.outlineWidth),s.outlineColor,s.outlineOffset]}')
def geometry(p):
    return p.evaluate('''()=>{const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom}};const card=e=>{const r=rect(e),a=rect(e.firstElementChild),t=rect(e.lastElementChild);return {card:r,art:a,text:t,left:Math.min(a.x,t.x)-r.x,right:r.right-Math.max(a.right,t.right),direction:getComputedStyle(e).flexDirection,align:getComputedStyle(e).textAlign}};return {main:[...document.querySelectorAll('.home-options .home-card')].map(card),extra:[...document.querySelectorAll('.home-extras .home-card')].map(card),extraColumns:getComputedStyle(document.querySelector('.home-extras')).gridTemplateColumns}}''')

def extra_routes(b,h):
    p=b.new_page(viewport={'width':1366,'height':657},reduced_motion='reduce');h.boot(p,stored=BASE)
    # Collection-origin opponent selection remains correct after a completed round.
    collection(p,h);p.locator('[data-companion="acorn"] button').click();screen(p,'setup');p.locator('[data-opponent="0"]').click();p.locator('[data-size="1"]').click();p.locator('[data-start-side="first"]').click();click(p,'はじめる！');finish(p,True);p.locator('.next-opponent').click();screen(p,'setup');back(p,'collection')
    # Review entries are still available on return from both new-match routes.
    setup(p,h,3,1);make_mistake(p);finish(p,False);click(p,'ふりかえり');screen(p,'review');expect(p.get_by_role('button',name='ここから やってみる！')).to_be_visible(timeout=20000);click(p,'ここから やってみる！');ready(p);back(p,'review');click(p,'もう1かい はじめから');ready(p);back(p,'review')
    # A completed opening exercise opens a full match, whose back returns to that exercise.
    practice(p,h,'4こずつの はじめの れんしゅう');p.locator('[data-opening-side="first"]').click()
    for _ in range(5):
        if p.locator('[data-reply]').count():p.locator('[data-reply]').first.click()
        else:click(p,'ヒント');p.locator('.kid-pit.marked').first.click()
    click(p,'ここから あそぶ！');screen(p,'game');back(p,'opening-practice');back(p,'opening-menu');back(p,'practice')
    # From a card-completion reward, the sticker book returns to that question.
    practice(p,h,'こつ カード');tips=json.loads((ROOT/'site/content/kids-tips.json').read_text(encoding='utf-8'))['cards']['start4'];p.locator('[data-tip="start4"]').click()
    for i,q in enumerate(tips):
        ready(p);p.locator(f'[data-slot="{q["wins"][0]}"]').click();expect(p.locator('.game-message')).to_contain_text('せいかい')
        if i+1<len(tips):click(p,'つぎの もんだい')
    old=h.saved(p);click(p,'シールちょうへ');screen(p,'stickers');back(p,'tip');ready(p);p.locator(f'[data-slot="{tips[-1]["wins"][0]}"]').click();expect(p.locator('.game-message')).to_contain_text('せいかい');assert h.saved(p)==old;back(p,'tips');back(p,'practice');p.close();print('PASS extra routes: next opponent, review replay and restart, opening continuation, reward sticker book',flush=True)

def run():
    h=KidsBrowser('--bridge' in sys.argv)
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            if '--extra-only' in sys.argv:
                extra_routes(b,h);b.close();assert not h.errors,h.errors;return
            for w,height in [(320,568),(412,839),(1366,657)]:
                label=f'{w}x{height}';p=b.new_page(viewport={'width':w,'height':height},has_touch=w<500,reduced_motion='reduce');h.boot(p,stored=BASE)
                # The home origin survives appearance changes. The collection
                # origin survives choosing a new avatar, feeding and redrawing.
                p.locator('.home-self').click();screen(p,'friendship');shot(p,label,'friendship_home');p.locator('[data-appearance-stage="2"]').click();screen(p,'friendship');assert h.saved(p)['appearance']['petal']==2;back(p,'home');shot(p,label,'friendship_back_home')
                collection(p,h);click(p,'なかよし・そだてる');screen(p,'friendship');p.locator('[data-appearance-stage="3"]').click();back(p,'collection')
                p.locator('[data-companion="shell"] button').click();screen(p,'friendship');click(p,'この すがたに する');assert h.saved(p)['avatar']=='shell';back(p,'collection');p.locator('[data-companion="shell"] button').click();click(p,'たべさせる');screen(p,'feed');p.locator('[data-feed="berryFood"]').click();assert h.saved(p)['food']['berryFood']==1;back(p,'friendship');back(p,'collection')
                h.home(p);p.locator('.home-self').click();click(p,'たべさせる');p.locator('[data-feed="berryFood"]').click();back(p,'friendship');back(p,'home')
                # Three achievement routes, including a submenu redraw/filter.
                collection(p,h);p.locator('[data-companion="dusk"] button').click();screen(p,'tips');p.locator('[data-tip-question="start4:0"]').click();screen(p,'tip');back(p,'tips');back(p,'collection')
                p.locator('[data-companion="cocoa"] button').click();screen(p,'quiz-list');p.locator('[data-quiz-level="2"]').click();p.locator('[data-quiz-filter]').click();p.locator('[data-puzzle-index]').first.click();screen(p,'puzzle');back(p,'quiz-list');expect(p.locator('[data-quiz-level="2"]')).to_have_attribute('aria-pressed','true');expect(p.locator('[data-quiz-filter]')).to_have_attribute('aria-pressed','true');back(p,'collection')
                p.locator('[data-companion="acorn"] button').click();screen(p,'setup');back(p,'collection')
                # Existing entry routes are also protected.
                click(p,'きせかえへ');screen(p,'dress');back(p,'collection');p.locator('.collection-actions').get_by_role('button',name='ショップへ').click();screen(p,'shop');back(p,'collection');p.locator('[data-companion="lagoon"] button').click();screen(p,'shop');expect(p.locator('[data-shop-kind="companion"]')).to_have_attribute('aria-pressed','true');back(p,'collection')
                practice(p,h,'こつ カード');screen(p,'tips');p.locator('[data-tip="start4"]').click();screen(p,'tip');back(p,'tips');back(p,'practice')
                book(p,h);p.locator('.tip-card[data-tip="start4"]').click();screen(p,'tip');click(p,'こつの いちらん');screen(p,'tips');back(p,'tip');back(p,'stickers');p.locator('[data-sticker-id="puzzle"]').click();screen(p,'quiz-list');back(p,'stickers');p.locator('[data-sticker-id="opening1"]').click();screen(p,'opening-practice');back(p,'stickers');p.locator('[data-sticker-id="friend0"]').click();screen(p,'setup');back(p,'stickers')
                # Shop opened from feeding returns to the same feeding context.
                h.home(p);p.locator('.home-self').click();click(p,'たべさせる');click(p,'ショップへ');screen(p,'shop');back(p,'feed');back(p,'friendship');back(p,'home')
                h.home(p);click(p,'ショップ',False);p.locator('[data-shop-kind="food"]').click();p.get_by_role('button',name='たべさせる',exact=True).first.click();screen(p,'feed');back(p,'shop');expect(p.locator('[data-shop-kind="food"]')).to_have_attribute('aria-pressed','true');click(p,'きせかえへ');screen(p,'dress');back(p,'shop');back(p,'home')
                # Navigation from the empty notebook and the single/two-player switch.
                practice(p,h,'みなおし ノート');click(p,'あそぶ');screen(p,'game');back(p,'notebook');back(p,'practice');h.home(p);click(p,'じぶんで えらぶ',False);click(p,'ふたりで あそぶ');screen(p,'setup');back(p,'setup');click(p,'ふたりで あそぶ');click(p,'ひとりで あそぶ');back(p,'home')
                # Last tutorial step links open setup or quiz, and return to the tutorial.
                practice(p,h,'あそびかた');
                for j,slot in enumerate([1,4,0,5]):
                    p.locator(f'[data-slot="{slot}"]').click();expect(p.locator('.game-message')).not_to_contain_text('まめと いっしょに');
                    if j<3:click(p,'つぎへ')
                click(p,'あそぶ！');screen(p,'setup');back(p,'lesson');p.locator('[data-slot="5"]').click();click(p,'クイズへ');screen(p,'quiz-list');back(p,'lesson');back(p,'practice')
                print('PASS navigation',label,flush=True)
                # Count answer board gets a thick blue source ring; the landing
                # remains the existing brown outline and no target geometry changes.
                practice(p,h,'さいごは どこ？');p.locator('[data-count-question="0"]').click();screen(p,'count-practice');source=p.locator('.kid-pit.source');expect(source).to_have_count(1);expect(source).to_have_css('outline-style','solid');expect(source).to_have_css('outline-width','4px');target=landing(p);src=int(source.get_attribute('data-slot'));assert src!=target;shot(p,label,'count_before','.kid-pit.source');p.locator(f'[data-slot="{target}"]').click();expect(p.locator('.game-message')).to_contain_text('せいかい');expect(source).to_have_css('outline-style','solid');expect(source).to_have_css('outline-width','4px');expect(p.locator('.kid-pit.last')).to_have_css('outline-style','solid');expect(p.locator('.kid-pit.last')).to_have_css('outline-width','3px');visual_expect(p, lambda: outline(p,'.kid-pit.last')[2]!=outline(p,'.kid-pit.source')[2]);shot(p,label,'count_right');shot(p,label,'count_right_board','.kid-board');click(p,'もんだいの いちらん');p.locator('[data-count-question="0"]').click();p.locator(f'[data-slot="{(target+1)%14}"]').click();expect(p.locator('.game-message')).to_contain_text('おしい');expect(source).to_have_css('outline-style','solid');expect(source).to_have_css('outline-width','4px');shot(p,label,'count_wrong');shot(p,label,'count_wrong_board','.kid-board')
                # In a normal match, the source remains a 2px dashed ring.
                # 12/11：押した直後の1回の読み取りは、見た目が変わりきる前を読むことがある（こちらの Windows の Chrome で幅1366だけ落ちた）→ to_have_css で待って比べる。
                setup(p,h,0,1);ready(p);p.locator('[data-slot="5"]').click();ready(p);expect(p.locator('.kid-pit.source')).to_have_count(1);game_source=p.locator('.kid-pit.source');[expect(game_source).to_have_css(k,v) for k,v in (('outline-style','dashed'),('outline-width','2px'),('outline-color','rgb(78, 129, 176)'),('outline-offset','1px'))];shot(p,label,'game_source','.kid-board')
                # 3-stone opening avoids the certified 2-stone excerpt. 4-stone
                # opening has an extra-turn move and neither finish nor unsafe.
                patch_table(p,h,'''target.actions=async()=>[];target.lookup=async()=>({value:null});''')
                setup(p,h,0,4);ready(p);click(p,'ヒント');expect(p.locator('.hint-note')).to_contain_text('ゴールまで いくつ？');expect(p.locator('.hint-note')).not_to_contain_text('いつも かてる わけでは');assert p.locator('.kid-pit.marked').count()==0;shot(p,label,'offline_hint','.hint-note');h.child_text(p);p.close()
                print('PASS count source/landing, live source and offline hint',label,flush=True)
            p=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce');h.boot(p,stored=BASE);rows=[]
            if '--extra-only' in sys.argv:
                extra_routes(b,h);b.close();assert not h.errors,h.errors;return
            for w,height in [(320,568),(390,844),(600,900),(601,900),(680,900),(760,900),(900,900),(1099,900),(1100,900),(1366,657),(750,342)]:
                p.set_viewport_size({'width':w,'height':height});h.home(p)
                def visual_read():
                    g=geometry(p);assert len(g['main'])==len(g['extra'])==4
                    if 601<=w<=1099:
                        for card in g['main']+g['extra']:assert abs(card['left']-card['right'])<=3,(w,card)
                        a=g['extra'];assert len({round(x['card']['x']) for x in a})==2 and len({round(x['card']['y']) for x in a})==2,(w,a)
                    elif w<=600 and height>520:
                        for card in g['main']+g['extra']:assert card['direction']=='column' and abs(card['left']-card['right'])<=3,(w,card)
                    elif w>=1100:
                        assert all(x['direction']=='row' for x in g['main']);assert all(x['direction']=='column' for x in g['extra'])
                    assert all(x['card']['bottom']<=height+1 for x in g['main']),(w,height,g['main'])
                    return g
                g = visual_check(p, visual_read)
                rows.append({'size':[w,height],**g})
                if w in [390,760,900,1366]:
                    shot(p,f'{w}x{height}','home');shot(p,f'{w}x{height}','home_extras','.home-extras')
                print('PASS home',w,height,'max group imbalance',max(abs(x['left']-x['right']) for x in g['main']+g['extra']),flush=True)
            (OUT.parent/'home_geometry.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8');p.close();extra_routes(b,h);b.close()
        assert not h.errors,h.errors
    finally:h.close()

if __name__=='__main__':run()
