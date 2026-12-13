"""All child screens at narrow widths, including async content and real routes.
Run natively by default; --bridge uses the existing restricted-host adapter.
The route registry is checked against enter() calls: a new screen cannot silently
escape this test. Add its real navigation and ready selector to ROUTES.
"""
import json
import os
import re
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT
from kids_visual_support import visual_check

OUT=ROOT/'evidence/r28'
WIDTHS=(320,360,375,390,412)
BASE={'sound':False,'speed':'instant','speedVersion':2,'teacherMet':True,
      'bonusStars':500,'food':{'berryFood':2},'notes':[{'board':[1,0,0,1,3,2,0,0,0,0,0,3],'hole':0}]}
# (screen, action chain from home, ready selector). @ means a CSS selector;
# labels are button names. Consecutive screens also use real navigation.
ROUTES=[
 ('home',(),'.home-extras .home-card'),
 ('friendship',('@.home-self',),'.friend-choices, .friend-panel, .growth-panel, .screen-heading'),
 ('feed',('@.home-self','たべさせる'),'.feed-stock .food-choice'),
 ('dress',('きせかえ',),'.dress-grid .dress-choice'),
 ('collection',('なかま・ずかん',),'.collection-item'),
 ('shop',('ショップ',),'.shop-grid .shop-item'),
 ('stickers',('シールちょう',),'.badge-tile'),
 ('setup',('じぶんで えらぶ',),'[data-opponent]'),
 ('practice',('れんしゅう',),'.home-options .home-card'),
 ('lesson',('れんしゅう','あそびかた'),'.kid-board'),
 ('opening-menu',('れんしゅう','4こずつの はじめの れんしゅう'),'[data-opening-side]'),
 ('opening-practice',('れんしゅう','4こずつの はじめの れんしゅう','@[data-opening-side=first]'),'.kid-board'),
 ('quiz-list',('れんしゅう','かてる て クイズ'),'[data-puzzle-index]'),
 ('puzzle',('れんしゅう','かてる て クイズ','@[data-puzzle-index="0"]'),'.kid-board'),
 ('quiz-continuation',('れんしゅう','かてる て クイズ','@[data-puzzle-index="0"]','@[data-slot="1"]','この ての さきを みる'),'.kid-board'),
 ('count-list',('れんしゅう','さいごは どこ？'),'[data-count-question]'),
 ('count-practice',('れんしゅう','さいごは どこ？','@[data-count-question="0"]'),'.kid-board'),
 ('notebook',('れんしゅう','みなおし ノート'),'.note-item'),
 ('note-puzzle',('れんしゅう','みなおし ノート','@[data-note-index="0"]'),'.kid-board'),
 ('tips',('れんしゅう','こつ カード'),'[data-tip-question]'),
 ('tip',('れんしゅう','こつ カード','@[data-tip-question="start4:0"]'),'.kid-board'),
 ('parent',('@#parent',),'.parent-help'),
 ('game',('すぐ あそぶ！',),'.kid-board'),
 ('review',('すぐ あそぶ！',),'.kid-board'),
]
READ='''()=>{const root=document.querySelector('#kids'),w=innerWidth;
const vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'};
const bounds=e=>{const r=e.getBoundingClientRect();return {name:e.className||e.tagName,left:r.left,right:w-r.right,width:r.width}};
const heads=[...root.querySelectorAll('.screen-heading,.game-top')].filter(vis).map(bounds);
const boxes=[...root.children].filter(e=>vis(e)&&!e.matches('.selection-action,.celebration')).map(bounds);
const panels=[...root.querySelectorAll('.board-wrap,.kid-board,.dress-panel,.dress-preview,.dress-grid,.shop-item,.collection-item,.badge-tile,.tip-study-card,.review-field,.review-info,.game-message,.practice-panel,.parent-help,.feed-panel,.home-card')].filter(vis).map(bounds);
return {screen:root.dataset.screen,w,scroll:document.documentElement.scrollWidth,bodyScroll:document.body.scrollWidth,heads,boxes,panels,
 bands:[...root.querySelectorAll('.selection-action')].filter(vis).map(bounds),
 boardScroll:[...root.querySelectorAll('.board-wrap')].filter(vis).map(e=>[e.scrollWidth,e.clientWidth]),
 pits:[...root.querySelectorAll('.kid-pit')].filter(vis).map(bounds),
 dress:[...root.querySelectorAll('.dress-grid[aria-label=じぶん] .dress-choice')].map(bounds)};}'''

