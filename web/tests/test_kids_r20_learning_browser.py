"""R20 learning journeys, native Chrome or --bridge; all answers use bundled fixtures."""
from kids_visual_support import visual_check
import json
import os
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT
from model import sow


def run():
    env = KidsBrowser('--bridge' in sys.argv)
    puzzles = json.loads((ROOT/'site/content/kids-puzzles.json').read_text(encoding='utf-8'))['puzzles']
    tips = json.loads((ROOT/'site/content/kids-tips.json').read_text(encoding='utf-8'))['cards']
    opening = json.loads((ROOT/'site/content/kids-opening.json').read_text(encoding='utf-8'))

    def click(p, label):
        p.get_by_role('button', name=label, exact=True).click()

    def screen(p, name):
        expect(p.locator('#kids')).to_have_attribute('data-screen', name)

    def practice(p):
        env.home(p)
        p.get_by_role('button', name='れんしゅう あそびかた・クイズ').click()
        screen(p, 'practice')

    def balance(p):
        env.balances(p)
        return int(p.locator('#stars').inner_text().split()[-1])

    def ready(p):
        expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=15000)

    def solve_quiz(p):
        click(p, 'ヒント')
        p.locator('.kid-pit.marked').first.click()
        expect(p.locator('.game-message')).to_contain_text('せいかい')

    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox'])
            for w,h,label in [(390,844,'phone390'),(1366,657,'pc1366')]:
                p=b.new_page(viewport={'width':w,'height':h},reduced_motion='reduce')
                env.boot(p)
                # Each tutorial step has the same first-correct reward. Source holes
                # and the correct goal are both accepted for the predictive steps.
                practice(p)
                p.get_by_role('button', name='あそびかた 4つの ステップ').click()
                for i,hole in enumerate([1,4,0,5]):
                    old=balance(p)
                    p.locator(f'[data-slot="{hole}"]').click()
                    expect(p.locator('.game-message')).to_contain_text('★1こ')
                    assert balance(p)==old+1
                    if i<3: click(p,'つぎへ')
                assert 'lesson' in env.saved(p)['badges']
                assert env.saved(p)['growth']['petal']==4
                practice(p);p.get_by_role('button',name='あそびかた 4つの ステップ').click()
                p.locator('[data-slot="1"]').click();click(p,'つぎへ')
                p.locator('[data-slot="6"]').click();expect(p.locator('.game-message')).to_contain_text('ゴール')
                click(p,'つぎへ');p.locator('[data-slot="13"]').click();expect(p.locator('.game-message')).to_contain_text('ゴール')
                assert balance(p)==4
                print('PASS both source and goal answers, per-step reward, no repeated rewards',flush=True)

                # Numbered quiz list, levels, answered marker, only-unanswered, both directions.
                practice(p);p.get_by_role('button',name='かてる て クイズ',exact=False).click();screen(p,'quiz-list')
                expect(p.locator('[data-puzzle-index]')).to_have_count(40)
                env.screenshot(p,label+'_quiz_list',True)
                p.locator('[data-puzzle-index="23"]').click();screen(p,'puzzle');ready(p)
                click(p,'まえの もんだい');expect(p.locator('h1')).to_contain_text('9もんめ')
                click(p,'つぎの もんだい');expect(p.locator('h1')).to_contain_text('10もんめ')
                old=balance(p);solve_quiz(p);assert balance(p)==old+1
                assert 'puzzle:'+puzzles[23]['id'] in env.saved(p)['badges']
                env.screenshot(p,label+'_quiz_correct')
                click(p,'この ての さきを みる');screen(p,'quiz-continuation')
                env.screenshot(p,label+'_quiz_continuation')
                for _ in range(180):
                    if 'きみの かち' in p.locator('.game-message').inner_text():break
                    if p.locator('[data-continuation-reply]').count():
                        p.locator('[data-continuation-reply]').last.click()
                    else:
                        expect(p.get_by_role('button',name='ヒント',exact=True)).to_be_visible(timeout=15000)
                        click(p,'ヒント');p.locator('.kid-pit.marked').first.click()
                    p.wait_for_timeout(30)
                else:raise AssertionError('quiz continuation did not finish')
                assert balance(p)==old+1
                env.screenshot(p,label+'_quiz_continuation_end')
                click(p,'もんだいへ もどる');click(p,'もんだいの いちらん');screen(p,'quiz-list')
                expect(p.locator('[data-puzzle-index="23"]')).to_have_attribute('data-solved','true')
                p.locator('[data-quiz-filter=unsolved]').click();assert p.locator('[data-puzzle-index="23"]').count()==0
                p.locator('[data-puzzle-index="22"]').click();click(p,'つぎの もんだい');expect(p.locator('h1')).to_contain_text('11もんめ')
                click(p,'もんだいの いちらん');p.locator('[data-quiz-level="3"]').click();expect(p.locator('[data-puzzle-index="80"]')).to_have_count(1)
                print('PASS quiz numbered selection/filter/previous-next and exact interactive continuation',flush=True)

                # All 24 counting examples use the same true sow path and give +1/+1 once.
                practice(p);p.get_by_role('button',name='さいごは どこ？',exact=False).click();screen(p,'count-list')
                assert p.locator('[data-count-question]').count()==24
                old=balance(p)
                for i in range(24):
                    if i:click(p,'もんだいの いちらん')
                    p.locator(f'[data-count-question="{i}"]').click()
                    ring=[int(x) for x in p.locator('.kid-pit .count').all_text_contents()]
                    source=int(p.locator('.kid-pit.source').get_attribute('data-slot'))
                    board=ring[:6]+ring[7:13]
                    _,_,last,_=sow(tuple(board),source)
                    p.locator(f'[data-slot="{last}"]').click()
                    expect(p.locator('.game-message')).to_contain_text('せいかい')
                    assert balance(p)==old+i+1
                env.screenshot(p,label+'_counting')
                click(p,'もんだいの いちらん');p.locator('[data-count-question="23"]').click();p.locator(f'[data-slot="{last}"]').click();expect(p.locator('.game-message')).to_contain_text('せいかい');assert balance(p)==old+24
                print('PASS all 24 counting paths, first-correct rewards and retry without duplicate',flush=True)

                # Dedicated tip menu; last problem first cannot unlock the whole card.
                practice(p);p.get_by_role('button',name='こつ カード',exact=False).click();screen(p,'tips')
                env.screenshot(p,label+'_tips_menu',True)
                p.locator('[data-tip-question="trap:7"]').click();ready(p)
                p.locator(f'[data-slot="{tips["trap"][7]["wins"][0]}"]').click()
                expect(p.locator('.game-message')).to_contain_text('せいかい')
                assert env.saved(p)['tipProgress']['trap']==[7]
                assert 'tip48:trap' not in env.saved(p)['badges']
                click(p,'まえの もんだい');expect(p.locator('.review-info .lesson-copy').first).to_contain_text('7もんめ')
                click(p,'つぎの もんだい');expect(p.locator('.review-info .lesson-copy').first).to_contain_text('8もんめ')
                click(p,'こつの いちらん');screen(p,'tips')
                expect(p.locator('[data-tip=trap]')).to_contain_text('8もんの うち 1もん')
                p.locator('[data-tip-question="trap:0"]').click();ready(p)
                q=tips['trap'][0];wrong=next(i for i,n in enumerate(q['board'][:6]) if n and i not in q['wins'])
                p.locator(f'[data-slot="{wrong}"]').click();expect(p.locator('.tip-continue')).to_be_visible()
                def visual_read():
                    rectangles=p.locator('.tip-retry,.tip-continue').evaluate_all('(xs)=>xs.map(x=>({x:x.getBoundingClientRect().x,c:getComputedStyle(x).backgroundColor}))')
                    assert rectangles[0]['x']<=rectangles[1]['x']
                    assert rectangles[1]['c'] in ['rgb(255, 255, 255)','rgb(255, 253, 253)'],rectangles
                    return rectangles
                rectangles = visual_check(p, visual_read)
                env.screenshot(p,label+'_tip_retry')
                click(p,'やりなおす')
                for i,q in enumerate(tips['trap']):
                    ready(p);p.locator(f'[data-slot="{q["wins"][0]}"]').click();expect(p.locator('.game-message')).to_contain_text('せいかい')
                    if i<6:click(p,'つぎの もんだい')
                    elif i==6:
                        # Question 8 was already solved; the sticker is awarded here.
                        expect(p.locator('.actions-row .primary-action')).to_have_text('シールちょうへ')
                        click(p,'こつの いちらん');p.locator('[data-tip-question="trap:7"]').click()
                assert env.saved(p)['tipProgress']['trap']==list(range(8))
                assert 'tip48:trap' in env.saved(p)['badges']
                env.screenshot(p,label+'_tip_complete')
                print('PASS tips random access, saved 8-question progress, retry emphasis and whole-card completion',flush=True)

                # First opening keeps a winning route; second includes genuine losing
                # positions and purple resistance, then an actual opponent error.
                practice(p);p.get_by_role('button',name='4こずつの はじめの れんしゅう',exact=False).click();screen(p,'opening-menu')
                assert '3ばん' not in p.locator('[data-opening-side=first]').inner_text()
                assert p.locator('[data-opening-side=first] svg').count()==p.locator('[data-opening-side=second] svg').count()==1
                assert 'おぼえて' not in p.locator('#kids').inner_text()
                env.screenshot(p,label+'_opening_menu')
                p.locator('[data-opening-side=first]').click();ready(p);env.screenshot(p,label+'_opening_first')
                click(p,'ヒント');p.locator('.kid-pit.marked').first.click();expect(p.locator('.opening-trace')).to_contain_text('3ばん')
                p.locator('.back').click();p.locator('[data-opening-side=second]').click();screen(p,'opening-practice')
                p.locator('[data-reply="3"]').click();p.locator('[data-reply="5"]').click();ready(p)
                expect(p.locator('.game-message')).to_contain_text('ねばろう')
                click(p,'ヒント');assert p.locator('.board-wrap.resist').count()==1
                env.screenshot(p,label+'_opening_second')
                # Verify the highlighted holes against the exact tree's opponent reply counts.
                parent='35';node=opening['nodes'][parent];choices=[]
                for hole in range(6):
                    nxt=opening['nodes'].get(parent+str(hole+1))
                    if node['board'][hole] and nxt and nxt['seat']==1:choices.append((hole,len(nxt['wins'])))
                wanted=[hole for hole,count in choices if count==min(n for _,n in choices)]
                marks=[int(x) for x in p.locator('.kid-pit.marked').evaluate_all('(xs)=>xs.map(x=>x.dataset.slot)')]
                assert marks==wanted,(marks,wanted)
                p.locator('.kid-pit.marked').first.click()
                print('PASS symmetric opening choice and table-derived resistance in second-seat lesson',flush=True)
                env.balances(p)
                p.close()

            # Solve one remembered actual mistake, then reopen its archived copy.
            from webdata import Reader
            reader=Reader(ROOT/'site/data')
            found=None
            for q in puzzles:
                a=reader.actions(tuple(q['board']))
                wins=[x['hole']-1 for x in a if x['value']==1]
                losses=[x['hole']-1 for x in a if x['value']==0]
                if wins and losses:found={'board':q['board'],'hole':losses[0]};break
            assert found
            p=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce')
            env.boot(p,stored={'sound':False,'speed':'instant','speedVersion':2,'notes':[found]})
            practice(p);p.get_by_role('button',name='みなおし ノート',exact=False).click();screen(p,'notebook')
            p.locator('[data-note-index="0"]').click();ready(p);click(p,'ヒント');p.locator('.kid-pit.marked').first.click()
            expect(p.locator('.game-message')).to_contain_text('せいかい');assert balance(p)==1
            assert env.saved(p)['notes']==[] and env.saved(p)['notesArchive']==[found]
            expect(p.locator('.note-finish .primary-action')).to_have_text('ノートへ もどる');expect(p.locator('.note-finish button')).to_have_count(1)
            click(p,'ノートへ もどる');screen(p,'notebook');expect(p.locator('[data-note-filter=solved]')).to_have_attribute('aria-pressed','true');env.screenshot(p,'phone390_review_notebook')
            p.set_viewport_size({'width':1366,'height':657});env.screenshot(p,'pc1366_review_notebook')
            p.set_viewport_size({'width':390,'height':844})
            p.locator('[data-note-index="0"]').click();click(p,'ヒント');p.locator('.kid-pit.marked').first.click();assert balance(p)==1
            expect(p.locator('.note-finish .primary-action')).to_have_text('ノートへ もどる');expect(p.locator('.note-finish button')).to_have_count(1)
            print('PASS solved review notes retained and reopen without duplicate reward',flush=True)
            assert not env.errors,env.errors
            b.close()
    finally:
        env.close()


if __name__=='__main__':
    run()
