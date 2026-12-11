"""R21 exact status and reward/appearance/unlock flows using the actual browser and bundled table."""
from kids_visual_support import eventually_visual
import os
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT
sys.path.insert(0,str(ROOT/'tools'))
from webdata import Reader

reader=Reader(ROOT/'site/data')
OUT=ROOT/'evidence/r21/screens'
OUT.mkdir(parents=True,exist_ok=True)


def click(p,name):
    p.get_by_role('button',name=name,exact=True).click()


def setup(p,h,level,n,side='first',challenge=False):
    h.home(p)
    p.get_by_role('button',name='ヒントなしで ちょうせん' if challenge else 'じぶんで えらぶ',exact=False).click()
    p.locator(f'[data-opponent="{level}"]').click()
    p.locator(f'[data-size="{n}"]').click()
    p.locator(f'[data-start-side="{side}"]').click()
    click(p,'はじめる！')


def ring(p):
    return list(map(int,p.locator('.kid-pit .count').all_text_contents()))


def actions(p):
    r=ring(p)
    return reader.actions(tuple(r[:6]+r[7:13]))


def ready(p):
    expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=20000)


@eventually_visual

def status(p,kind):
    line=p.locator('.position-line')
    expect(line).to_be_visible(timeout=20000)
    expect(line).to_have_attribute('data-outcome',kind,timeout=20000)
    # Single physical text line, no hidden or overflowing text.
    d=line.evaluate('e=>{const r=document.createRange();r.selectNodeContents(e);const x=r.getBoundingClientRect(),b=e.getBoundingClientRect();return {n:r.getClientRects().length,l:x.left,r:x.right,bl:b.left,br:b.right}}')
    assert d['n']==1 and d['l']>=d['bl']-1 and d['r']<=d['br']+1,d
    expect(p.locator('.opening-note')).to_be_hidden()
    assert not p.locator('.chance-note').is_visible()


def shot(p,label):
    p.screenshot(path=str(OUT/f'{label}.png'),animations='disabled')


def stars(p):
    return int(p.locator('#stars').inner_text().split()[-1])


def finish(p,winning):
    for _ in range(140):
        p.wait_for_function('''()=>!!document.querySelector('.kid-pit.playable')||[...document.querySelectorAll('button')].some(b=>b.textContent==='もういっかい！')''',timeout=20000)
        if p.get_by_role('button',name='もういっかい！',exact=True).count():break
        ready(p)
        a=actions(p)
        w=[x for x in a if x['value']==1]
        if winning:assert w,a
        h=(w[0] if winning else a[0])['hole']-1
        p.locator(f'[data-slot="{h}"]').click()
    else:raise AssertionError('match did not finish')
    expect(p.locator('.game-message')).to_contain_text('きみの かち' if winning else 'の かち')
    if not winning:assert 'きみの かち' not in p.locator('.game-message').inner_text()


def make_mistake(p):
    """Follow a winning policy at least once, then pick a certified losing action."""
    for i in range(25):
        ready(p);a=actions(p);w=[x for x in a if x['value']==1];bad=[x for x in a if x['value']==0]
        assert w,a;status(p,'win')
        if i>0 and bad:
            saved=ring(p);p.locator(f'[data-slot="{bad[0]["hole"]-1}"]').click();return saved
        p.locator(f'[data-slot="{w[0]["hole"]-1}"]').click()
    raise AssertionError('no mistake fixture')


