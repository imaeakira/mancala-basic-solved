"""R22: fixed board numbers, grouped shop, clipboard success/failure, child wording.
Screenshots are taken from actual Chromium UI at the requested viewports.
Use --bridge only when the environment blocks localhost navigation.
"""
import json
import os
import re
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT
from model import sow
from webdata import Reader

KINDS = ['set','accessory','clothes','food','companion','background']
LABELS = ['たまと ばんの セット','アクセサリー','ふく','たべもの','なかま','ホームの かざり']
FIXTURE = json.loads((ROOT/'tests/fixtures/r19-price-guide.json').read_text(encoding='utf-8'))['items']
OPENING = json.loads((ROOT/'site/content/kids-opening.json').read_text(encoding='utf-8'))
PUZZLES = json.loads((ROOT/'site/content/kids-puzzles.json').read_text(encoding='utf-8'))['puzzles']
OUT = ROOT/'evidence/r22/screens'


def click(p, name, exact=True):
    p.get_by_role('button',name=name,exact=exact).click()


def screen(p, name):
    expect(p.locator('#kids')).to_have_attribute('data-screen',name)


def shot(p, label, name, full=False):
    OUT.mkdir(parents=True,exist_ok=True)
    p.screenshot(path=str(OUT/f'{label}_{name}.png'),full_page=full,animations='disabled')


def top(p):
    p.evaluate('scrollTo(0,0)')


def practice(p, env, name):
    env.home(p);click(p,'れんしゅう',False);click(p,name,False)


def board(p):
    expect(p.locator('.kid-pit')).to_have_count(14)
    cells=p.locator('.kid-pit').evaluate_all('''xs=>xs.map(x=>{const n=x.querySelector('.pit-number'),c=x.querySelector('.count'),r=x.getBoundingClientRect(),t=n.getBoundingClientRect();return {slot:Number(x.dataset.slot),number:Number(n.textContent),x:r.x,y:r.y,right:r.right,bottom:r.bottom,inside:t.width>0&&t.height>0&&t.left>=r.left-.6&&t.right<=r.right+.6&&t.top>=r.top-.6&&t.bottom<=r.bottom+.6,small:parseFloat(getComputedStyle(n).fontSize)<parseFloat(getComputedStyle(c).fontSize),goal:x.classList.contains('goal'),aria:x.getAttribute('aria-label')}})''')
    assert [x['number'] for x in cells]==list(range(1,15)),cells
    assert all(x['slot']==i and x['inside'] and x['small'] and f"{i+1}ばん" in x['aria'] for i,x in enumerate(cells)),cells
    assert [x['number'] for x in sorted(cells[:6],key=lambda x:x['x'])]==list(range(1,7))
    assert [x['number'] for x in sorted(cells[7:13],key=lambda x:-x['x'])]==list(range(8,14))
    assert all(cells[i]['y']>cells[i+7]['y'] for i in range(6))
    assert cells[6]['goal'] and cells[6]['x']>cells[5]['x'] and cells[13]['goal'] and cells[13]['x']<cells[0]['x']
    assert p.locator('.board-wrap').evaluate('x=>x.scrollWidth<=x.clientWidth+1')
    return cells


def ring(p):
    return [int(x) for x in p.locator('.kid-pit .count').all_text_contents()]


def shop_order(p, kind, only=False):
    groups=KINDS if kind=='all' else [kind]
    # Source order is the original catalog order, including equal-price ties.
    expected=[x['id'] for k in groups for x in sorted([x for x in FIXTURE if x['kind']==k],key=lambda x:(x['price']==0,x['price']))]
    rows=p.locator('.shop-grid').evaluate('''g=>[...g.children].map(x=>({id:x.dataset.shopItem||null,kind:x.dataset.itemKind||null,heading:x.dataset.shopCategory||null,label:x.textContent,price:x.hasAttribute('data-price')?Number(x.dataset.price):null,disabled:x.querySelector('.shop-buy')?.disabled??null}))''')
    cards=[x for x in rows if x['id']]
    if only:
        # caller compares against the independently observed enabled items in the unfiltered list
        assert all(x['disabled'] is False for x in cards)
    else:assert [x['id'] for x in cards]==expected,(kind,rows,expected)
    if kind=='all':
        present=list(dict.fromkeys(x['kind'] for x in cards))
        assert [x['heading'] for x in rows if x['heading']]==present
        assert present==[k for k in KINDS if k in present]
        current=None
        for x in rows:
            if x['heading']:
                current=x['heading'];assert x['label']==LABELS[KINDS.index(current)]
            if x['id']:assert x['kind']==current,(x,current)
    else:assert all(x['kind']==kind for x in cards)
    for k in groups:
        part=[x for x in cards if x['kind']==k]
        assert [x['price'] for x in part]==sorted([x['price'] for x in part],key=lambda n:(n is None,n or 0))
        assert [x['id'] for x in part]==[i for i in expected if i in {x['id'] for x in part}]
    return cards


