"""Notebook continuation, rewards, independent filter styling and geometry.
Run with normal HTTP/storage by default; --bridge is the existing restricted-host adapter.
"""
import json
import os
import re
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT
from kids_visual_support import visual_check
from webdata import Reader

OUT = ROOT/'evidence/r30/screens'
NEXT = 'つぎの もんだいへ'
BACK = 'ノートへ もどる'
SIZES = [(320,568), (390,844), (412,839), (1366,768)]


def cases():
    reader = Reader(ROOT/'site/data')
    puzzles = json.loads((ROOT/'site/content/kids-puzzles.json').read_text(encoding='utf-8'))['puzzles']
    out = []
    for q in puzzles:
        actions = reader.actions(tuple(q['board']))
        wins = [a['hole']-1 for a in actions if a['value']==1]
        losses = [a['hole']-1 for a in actions if a['value']==0]
        if wins and losses and not any(note['board']==q['board'] for note,_ in out):
            out.append(({'board':q['board'], 'hole':losses[0]},wins[0]))
        if len(out)==4:
            return out
    raise AssertionError('need four distinct certified notes')


def click(p,label):
    p.get_by_role('button',name=label,exact=True).click()


def practice(p,h,label):
    h.home(p)
    p.get_by_role('button',name='れんしゅう あそびかた・クイズ').click()
    p.get_by_role('button',name=label,exact=False).click()


def screen(p,name):
    expect(p.locator('#kids')).to_have_attribute('data-screen',name)


def selected(p,name):
    screen(p,'notebook')
    for value in ('pending','solved'):
        expect(p.locator(f'[data-note-filter={value}]')).to_have_attribute('aria-pressed',str(value==name).lower())


MEASURE='''e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {width:r.width,height:r.height,x:r.x,y:r.y,right:r.right,font:s.fontSize,weight:s.fontWeight,bg:s.backgroundColor,color:s.color,outline:s.outlineStyle,shadow:s.boxShadow,hit:e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}}'''


def geometry(p,selector):
    loc=p.locator(selector)
    assert loc.count()>0
    for el in loc.all():el.scroll_into_view_if_needed()
    def check():
        metrics=loc.evaluate_all('(es)=>es.map('+MEASURE+')')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth && document.body.scrollWidth<=innerWidth')
        for m in metrics:
            assert m['width']>=44 and m['height']>=44 and m['x']>=0 and m['right']<=p.viewport_size['width']+.1 and m['hit'],m
        return metrics
    return visual_check(p,check)


def same_row(metrics):
    assert all(abs(x['y']-metrics[0]['y'])<1 for x in metrics),metrics


def filter_geometry(p):
    metrics=geometry(p,'.note-filters button');same_row(metrics)
    pending,solved=metrics
    assert pending['width']>solved['width'] and float(pending['font'][:-2])>float(solved['font'][:-2]) and int(pending['weight'])>int(solved['weight']),metrics
    return metrics


def finish(p,has_next):
    buttons=p.locator('.note-finish button')
    expect(buttons).to_have_text([NEXT,BACK] if has_next else [BACK])
    expect(p.locator('.note-finish .primary-action')).to_have_text(NEXT if has_next else BACK)
    expect(p.locator('.kid-pit.playable')).to_have_count(0)
    metrics=geometry(p,'.note-finish button')
    if has_next:
        same_row(metrics)
        assert metrics[0]['width']>metrics[1]['width'] and metrics[0]['bg']!=metrics[1]['bg'],metrics
    return metrics


def shot(p,w,name):
    if w not in (390,1366):return
    p.evaluate('scrollTo(0,0)')
    p.screenshot(path=str(OUT/f'{w}_{name}.png'),full_page=True,animations='disabled')


def board(p,note):
    screen(p,'note-puzzle')
    expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=20000)
    ring=list(map(int,p.locator('.kid-pit .count').all_text_contents()))
    assert ring[:6]+ring[7:13]==note['board'],ring
    expect(p.locator('.kid-pit.last')).to_have_attribute('data-slot',str(note['hole']))