def run():
    h=KidsBrowser('--bridge' in sys.argv)
    base={'teacherMet':True,'sound':False,'speed':'instant','speedVersion':2}
    fresh={**base,'teacherMet':False}
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,height in [(390,844),(360,780),(1366,657)]:
                label=f'{w}x{height}'
                p=b.new_page(viewport={'width':w,'height':height},reduced_motion='reduce');h.boot(p,stored=base)
                setup(p,h,3,1);ready(p);status(p,'win');shot(p,label+'_winning')
                old=make_mistake(p);ready(p);assert all(a['value']==0 for a in actions(p));status(p,'teacher-loss');click(p,'ヒント');expect(p.locator('.hint-note')).to_contain_text('かてる ては ない');assert not p.locator('.kid-pit.marked').count();assert not p.locator('.board-wrap.resist').count();shot(p,label+'_teacher_loss_hint')
                expect(p.locator('.rewind-win')).to_be_visible();shot(p,label+'_rewind_live');click(p,'かてる ばんまで もどる');ready(p);assert ring(p)==old;status(p,'win')
                # Repeat the same wrong hand, then restore from the terminal loss.
                a=actions(p);bad=next(x for x in a if x['value']==0);p.locator(f'[data-slot="{bad["hole"]-1}"]').click();finish(p,False);before=stars(p);g=h.saved(p)['growth']['petal'];expect(p.locator('.loss-controls .rewind-win')).to_be_visible();shot(p,label+'_rewind_end');click(p,'かてる ばんまで もどる');ready(p);assert ring(p)==old;finish(p,True);assert stars(p)==before+12 and h.saved(p)['growth']['petal']==g+1;h.balances(p);shot(p,label+'_rewind_win');print('PASS latest winning position both live and terminal, exact ring and reward',label,flush=True)
                # No previous win: teacher starts from the winning side.
                setup(p,h,3,1,'second');ready(p);status(p,'teacher-loss');expect(p.locator('.rewind-win')).to_be_hidden();shot(p,label+'_teacher_no_previous')
                # Ordinary opponent can offer purple: same exact all-losing position if reachable by a legal match.
                setup(p,h,0,1,'second');ready(p)
                for _ in range(40):
                    a=actions(p);loss=all(x['value']==0 for x in a);status(p,'wait' if loss else 'win')
                    if loss:
                        click(p,'ヒント');p.wait_for_function("!document.querySelector('.hint-note').innerText.includes('さがして')")
                        if p.locator('.board-wrap.resist').count():assert p.locator('.kid-pit.marked').count()>0;shot(p,label+'_ordinary_wait');break
                    p.locator(f'[data-slot="{a[0]["hole"]-1}"]').click();ready(p)
                else:raise AssertionError('no purple position')
                # The opening is documented even offline. A non-opening high-stone position is not.
                setup(p,h,0,4);ready(p);status(p,'win');p.locator('[data-slot="2"]').click();ready(p);status(p,'unknown');expect(p.locator('.position-line')).to_contain_text('わからない');shot(p,label+'_unknown')
                h.child_text(p);p.close()
            for w,height in [(390,844),(1366,657)]:
                label=f'{w}x{height}'
                p=b.new_page(viewport={'width':w,'height':height},reduced_motion='reduce');h.boot(p,stored=base)
                setup(p,h,3,1);make_mistake(p);finish(p,False);before=stars(p);g=h.saved(p)['growth']['petal'];click(p,'ふりかえり');expect(p.get_by_role('button',name='ここから やってみる！')).to_be_visible(timeout=20000);click(p,'ここから やってみる！');ready(p);click(p,'ヒント');expect(p.locator('.hint-note')).to_contain_text('かてる て');finish(p,True);assert stars(p)==before+12 and h.saved(p)['growth']['petal']==g+1;shot(p,label+'_replay_reward');saved=h.saved(p)
                click(p,'ここから もういっかい');finish(p,True);expect(p.locator('.game-message')).to_contain_text('もう もらった');assert stars(p)==before+12 and h.saved(p)==saved;shot(p,label+'_replay_repeat');print('PASS review replay reward once and growth same as undo',label,flush=True);p.close()
                p=b.new_page(viewport={'width':w,'height':height},reduced_motion='reduce');h.boot(p,stored={**fresh,'growth':{'petal':50,'shell':8}})
                def hidden_teacher():
                    assert not p.locator('#kids svg[data-character="book"],#kids svg[data-sticker="friend3"]').count();assert 'せんせい' not in p.locator('#kids').inner_text()
                hidden_teacher();shot(p,label+'_secret_home');p.get_by_role('button',name='じぶんで えらぶ',exact=False).click();hidden_teacher();expect(p.locator('[data-opponent="3"]')).to_be_disabled();shot(p,label+'_secret_setup')
                h.home(p);p.get_by_role('button',name='シールちょう',exact=False).click();hidden_teacher();assert 'あそんだ' not in p.locator('.challenge-records').inner_text()
                h.home(p);p.get_by_role('button',name='ショップ',exact=False).click();hidden_teacher();h.home(p);p.locator('#parent').click();assert 'もりの せんせい' not in p.locator('#kids').inner_text()
                h.home(p);p.locator('.home-self').click();assert 'たいけつ' not in p.locator('.memory-grid').inner_text();expect(p.locator('[data-appearance-stage]')).to_have_count(6);shot(p,label+'_appearance');p.locator('[data-appearance-stage="1"]').click();expect(p.locator('.friendship-panel > .hero-art svg')).to_have_attribute('data-growth','1');assert h.saved(p)['growth']['petal']==50
                h.home(p);expect(p.locator('.home-self svg')).to_have_attribute('data-growth','1');p.get_by_role('button',name='なかま・ずかん',exact=False).click();expect(p.locator('[data-companion="petal"] svg')).to_have_attribute('data-growth','1');p.locator('[data-companion="shell"] button').click();assert not p.locator('[data-appearance-stage]').count();shot(p,label+'_friendship_nonmax')
                setup(p,h,2,1);expect(p.locator('.player').last.locator('svg')).to_have_attribute('data-growth','1');finish(p,True);expect(p.locator('.teacher-unlocked')).to_contain_text('もりの せんせい');assert h.saved(p)['teacherMet'];shot(p,label+'_teacher_unlock');h.home(p);expect(p.locator('.home-options svg[data-character="book"]')).to_have_count(1);shot(p,label+'_unlocked_home');p.get_by_role('button',name='じぶんで えらぶ',exact=False).click();expect(p.locator('[data-opponent="3"]')).to_be_enabled();shot(p,label+'_unlocked_setup');h.child_text(p);print('PASS secret and unlock from real kohaku win, appearance persisted',label,flush=True);p.close()
            assert not h.errors,h.errors
            b.close()
    finally:h.close()


if __name__=='__main__':run()