def click(p,label):
    if label.startswith('@'):p.locator(label[1:]).first.click()
    else:p.get_by_role('button',name=label,exact=False).first.click()

def check_registry():
    source=(ROOT/'site/kids.mjs').read_text(encoding='utf-8')
    calls=re.findall(r"\benter\s*\(\s*([^)]*)\)",source)
    assert calls.count('name')==1, 'screen entry definition changed; review ROUTES'
    names=set()
    for call in calls:
        if call=='name':continue
        match=re.fullmatch(r"(['\"])([a-z0-9-]+)\1",call.strip())
        assert match, ('unregistered dynamic screen entry',call)
        names.add(match[2])
    registered=[r[0] for r in ROUTES]
    assert len(registered)==len(set(registered)) and names==set(registered),(names-set(registered),set(registered)-names)

def inspect(p,name,w,baseline=False):
    d=p.evaluate(READ)
    assert d['screen']==name and d['w']==w,d
    assert d['heads'] or name=='home',d
    assert d['boxes'],d
    assert d['scroll']<=w and d['bodyScroll']<=w,(name,w,'overflow',d)
    if name!='home' and not baseline:
        # R32: live matches keep the margin too. Below 324px it shrinks so that
        # the playing pits stay at least 44px wide.
        limit=5.99 if name=='game' and w<324 else 7.99
        for x in d['heads']+d['boxes']+d['panels']:
            assert min(x['left'],x['right'])>=limit,(name,w,x)
        if name=='game' and w<=400:
            play=[x['width'] for x in d['pits'] if 'goal' not in x['name'].split()]
            assert len(play)==12 and min(play)>=43.95,(name,w,'44px playing pits',play)
        if w<=400:
            for sw,cw in d['boardScroll']:assert sw<=cw+1,(name,w,'board overflow',sw,cw)
        if (name=='dress' and w==412) or (name=='opening-practice' and 413<=w<=620):
            assert d['boardScroll'] and all(sw==cw for sw,cw in d['boardScroll']),(name,w,'internal board overflow',d['boardScroll'])
            assert len(d['pits'])==14 and min(x['width'] for x in d['pits'])>=44,(name,w,'44px pits',d['pits'])
    for x in d['bands']:assert abs(x['left'])<1 and abs(x['right'])<1,(name,w,x)
    if name=='dress':assert len(d['dress'])>=4 and all(x['width']>=44 for x in d['dress']),d
    return d