def verify_quiz(p,h):
    practice(p,h,'かてる て クイズ');screen(p,'quiz-list')
    expect(p.locator('[data-quiz-level]')).to_have_count(3)
    assert p.locator('.quiz-levels.note-filters').count()==0
    # Compare computed quiz style with the R30-only rules removed from CSSOM.
    # The preceding stylesheet bytes are also compared to the supplied base at packaging.
    result=p.evaluate('''()=>{const read=()=>Array.from(document.querySelectorAll('[data-quiz-level]'),e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect();return [r.width,r.height,s.fontSize,s.fontWeight,s.backgroundColor,s.borderColor,s.boxShadow,s.outlineStyle]});const before=read(),saved=[];for(const sheet of document.styleSheets){for(let i=sheet.cssRules.length-1;i>=0;i--){const r=sheet.cssRules[i];if(r.selectorText?.startsWith('.note-filters')||r.selectorText?.startsWith('.note-finish')){saved.push([sheet,i,r.cssText]);sheet.deleteRule(i)}}}const after=read();for(const [s,i,t] of saved.reverse())s.insertRule(t,i);return {before,after,count:saved.length}}''')
    assert result['count']>0 and result['before']==result['after'],result
    p.locator('[data-quiz-level="2"]').click()
    expect(p.locator('[data-quiz-level="2"]')).to_have_attribute('aria-pressed','true')
    return result['before']


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    notes=cases();pending=[n for n,_ in notes[:3]];archive=[notes[3][0]]
    stored={'sound':False,'speed':'instant','speedVersion':2,'bonusStars':20,'wins':[2,1,0,0],
            'growth':{'petal':5},'memories':{'petal':{'practice':3,'games':4}},'food':{'berryFood':2},
            'badges':['puzzle:previous'],'practiceDone':['count:c01'],'notes':pending,'notesArchive':archive}
    h=KidsBrowser('--bridge' in sys.argv);rows=[]
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,height in SIZES:
                p=b.new_page(viewport={'width':w,'height':height},has_touch=w<500,reduced_motion='reduce')
                h.boot(p,stored=stored)
                # Persist once via a real UI action, to compare fully normalized records.
                p.locator('#sound').click();p.locator('#sound').click()
                initial=h.saved(p);assert initial['notes']==pending and initial['notesArchive']==archive
                practice(p,h,'みなおし ノート');selected(p,'pending')
                row={'width':w,'filters_pending':filter_geometry(p)};shot(p,w,'menu')
                p.locator('[data-note-filter=solved]').click();selected(p,'solved')
                row['filters_solved']=filter_geometry(p)
                # A completed problem offers only return even while pending notes exist.
                p.locator('.note-item').first.click();board(p,archive[0]);p.locator(f'[data-slot="{notes[3][1]}"]').click()
                expect(p.locator('.game-message')).to_contain_text('せいかい！ もういちど たしかめられたね！')
                row['replay']=finish(p,False);shot(p,w,'solved_replay');assert h.saved(p)==initial
                click(p,BACK);selected(p,'solved');p.locator('[data-note-filter=pending]').click();selected(p,'pending')
                expect(p.locator('.note-item')).to_have_count(3)
                # Incorrect answer preserves the entire record and controls.
                p.locator('.note-item').first.click();board(p,pending[0]);p.locator(f'[data-slot="{pending[0]["hole"]}"]').click()
                expect(p.locator('.game-message')).to_contain_text('おしい！');assert h.saved(p)==initial
                click(p,'ヒント');expect(p.locator(f'[data-slot="{notes[0][1]}"]')).to_have_class(re.compile('marked'))
                for i in range(3):
                    board(p,pending[i]);p.locator(f'[data-slot="{notes[i][1]}"]').click()
                    expect(p.locator('.game-message')).to_contain_text('★1こ ゲット！')
                    state=h.saved(p);h.balances(p)
                    assert state['bonusStars']==initial['bonusStars']+i+1
                    assert state['notes']==pending[i+1:] and state['notesArchive']==archive+pending[:i+1]
                    assert state['growth'][state['avatar']]==initial['growth'][state['avatar']]+i+1
                    assert state['memories'][state['avatar']]['practice']==initial['memories'][state['avatar']]['practice']+i+1
                    assert set(state['practiceDone'])==set(initial['practiceDone'])|{'note:'+','.join(map(str,n['board'])) for n in pending[:i+1]}
                    for key in initial.keys()-{'bonusStars','notes','notesArchive','practiceDone','growth','memories'}:
                        assert state[key]==initial[key],key
                    m=finish(p,i<2)
                    if i==0:
                        row['remaining']=m;shot(p,w,'pending_remaining');click(p,BACK);selected(p,'pending');expect(p.locator('.note-item')).to_have_count(2);p.locator('.note-item').first.click()
                    elif i==1:click(p,NEXT)
                    else:
                        row['last']=m;shot(p,w,'pending_last');click(p,BACK);selected(p,'solved');expect(p.locator('.note-item')).to_have_count(4)
                # Replay newly completed problem, not just an imported archive.
                p.locator('.note-item').last.click();board(p,pending[-1]);p.locator(f'[data-slot="{notes[2][1]}"]').click();finish(p,False);assert h.saved(p)==state
                row['quiz']=verify_quiz(p,h);h.child_text(p);rows.append(row);p.close()
                print('PASS',w,'three pending notes, archive replay, reward and preservation, filters and quiz geometry',flush=True)
            b.close()
        assert not h.errors,h.errors
        (OUT.parent/'geometry.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    finally:h.close()


if __name__=='__main__':run()
