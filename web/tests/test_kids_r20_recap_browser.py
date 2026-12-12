"""R20: delayed table answers preserve the two-player ending and both-side review."""
import json
import os
import re
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT


# Install before Table captures fetch. Hold every table request until the game
# has ended; the ordinary UI and actual table bytes are otherwise unchanged.
GATE = r"""(()=>{
 const nativeFetch=window.fetch.bind(window);
 let release;
 const gate=new Promise(resolve=>{release=resolve});
 const state=window.__recapGate={released:false,waiting:0,active:0,requests:0,
   analysisActive:0,analysisStarted:0,analysisFinished:0};
 state.release=()=>{state.released=true;release()};
 window.fetch=async(input,init={})=>{
   const url=typeof input==='string'?input:input.url;
   if(!url.includes('/data/'))return nativeFetch(input,init);
   state.requests++;state.active++;
   const blocked=!state.released;if(blocked)state.waiting++;
   try{
     await gate;if(blocked)state.waiting--;
     // The intentional hold must not consume the transport's timeout. A fresh
     // request after release still uses the real HTTP status, headers and body.
     return await nativeFetch(input,{...init,signal:undefined});
   }finally{state.active--}
 };
})()"""

TRACK_ACTIONS = r"""const actions=Table.prototype.actions;
Table.prototype.actions=function(...args){
 const s=window.__recapGate;s.analysisStarted++;s.analysisActive++;
 return Promise.resolve(actions.apply(this,args)).finally(()=>{
   s.analysisActive--;s.analysisFinished++;
 });
};"""


def run():
    h = KidsBrowser('--bridge' in sys.argv)
    replay = json.loads((ROOT/'tests/fixtures/r20/friend-review.json').read_text(encoding='utf-8'))
    source = (ROOT/'site/kids.mjs').read_text(encoding='utf-8')
    guard = 'if(friend||!g.done||!active(token)||g.recapMatch)return;'
    without_guard = 'if(!g.done||!active(token)||g.recapMatch)return;'
    assert source.count(guard) == 1, 'negative control must remove only the recap friend guard'
    assert len(replay['moves']) == 26 and {x['turn'] for x in replay['proofs']} == {0, 1}
    original_bundle = h.code

    def boot(p, negative):
        if h.bridge:
            code = original_bundle.replace(guard, without_guard, 1) if negative else original_bundle
            h.code = GATE + '\n' + code
            try:
                h.boot(p)
            finally:
                h.code = original_bundle
            p.evaluate('()=>{' + TRACK_ACTIONS + '}')
        else:
            p.add_init_script(GATE)
            h.boot(p)
            if negative:
                # Isolated in-memory response. Never edit the production file.
                changed = source.replace(guard, without_guard, 1)
                p.route('**/kids.mjs', lambda route: route.fulfill(
                    status=200, content_type='text/javascript; charset=utf-8', body=changed))
                p.reload()
                expect(p.locator('#kids')).to_have_attribute('data-screen', 'home')
            p.evaluate('async url=>{const {Table}=await import(url+"data.mjs");' + TRACK_ACTIONS + '}', h.url)

    def play_to_end(p):
        p.get_by_role('button', name='じぶんで えらぶ', exact=False).click()
        p.get_by_role('button', name='ふたりで あそぶ', exact=True).click()
        p.locator('[data-size="1"]').click()
        p.get_by_role('button', name='はじめる！', exact=True).click()
        expect(p.locator('#kids')).to_have_attribute('data-screen', 'game')
        before = h.saved(p)
        for entry in replay['moves']:
            hole = p.locator(f'[data-slot="{entry["hole"] + 7 * entry["turn"]}"]')
            expect(hole).to_be_enabled()
            hole.click()
        expect(p.get_by_role('button', name='ふりかえり', exact=True)).to_be_visible()
        expect(p.locator('.game-message')).to_have_text('さきの ばんの かち！ ふたりとも よく あそんだね！')
        expect(p.locator('.round-tip h2')).to_have_text('きょうの こつ')
        p.wait_for_function('window.__recapGate.analysisStarted===26')
        state = p.evaluate('window.__recapGate')
        assert state['waiting'] > 0 and state['analysisActive'] > 0, state
        assert not state['released'], state
        original_tip = p.locator('.round-tip').inner_text()
        p.evaluate('window.__recapGate.release()')
        p.wait_for_function('''()=>{const s=window.__recapGate;
            return s.released&&s.waiting===0&&s.active===0&&s.analysisActive===0&&s.analysisFinished===26;
        }''', timeout=30000)
        p.evaluate('()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
        state = p.evaluate('window.__recapGate')
        assert state['requests'] > 1 and state['analysisFinished'] == 26, state
        expect(p.locator('.game-message')).to_have_text('さきの ばんの かち！ ふたりとも よく あそんだね！')
        expect(p.locator('.praise-note')).to_be_empty()
        assert h.saved(p) == before, 'friend play and late analysis must not award progress'
        return original_tip, before, state

    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox'])
            p = b.new_page(viewport={'width':390, 'height':844}, reduced_motion='reduce')
            boot(p, negative=False)
            original_tip, before, state = play_to_end(p)
            expect(p.locator('.round-tip h2')).to_have_text('きょうの こつ')
            assert p.locator('.round-tip').inner_text() == original_tip
            assert p.get_by_role('button', name='ここから やってみる！', exact=True).count() == 0
            h.child_text(p)
            h.balances(p)
            h.screenshot(p, 'phone390_friend_late_recap')
            p.get_by_role('button', name='ふりかえり', exact=True).click()
            expect(p.locator('#kids')).to_have_attribute('data-screen', 'review')
            for proof in replay['proofs']:
                actor = 'さきの ばん' if proof['turn'] == 0 else 'あとの ばん'
                moment = p.locator(f'[data-review-moment="{proof["index"]}"]')
                expect(moment).to_contain_text(actor)
                moment.click()
                expect(p.locator('.game-message')).to_contain_text(actor + 'の')
                expect(p.locator('.kid-pit.marked')).to_have_count(len(proof['wins']))
                marked = p.locator('.kid-pit.marked').evaluate_all('(xs)=>xs.map(x=>Number(x.dataset.slot)).sort((a,b)=>a-b)')
                assert marked == [hole + 7 * proof['turn'] for hole in proof['wins']], marked
                expect(p.locator(f'[data-slot="{proof["hole"] + 7 * proof["turn"]}"]')).to_have_class(re.compile(r'\blast\b'))
                h.child_text(p)
            assert h.saved(p) == before
            print('PASS delayed table answers: 26 real moves, unchanged friend ending, both-side review, no rewards;', state['requests'], 'HTTP requests', flush=True)
            p.close()

            negative = b.new_page(viewport={'width':1366, 'height':657}, reduced_motion='reduce')
            boot(negative, negative=True)
            original_tip, _, _ = play_to_end(negative)
            # R29: the erroneous single-player win path now hides the friend tip.
            # Removing only the same guard must still damage the friend ending.
            expect(negative.locator('.round-tip')).to_be_hidden()
            assert negative.locator('.round-tip').inner_text() != original_tip
            expect(negative.get_by_role('button', name='ここから やってみる！', exact=True)).to_have_count(0)
            print('PASS negative control: removing only the friend guard incorrectly removes the two-player tip', flush=True)
            negative.close()
            assert not h.errors, h.errors
            b.close()
    finally:
        h.close()


if __name__ == '__main__':
    run()