def run():
    check_registry();baseline='--baseline' in sys.argv
    h=KidsBrowser('--bridge' in sys.argv)
    rows=[];OUT.mkdir(parents=True,exist_ok=True);screens=OUT/'screens';screens.mkdir(exist_ok=True)
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w in WIDTHS:
                if '--width412-only' in sys.argv and w!=412:continue
                if '--dress-boundaries' in sys.argv and w not in (360,375):continue
                p=b.new_page(viewport={'width':w,'height':844},has_touch=True,reduced_motion='reduce');h.boot(p,stored=BASE)
                for name,steps,selector in ROUTES:
                    h.home(p)
                    for step in steps:click(p,step)
                    if name=='review':
                        for _ in range(140):
                            p.wait_for_function('''()=>document.querySelector('.kid-pit.playable')||[...document.querySelectorAll('button')].some(b=>b.textContent==='もういっかい！')''',timeout=20000)
                            if p.get_by_role('button',name='もういっかい！',exact=True).count():break
                            p.locator('.kid-pit.playable').first.click()
                        # R32: the finished match, with many stones in the goals.
                        rows.append(visual_check(p,lambda:inspect(p,'game',w,baseline)))
                        click(p,'ふりかえり')
                    expect(p.locator('#kids')).to_have_attribute('data-screen',name)
                    expect(p.locator(selector).first).to_be_visible(timeout=20000)
                    p.evaluate('''()=>{scrollTo(0,0);document.body.scrollTop=0}''')
                    d=visual_check(p,lambda:inspect(p,name,w,baseline));rows.append(d)
                    if not baseline and w==412 and name=='dress':
                        p.screenshot(path=str(screens/f'{w}x844_{name}.png'),animations='disabled')
                    print('PASS',w,name,'head',[(round(x['left'],2),round(x['right'],2)) for x in d['heads']],'scroll',d['scroll'],flush=True)
                p.close()
            if not ('--width412-only' in sys.argv or '--dress-boundaries' in sys.argv):
                # All integer widths, not only example devices. Resize the same
                # real screen, wait for the expected geometry twice (R27 helper).
                name,steps,selector=next(r for r in ROUTES if r[0]=='opening-practice')
                p=b.new_page(viewport={'width':413,'height':839},has_touch=True,reduced_motion='reduce');h.boot(p,stored=BASE)
                for step in steps:click(p,step)
                expect(p.locator('#kids')).to_have_attribute('data-screen',name)
                expect(p.locator(selector).first).to_be_visible(timeout=20000)
                for w in range(413,621):
                    p.set_viewport_size({'width':w,'height':839})
                    d=visual_check(p,lambda:inspect(p,name,w,baseline));rows.append(d)
                    if not baseline and w in (430,600):
                        p.locator('.kid-board').scroll_into_view_if_needed();p.screenshot(path=str(screens/f'{w}x839_opening-practice.png'),animations='disabled')
                    print('PASS',w,name,'head',[(round(x['left'],2),round(x['right'],2)) for x in d['heads']],'boardScroll',d['boardScroll'],flush=True)
                p.close()
                # R32: the live match at every phone width, not only examples.
                p=b.new_page(viewport={'width':320,'height':844},has_touch=True,reduced_motion='reduce');h.boot(p,stored=BASE)
                click(p,'すぐ あそぶ！');expect(p.locator('#kids')).to_have_attribute('data-screen','game')
                expect(p.locator('.kid-board').first).to_be_visible(timeout=20000)
                for w in range(320,401):
                    p.set_viewport_size({'width':w,'height':844});rows.append(visual_check(p,lambda:inspect(p,'game',w,baseline)))
                print('PASS 320-400 game margins and 44px playing pits',flush=True);p.close()
                if not baseline:
                    for w,height in [(320,568),(412,839),(1366,657)]:
                        p=b.new_page(viewport={'width':w,'height':height},has_touch=w<500,reduced_motion='reduce');h.boot(p,stored=BASE)
                        click(p,'じぶんで えらぶ');p.locator('[data-opponent="3"]').click();p.locator('[data-size="1"]').click()
                        expect(p.locator('.teacher-setup-note')).to_contain_text('まけそうな ときも、ねばるよ。');expect(p.locator('.teacher-setup-note')).to_have_attribute('data-mode','exact')
                        p.locator('.teacher-setup-note').scroll_into_view_if_needed();p.screenshot(path=str(screens/f'{w}x{height}_teacher_setup.png'),animations='disabled')
                        print('PASS',w,height,'teacher description',flush=True)
                        if w==412:
                            h.home(p);click(p,'きせかえ');expect(p.locator('#kids')).to_have_attribute('data-screen','dress');visual_check(p,lambda:inspect(p,'dress',w));p.locator('.kid-board').scroll_into_view_if_needed();p.screenshot(path=str(screens/f'{w}x{height}_dress_board.png'),animations='disabled')
                        p.close()
            b.close()
        assert not h.errors,h.errors
    finally:
        h.close()
        (OUT/('geometry_baseline.json' if baseline else 'geometry.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=1),encoding='utf-8')
    print('PASS',len(rows),'screen/width combinations',flush=True)

if __name__=='__main__':run()