def setup(p, env, side, n=1, opponent=3):
    env.home(p);click(p,'じぶんで えらぶ',False);p.locator(f'[data-opponent="{opponent}"]').click();p.locator(f'[data-size="{n}"]').click();p.locator(f'[data-start-side="{side}"]').click()


def teacher_move(p):
    expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=20000)
    # Last source/landing classes are populated from the animation's actual plan.
    source=int(p.locator('.kid-pit.source .pit-number').text_content())
    landing=int(p.locator('.kid-pit.last .pit-number').text_content())
    text=p.locator('.coach-note').inner_text()
    m=re.search(r'もりの せんせいは (\d+)ばんから (\d+)こ。 さいごは (\d+)ばん',text)
    assert m and (int(m[1]),int(m[3]))==(source,landing),text
    assert 8<=source<=13 and (source-1+int(m[2]))%14+1==landing,text
    return source,landing


def run():
    env=KidsBrowser('--bridge' in sys.argv)
    stored={'sound':False,'speed':'instant','speedVersion':2,'teacherMet':True,'bonusStars':800,'owned':['ribbon'],'paid':{'ribbon':2}}
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,h,label in [(390,844,'phone390'),(1366,657,'pc1366')]:
                p=b.new_page(viewport={'width':w,'height':h},reduced_motion='reduce',accept_downloads=True)
                env.boot(p,stored=stored)
                click(p,'ショップ',False);screen(p,'shop')
                for kind in ['all',*KINDS]:
                    p.locator(f'[data-shop-kind="{kind}"]').click()
                    cards=shop_order(p,kind)
                    if kind=='all':
                        top(p);shot(p,label,'shop_all_top');shot(p,label,'shop_all_full',True)
                        p.locator('.shop-item').last.scroll_into_view_if_needed();shot(p,label,'shop_all_bottom')
                    enabled=[x['id'] for x in cards if not x['disabled']]
                    p.locator('[data-shop-filter="buyable"]').click();assert [x['id'] for x in shop_order(p,kind,True)]==enabled
                    p.locator('[data-shop-filter="buyable"]').click();env.balances(p)
                env.child_text(p);print('PASS',label,'43 shop items, headings, category/price/ties/gifts, buyable filters, unchanged balances',flush=True)
                env.home(p);p.locator('#parent').click();screen(p,'parent')
                assert not p.get_by_role('button',name='もじを ひらく',exact=True).count()
                field=p.get_by_label('うつす きろく',exact=True);expect(field).to_be_hidden()
                p.evaluate('''()=>{Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>{window.__record=text}},configurable:true});document.execCommand=()=>{throw Error('should not use fallback')}}''')
                click(p,'もじを コピーする');expect(p.locator('.transfer-status')).to_contain_text('コピーしたよ');expect(field).to_be_hidden();data=p.evaluate('window.__record');assert json.loads(data)['version']==3
                p.locator('.record-transfer').evaluate('e=>e.scrollIntoView({block:"start"})');shot(p,label,'transfer_normal')
                # Legacy copy success is also hidden, not treated as a failure.
                p.evaluate('''()=>{Object.defineProperty(navigator,'clipboard',{value:undefined,configurable:true});document.execCommand=()=>{window.__legacyRecord=document.activeElement.value;return true}}''')
                click(p,'もじを コピーする');expect(field).to_be_hidden();assert p.evaluate('window.__legacyRecord')==data
                p.evaluate('''()=>{Object.defineProperty(navigator,'clipboard',{value:{writeText:()=>Promise.reject(Error('denied'))},configurable:true});document.execCommand=()=>false}''')
                click(p,'もじを コピーする');expect(field).to_be_visible();assert field.input_value()==data
                assert field.evaluate('e=>document.activeElement===e&&e.selectionStart===0&&e.selectionEnd===e.value.length')
                expect(p.locator('.transfer-status')).to_contain_text('もじを えらんだよ');p.locator('.record-transfer').evaluate('e=>e.scrollIntoView({block:"start"})');shot(p,label,'transfer_denied')
                p.evaluate('''()=>Object.defineProperty(navigator,'clipboard',{value:{writeText:async()=>{}},configurable:true})''');click(p,'もじを コピーする');expect(field).to_be_hidden()
                env.balances(p);print('PASS',label,'modern and legacy clipboard success hidden, denied selection, failure -> success',flush=True)
                setup(p,env,'first');click(p,'はじめる！');expect(p.locator('.kid-pit.playable').first).to_be_enabled();board(p);assert ring(p)==[1]*6+[0]+[1]*6+[0];top(p);shot(p,label,'board_first')
                setup(p,env,'second');expect(p.locator('.teacher-setup-note')).to_have_attribute('data-mode','exact');click(p,'はじめる！');source,landing=teacher_move(p);board(p);top(p);shot(p,label,'board_second');p.locator('.coach-note').scroll_into_view_if_needed();shot(p,label,'teacher_move')
                env.child_text(p);print('PASS',label,'fixed numbering and teacher source/landing',source,landing,flush=True)
                # Two-person mode keeps the first player below, even when the upper player moves.
                setup(p,env,'first',opponent=0);click(p,'ふたりで あそぶ');p.locator('[data-size="1"]').click();click(p,'はじめる！');board(p);p.locator('[data-slot="0"]').click();expect(p.locator('[data-slot="7"].playable')).to_be_enabled();board(p);p.locator('[data-slot="7"]').click();expect(p.locator('.coach-note')).to_contain_text('8ばんから 1こ。 さいごは 9ばん');board(p);shot(p,label,'friend_upper')
                practice(p,env,'あそびかた');screen(p,'lesson');board(p);expect(p.locator('.lesson-copy').first).to_contain_text('2ばんから');top(p);shot(p,label,'lesson');p.locator('[data-slot="1"]').click();click(p,'つぎへ');board(p);top(p);shot(p,label,'lesson_goal')
                practice(p,env,'さいごは どこ？');screen(p,'count-practice');board(p);top(p);shot(p,label,'count_practice')
                practice(p,env,'4こずつの はじめの れんしゅう');p.locator('[data-opening-side="first"]').click();board(p);click(p,'ヒント');expect(p.locator('.opening-copy')).to_contain_text('3ばん');top(p);shot(p,label,'opening_first');p.locator('[data-slot="2"]').click();expect(p.locator('.opening-trace')).to_contain_text('3ばん')
                practice(p,env,'4こずつの はじめの れんしゅう');p.locator('[data-opening-side="second"]').click();board(p);reply=p.locator('[data-reply="3"]');expect(reply).to_have_text('10ばん');top(p);shot(p,label,'opening_second');reply.click();expect(p.locator('.opening-trace')).to_contain_text('10ばん');p.locator('[data-reply="5"]').click();expect(p.locator('.opening-trace')).to_contain_text('10ばん → 12ばん');board(p);shot(p,label,'opening_history')
                practice(p,env,'かてる て クイズ');p.locator('[data-puzzle-index="0"]').click();board(p);click(p,'ヒント');expected=PUZZLES[0]['displayWins'];assert list(map(int,p.locator('.kid-pit.marked .pit-number').all_text_contents()))==expected;top(p);shot(p,label,'quiz')
                # At least one question whose verified winning move passes to the opponent.
                reader=Reader(ROOT/'site/data');idx,hole=next((i,a['hole']-1) for i,q in enumerate(PUZZLES[:40]) for a in reader.actions(tuple(q['board'])) if a['value']==1 and not sow(tuple(q['board']),a['hole']-1)[1] and sum(sow(tuple(q['board']),a['hole']-1)[0][:6]) and sum(sow(tuple(q['board']),a['hole']-1)[0][6:]))
                practice(p,env,'かてる て クイズ');p.locator(f'[data-puzzle-index="{idx}"]').click();p.locator(f'[data-slot="{hole}"]').click();click(p,'この ての さきを みる');expect(p.locator('[data-continuation-reply]').first).to_be_visible();board(p);assert all(int(x.inner_text().split('ばん')[0])==int(x.get_attribute('data-continuation-reply'))+8 for x in p.locator('[data-continuation-reply]').all());top(p);shot(p,label,'quiz_reply')
                practice(p,env,'こつ カード');p.locator('[data-tip="reply4"]').click();board(p);expect(p.locator('.lesson-copy').first).to_contain_text('10ばん → 11ばん');top(p);shot(p,label,'tip_reply');env.child_text(p);p.close()
                q=b.new_page(viewport={'width':w,'height':h},reduced_motion='reduce');env.boot(q,stored=stored,offline=True);setup(q,env,'first',n=3);expect(q.locator('.teacher-setup-note')).to_contain_text('こたえを よめない');expect(q.locator('[data-opponent="3"] .choice-reward')).to_be_hidden();top(q);shot(q,label,'offline_setup');click(q,'はじめる！');expect(q.locator('.teacher-note')).to_have_attribute('data-mode','approximate');expect(q.locator('.teacher-note')).to_contain_text('こたえを よめない');expect(q.locator('.round-reward')).to_be_hidden();board(q);env.child_text(q);q.locator('.teacher-note').scroll_into_view_if_needed();shot(q,label,'offline_game');q.close()
                print('PASS',label,'friend, lessons, both opening seats, quiz and reply, tips, offline teacher wording/reward',flush=True)
            assert not env.errors,env.errors
            b.close()
    finally:env.close()


if __name__=='__main__':run()
