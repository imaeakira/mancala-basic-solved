"""R20: all child screen types and transient text use kana; parent controls do too."""
import json
import os
import re
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT


def run():
    h = KidsBrowser('--bridge' in sys.argv)
    seen=set()
    legacy={'wins':[3,2,1,1],'bonusStars':500,'badges':['daily:2026-12-09','tip48:trap'],'sound':False,'speed':'instant','speedVersion':2,'food':{'berryFood':2},'notes':[{'board':[0,0,1,0,1,2,0,0,0,2,0,2],'hole':2}]}
    quiz=json.loads((ROOT/'site/content/kids-puzzles.json').read_text(encoding='utf-8'))['puzzles']
    sys.path.insert(0,str(ROOT/'tools'))
    from webdata import Reader
    reader=Reader(ROOT/'site/data')
    def check(p,name=None):
        if name:expect(p.locator('#kids')).to_have_attribute('data-screen',name)
        h.child_text(p);seen.add(p.locator('#kids').get_attribute('data-screen'))
    def click(p,name):p.get_by_role('button',name=name,exact=False).click()
    def practice(p):h.home(p);click(p,'れんしゅう');check(p,'practice')
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            p=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce');h.boot(p,stored=legacy);check(p,'home')
            click(p,'じぶんで えらぶ');check(p,'setup');click(p,'ふたりで あそぶ');check(p,'setup');click(p,'はじめる！');check(p,'game')
            practice(p);click(p,'あそびかた');check(p,'lesson')
            for slot in [1,4,0,5]:
                p.locator(f'.kid-pit[data-slot="{slot}"]').click();expect(p.locator('.game-message')).to_contain_text('ゲット');check(p)
                if slot!=5:p.get_by_role('button',name='つぎへ',exact=True).click();check(p)
            practice(p);click(p,'4こずつの はじめの れんしゅう');expect(p.locator('[data-opening-side=first]')).to_be_visible();check(p,'opening-menu')
            for side in ['first','second']:
                p.locator(f'[data-opening-side={side}]').click();check(p,'opening-practice');p.get_by_role('button',name='‹ もどる',exact=True).click();expect(p.locator('[data-opening-side=first]')).to_be_visible()
            practice(p);click(p,'かてる て クイズ');expect(p.locator('[data-puzzle-index]').first).to_be_visible();check(p,'quiz-list')
            for level in [1,2,3]:p.locator(f'[data-quiz-level="{level}"]').click();expect(p.locator('[data-puzzle-index]').first).to_be_visible();check(p)
            p.locator('[data-quiz-level="1"]').click();p.locator('[data-puzzle-index="0"]').click();expect(p.locator('.kid-pit.playable').first).to_be_enabled();check(p,'puzzle')
            good=next(x['hole']-1 for x in reader.actions(tuple(quiz[0]['board'])) if x['value']==1)
            p.locator(f'.kid-pit[data-slot="{good}"]').click();expect(p.locator('.game-message')).to_contain_text('せいかい');check(p);click(p,'この ての さきを みる');check(p,'quiz-continuation')
            practice(p);click(p,'さいごは どこ？');check(p,'count-list')
            for i in range(24):p.locator(f'[data-count-question="{i}"]').click();check(p,'count-practice');click(p,'もんだいの いちらん');check(p,'count-list')
            practice(p);click(p,'みなおし ノート');check(p,'notebook');p.locator('.note-item').first.click();check(p,'note-puzzle')
            practice(p);click(p,'こつ カード');expect(p.locator('[data-tip]').first).to_be_visible();check(p,'tips')
            for tip in ['start4','reply4','trap','guard','goals']:
                p.locator(f'[data-tip="{tip}"]').click();expect(p.locator('.kid-board')).to_be_visible();check(p,'tip')
                for _ in range(7):p.get_by_role('button',name='つぎの もんだい',exact=True).click();expect(p.locator('.kid-board')).to_be_visible();check(p)
                p.get_by_role('button',name='‹ もどる',exact=True).click();expect(p.locator('[data-tip]').first).to_be_visible()
            for title,screen in [('シールちょう','stickers'),('きせかえ','dress'),('なかま・ずかん','collection'),('ショップ','shop')]:
                h.home(p);click(p,title);check(p,screen)
            for kind in ['all','set','accessory','clothes','food','companion','background']:
                p.locator(f'[data-shop-kind="{kind}"]').click();check(p)
            p.get_by_role('button',name='たべさせる',exact=True).first.click();check(p,'feed');p.locator('[data-feed=berryFood]').click();check(p)
            h.home(p);p.locator('.home-self').click();check(p,'friendship')
            h.home(p);click(p,'すぐ あそぶ！');check(p,'game')
            replay=json.loads((ROOT/'tests/fixtures/r15/replays.json').read_text(encoding='utf-8'))[0]
            for step in replay['steps']:
                expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=15000);p.locator(f'.kid-pit[data-slot="{step["hole"]}"]').click()
            expect(p.locator('.game-message')).to_contain_text('きみの かち');check(p);p.get_by_role('button',name='ふりかえり',exact=True).click();check(p,'review')
            h.home(p);p.locator('#parent').click();expect(p.locator('#kids')).to_have_attribute('data-screen','parent')
            controls=p.locator('#kids button,#kids a,#kids label').all_inner_texts()
            assert not any(re.search(r'[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]',t) for t in controls),controls
            h.child_text(p)
            expected={'home','setup','game','practice','lesson','opening-menu','opening-practice','quiz-list','puzzle','quiz-continuation','count-list','count-practice','notebook','note-puzzle','tips','tip','stickers','dress','collection','shop','feed','friendship','review'}
            assert expected<=seen,(expected-seen)
            assert not h.errors,h.errors
            # Negative control: a kanji feedback removed after one frame is still detected.
            h.home(p)
            p.evaluate('''async()=>{const n=document.createElement('p');n.textContent='上';document.querySelector('#kids').append(n);await new Promise(requestAnimationFrame);n.remove()}''')
            assert any(x['text']=='上' for x in p.evaluate('window.__kidsHan'))
            p.close();b.close()
            print('PASS kana in '+str(len(seen))+' child screen types, all 40 tips and 24 counting prompts, parent controls and transient negative control',flush=True)
    finally:h.close()


if __name__=='__main__':run()
