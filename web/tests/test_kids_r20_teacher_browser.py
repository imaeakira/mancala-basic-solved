"""R20: delayed opening lookup cannot overwrite fallback; real teacher reads can recover."""
import os
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser


def patch_table(p, h, body):
    # Use the same Table class instance/prototype in both supported launch paths.
    if h.bridge:
        p.evaluate('()=>{const target=table;'+body+'}')
    else:
        p.evaluate('async url=>{const {Table}=await import(url+"data.mjs");const target=Table.prototype;'+body+'}',h.url)


def setup(p, h, n, side, challenge=False):
    h.home(p)
    p.get_by_role('button',name='ヒントなしで ちょうせん' if challenge else 'じぶんで えらぶ',exact=False).click()
    p.locator('[data-opponent="3"]').click()
    p.locator(f'[data-size="{n}"]').click()
    p.locator(f'[data-start-side="{side}"]').click()


def run():
    h = KidsBrowser('--bridge' in sys.argv)
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for challenge in [False,True]:
                p=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce');h.boot(p,stored={'teacherMet':True,'sound':False,'speed':'instant','speedVersion':2})
                patch_table(p,h,'''const lookup=target.lookup;target.actions=async()=>[];target.lookup=function(board){if(board.every(n=>n===3))return new Promise(resolve=>window.__releaseOpening=()=>resolve({value:0,reason:'table'}));return lookup.call(this,board)};''')
                setup(p,h,3,'first',challenge)
                p.wait_for_function('typeof window.__releaseOpening==="function"')
                p.get_by_role('button',name='はじめる！',exact=True).click()
                expect(p.locator('.teacher-note')).to_have_attribute('data-mode','approximate')
                expect(p.locator('.teacher-note')).to_contain_text('まちがえる')
                p.evaluate('window.__releaseOpening()')
                p.wait_for_timeout(80)
                expect(p.locator('.teacher-note')).to_have_attribute('data-mode','approximate')
                expect(p.locator('.teacher-note')).to_contain_text('まちがえる')
                expect(p.locator('.round-reward')).to_be_hidden()
                h.child_text(p);p.close()
                print('PASS delayed 3-stone first-side lookup preserves fallback, challenge=',challenge,flush=True)
            p=b.new_page(viewport={'width':1366,'height':657},reduced_motion='reduce');h.boot(p,stored={'teacherMet':True,'sound':False,'speed':'instant','speedVersion':2})
            patch_table(p,h,'''const actions=target.actions;window.__teacherOffline=true;target.actions=function(board){return window.__teacherOffline?actions.call(this,board).then(a=>a.map(m=>({...m,value:null}))):actions.call(this,board)};window.__teacherModes=[];document.addEventListener('kid-exact',()=>window.__teacherModes.push('exact'),true);document.addEventListener('kid-approximate',()=>window.__teacherModes.push('approximate'),true);''')
            setup(p,h,1,'second')
            expect(p.locator('.teacher-setup-note')).to_have_attribute('data-mode','approximate')
            p.get_by_role('button',name='はじめる！',exact=True).click()
            expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=15000)
            expect(p.locator('.teacher-note')).to_have_attribute('data-mode','approximate')
            assert 'approximate' in p.evaluate('window.__teacherModes')
            p.evaluate('window.__teacherOffline=false')
            for _ in range(12):
                if p.locator('.teacher-note').get_attribute('data-mode')=='exact':break
                expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=15000)
                p.locator('.kid-pit.playable').first.click()
                p.wait_for_timeout(120)
            else:raise AssertionError('teacher did not report recovered exact data')
            expect(p.locator('.teacher-note')).to_contain_text('ぜんぶの こたえ')
            expect(p.locator('.teacher-note')).to_contain_text('こたえを よめずに うった てが ある')
            expect(p.locator('.opening-note')).to_be_hidden()
            assert 'exact' in p.evaluate('window.__teacherModes')
            h.screenshot(p,'teacher_data_recovered')
            h.child_text(p);p.close()
            assert not h.errors,h.errors
            b.close()
            print('PASS real teacher fallback then exact recovery, historical notice retained',flush=True)
    finally:h.close()


if __name__=='__main__':run()
