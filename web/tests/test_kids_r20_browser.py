"""R20 record transfer, teacher notices, friend avatars and both-side review. Native or --bridge."""
import json
import os
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT, KEY
from model import sow, terminal
from webdata import Reader


def run():
    env=KidsBrowser('--bridge' in sys.argv)
    legacy=json.loads((ROOT/'tests/fixtures/r20/record-v1.json').read_text(encoding='utf-8'))['progress']
    legacy.update(speed='instant',sound=False)
    replay=json.loads((ROOT/'tests/fixtures/r20/friend-review.json').read_text(encoding='utf-8'))
    reader=Reader(ROOT/'site/data')
    def click(p,name):p.get_by_role('button',name=name,exact=True).click()
    def screen(p,name):expect(p.locator('#kids')).to_have_attribute('data-screen',name)
    def parent(p):env.home(p);p.locator('#parent').click();screen(p,'parent')
    def setup(p,challenge=False):
        env.home(p);p.get_by_role('button',name='ヒントなしで ちょうせん' if challenge else 'じぶんで えらぶ',exact=False).click();screen(p,'setup')
    def shots(p,label,name,full=False):env.screenshot(p,label+'_'+name,full)
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,h,label in [(390,844,'phone390'),(1366,657,'pc1366')]:
                p=b.new_page(viewport={'width':w,'height':h},reduced_motion='reduce',accept_downloads=True)
                env.boot(p,stored=legacy)
                parent(p);assert not p.get_by_role('button',name='もじを ひらく',exact=True).count()
                p.evaluate("Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>{window.__copiedRecord=text}},configurable:true})")
                click(p,'もじを コピーする');expect(p.locator('.transfer-status')).to_contain_text('コピーしたよ');text=p.evaluate('window.__copiedRecord');exported=json.loads(text);expected=exported['progress'];expect(p.get_by_label('うつす きろく',exact=True)).to_be_hidden()
                assert exported['version']==3 and 'daily:2026-12-09' in expected['badges']
                with p.expect_download() as event:click(p,'ファイルに かきだす')
                download=event.value
                assert download.suggested_filename=='mancala-kids-record.json'
                assert json.loads(__import__('pathlib').Path(download.path()).read_text(encoding='utf-8'))==exported
                click(p,'もじを コピーする');expect(p.locator('.transfer-status')).to_contain_text('コピー')
                shots(p,label,'parent_transfer',True)
                p.locator('.record-transfer').evaluate('(e)=>{e.scrollIntoView();scrollBy(0,-64)}');shots(p,label,'parent_transfer_controls')
                p.once('dialog',lambda d:d.accept());click(p,'ほしと れんしゅうの きろくを けす');screen(p,'home')
                assert int(p.locator('#stars').inner_text().split()[-1])==0
                parent(p);p.get_by_label('よみこむ きろく',exact=True).fill(text);click(p,'はりつけた きろくを たしかめる')
                expect(p.locator('.import-preview')).to_be_visible();assert env.saved(p)['badges']==[]
                shots(p,label,'import_confirm',True);p.locator('.import-preview').scroll_into_view_if_needed();shots(p,label,'import_confirm_detail');click(p,'この きろくに おきかえる');expect(p.locator('.transfer-status')).to_have_text('きろくを よみこんだよ！')
                assert env.saved(p)==expected
                for bad in ['{broken',json.dumps({'format':'other','version':2,'progress':expected}),json.dumps(dict(exported,progress=dict(expected,bonusStars=-1)))]:
                    p.get_by_label('よみこむ きろく',exact=True).fill(bad);click(p,'はりつけた きろくを たしかめる');expect(p.locator('.transfer-status')).to_contain_text('よみこめない');assert env.saved(p)==expected;expect(p.locator('.import-preview')).to_be_hidden()
                p.locator('input[type=file]').set_input_files({'name':'old-record.json','mimeType':'application/json','buffer':(ROOT/'tests/fixtures/r20/record-v1.json').read_bytes()})
                expect(p.locator('.import-preview')).to_be_visible();click(p,'やめる');assert env.saved(p)==expected
                p.locator('input[type=file]').set_input_files({'name':'record.json','mimeType':'application/json','buffer':text.encode('utf-8')})
                click(p,'この きろくに おきかえる');assert env.saved(p)==expected;env.balances(p)
                paras=p.locator('.parent-help p,.parent-help dd,.parent-help li').all_inner_texts();assert max(map(len,paras))<=150
                assert not any(__import__('re').search('[一-鿿]',x) for x in p.locator('#kids button,#kids a').all_inner_texts())
                print('PASS',label,'download, copy text, erase/paste/file restore, old version and reject corrupt/foreign without mutation',flush=True)
                # Before-start reward visibility for every initial side and n, normal/challenge.
                for challenge in [False,True]:
                    setup(p,challenge);p.locator('[data-opponent="3"]').click()
                    for n in [1,2,3,4]:
                        p.locator(f'[data-size="{n}"]').click()
                        for choice in ['first','second','random']:
                            p.locator(f'[data-start-side="{choice}"]').click()
                            good=1 if n==3 else 0;bad=choice=='random' or (1 if choice=='second' else 0)!=good
                            reward=p.locator('[data-opponent="3"] .choice-reward')
                            if bad:expect(reward).to_be_hidden();assert reward.inner_text()=='';expect(p.locator('.teacher-warning')).to_be_visible()
                            else:expect(reward).to_contain_text('かつと ★');expect(p.locator('.teacher-warning')).to_be_hidden()
                            if choice=='first':normal_rewards=p.locator('.choice-reward').all_inner_texts()[:3]
                            else:assert p.locator('.choice-reward').all_inner_texts()[:3]==normal_rewards
                            if choice=='random':assert not reward.inner_text()
                            if not challenge and (n,choice) in [(4,'second'),(3,'first'),(1,'random')]:shots(p,label,f'teacher_n{n}_{choice}')
                            env.child_text(p)
                setup(p);p.locator('[data-opponent="3"]').click();p.locator('[data-size="1"]').click();p.locator('[data-start-side="second"]').click()
                expect(p.locator('.teacher-setup-note')).to_have_attribute('data-mode','exact',timeout=15000);expect(p.locator('.teacher-setup-note')).to_contain_text('ぜんぶの こたえ');shots(p,label,'teacher_exact')
                click(p,'はじめる！');screen(p,'game');expect(p.locator('.round-reward')).to_be_hidden();expect(p.locator('.teacher-note')).to_have_attribute('data-mode','exact',timeout=15000);env.child_text(p);shots(p,label,'teacher_game')
                setup(p);p.locator('[data-opponent="3"]').click();p.locator('[data-size="4"]').click();p.locator('[data-start-side="second"]').click();expect(p.locator('.teacher-setup-note')).to_have_attribute('data-mode','approximate',timeout=20000)
                expect(p.locator('.teacher-setup-note')).to_contain_text('こたえを よめない');click(p,'はじめる！');expect(p.locator('.teacher-note')).to_have_attribute('data-mode','approximate',timeout=20000);shots(p,label,'teacher_offline');env.child_text(p)
                print('PASS',label,'all n/side/reward cases; complete bundled data exact, unavailable data message',flush=True)
                setup(p);assert p.get_by_role('button',name='4こずつの はじめの れんしゅう',exact=True).count()==0;click(p,'ふたりで あそぶ')
                p.locator('[data-friend-seat="0"][data-avatar="amber"]').click();p.locator('[data-friend-seat="1"][data-avatar="indigo"]').click();p.locator('[data-size="1"]').click();env.child_text(p);shots(p,label,'friend_setup',True)
                click(p,'はじめる！');expect(p.locator('.player').first).to_contain_text('よぞらの つぼみ');expect(p.locator('.player').nth(1)).to_contain_text('きんの こみち');before=env.saved(p)
                board=(1,)*12;turn=0
                for entry in replay['moves']:
                    assert entry['turn']==turn
                    expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=10000)
                    p.locator(f'[data-slot="{entry["hole"]+7*turn}"]').click();board,same,_,goals=sow(board,entry['hole']);turn=turn if same else 1-turn
                assert terminal(board) is not None
                expect(p.get_by_role('button',name='ふりかえり',exact=True)).to_be_visible();click(p,'ふりかえり');screen(p,'review')
                for proof in replay['proofs']:
                    values=reader.actions(tuple(proof['board']));assert [x['hole']-1 for x in values if x['value']==1]==proof['wins']
                    p.locator(f'[data-review-moment="{proof["index"]}"]').click()
                    expect(p.locator('.kid-pit.marked')).to_have_count(len(proof['wins']))
                    seen=p.locator('.kid-pit.marked').evaluate_all('(xs)=>xs.map(x=>Number(x.dataset.slot)).sort((a,b)=>a-b)')
                    assert seen==[x+7*proof['turn'] for x in proof['wins']],seen
                    env.child_text(p);shots(p,label,f'review_side{proof["turn"]}')
                click(p,'かてる ての さきを みる')
                for _ in range(120):
                    if '0こに なった' in p.locator('.game-message').inner_text():break
                    click(p,'つぎの てを みる ›')
                else:raise AssertionError('review line did not finish')
                expect(p.locator('.game-message')).to_contain_text('あとの ばんの かち');expect(p.locator('.player').first.locator('.mascot')).to_have_attribute('data-mood','joy');expect(p.locator('.player').nth(1).locator('.mascot')).to_have_attribute('data-mood','oops');assert env.saved(p)==before
                shots(p,label,'review_end');env.child_text(p)
                print('PASS',label,'friend avatars; both sides reversal proofs and exact branch to end; no review rewards',flush=True)
                p.close()
            if not env.bridge:
                p=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce')
                env.boot(p,stored=legacy)
                p.set_content('<iframe id="boxed" title="かこまれた あそびば" sandbox="allow-scripts allow-same-origin" src="'+env.url+'" style="width:100%;height:800px;border:0"></iframe>')
                box=p.frame_locator('#boxed')
                expect(box.locator('#kids')).to_have_attribute('data-screen','home')
                box.locator('#parent').click()
                frame=next(f for f in p.frames if f!=p.main_frame)
                frame.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined,configurable:true});document.execCommand=()=>false")
                box.get_by_role('button',name='もじを コピーする',exact=True).click()
                copied=box.get_by_label('うつす きろく',exact=True).input_value()
                assert json.loads(copied)['progress']==expected
                original=env.saved(p)
                box.locator('input[type=file]').set_input_files({'name':'record.json','mimeType':'application/json','buffer':copied.encode('utf-8')})
                expect(box.locator('.import-preview')).to_be_visible()
                assert env.saved(p)==original
                box.get_by_role('button',name='この きろくに おきかえる',exact=True).click()
                assert env.saved(p)==expected
                box.get_by_label('よみこむ きろく',exact=True).fill(copied)
                box.get_by_role('button',name='はりつけた きろくを たしかめる',exact=True).click()
                box.get_by_role('button',name='この きろくに おきかえる',exact=True).click()
                assert env.saved(p)==expected
                env.screenshot(p,'phone390_sandbox_transfer',True)
                print('PASS sandbox without download permission: copy fallback, file input and pasted restore with explicit preview',flush=True)
                p.close()
            assert not env.errors,env.errors
            b.close()
    finally:env.close()


if __name__=='__main__':run()
