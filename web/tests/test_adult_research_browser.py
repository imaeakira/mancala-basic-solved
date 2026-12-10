"""Adult research results: real UI and real local Range reads; --bridge in restricted sandboxes."""
import json, re, sys, threading, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect
from test_adult_visual_browser import launch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
from model import sow,terminal,INITIAL
from webdata import Reader
OUT=ROOT/'evidence/adult_r10/research_regression'
BRIDGE='--bridge' in sys.argv

class Quiet(Handler):
    def log_message(self,*args):pass

def expected_ring(board,turn,goals):
    return list(board[:6])+[goals[turn]]+list(board[6:])+[goals[1-turn]]

def run():
    OUT.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')))
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    url=f'http://127.0.0.1:{server.server_port}/'; errors=[]; reads=[]
    data=json.loads((ROOT/'site/content/research.json').read_text(encoding='utf-8'))
    publication=json.loads((ROOT/'site/content/research-publication.json').read_text(encoding='utf-8'))
    q=json.loads((ROOT/'site/content/puzzles.json').read_text(encoding='utf-8'))['puzzles'][0]
    fixture=Reader(ROOT/'site/data')
    def boot(p,tab='learn',complete=False):
        p.on('pageerror',lambda e:errors.append(str(e)))
        if not BRIDGE:
            p.on('request',lambda r:reads.append(r.url))
            if complete:
                def confirmed(route):
                    response=route.fetch();d=response.json();d['verification']={'status':'complete','manifest_sha256':d['manifest'],'positions':d['positions'],'evidence':'試験用の確認済み記録'};route.fulfill(response=response,json=d)
                p.route('**/research.json',confirmed)
            p.goto(url+'adult.html#'+tab);return
        def http(path,headers):
            target=urllib.parse.urljoin(url,path);assert target.startswith(url),target;reads.append(target)
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
            except urllib.error.HTTPError as e:r=e
            with r:
                body=r.read()
                if complete and path.endswith('/research.json'):
                    d=json.loads(body);d['verification']={'status':'complete','manifest_sha256':d['manifest'],'positions':d['positions'],'evidence':'試験用の確認済み記録'};body=json.dumps(d).encode()
                return dict(status=r.status,headers=dict(r.headers.items()),body=list(body))
        p.expose_function('__http',http)
        html=(ROOT/'site/adult.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'site/style.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="app.mjs"></script>','')
        p.set_content(html);p.evaluate(r'''tab=>{location.hash=tab;window.fetch=async(path,opt={})=>{const r=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(r.body),{status:r.status,headers:r.headers})}}''',tab)
        code='\n'.join(re.sub(r'^import .*?;\s*$', '',(ROOT/'site'/n).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','app.mjs'))
        p.add_script_tag(content=code)
    def go(p,t):p.locator(f'nav [data-tab={t}]').click();expect(p.locator(f'nav [data-tab={t}]')).to_have_attribute('aria-current','page')
    def snap(board):return board.locator('[data-slot]').evaluate_all('xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)')
    def assert_path(p,path):
        board=INITIAL;turn=0;goals=[0,0]
        for h in path:
            board,same,_,g=sow(board,int(h)-1);goals[turn]+=g[0];goals[1-turn]+=g[1];turn=turn if same else 1-turn
        expect(p.locator('#result-opening .result-opening-view')).to_have_attribute('data-depth',str(len(path)));expect(p.locator('#result-opening .result-path')).to_contain_text(f'{len(path)}着手')
        assert snap(p.locator('#result-opening .board'))==expected_ring(board,turn,goals)
        return board,turn,goals
    def no_overflow(p):assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),p.evaluate('document.documentElement.scrollWidth')
    def shot(p,selector,name):
        p.locator(selector).evaluate('e=>e.scrollIntoView({block:"start"})');p.screenshot(path=str(OUT/(name+'.png')),animations='disabled')
    try:
        with sync_playwright() as pw:
            b=launch(pw);p=b.new_page(viewport={'width':1366,'height':900},reduced_motion='reduce');boot(p)
            expect(p.locator('#coverage')).to_be_hidden();expect(p.locator('#coverage')).to_have_text('');assert not any(u.endswith('/research.json') for u in reads)
            go(p,'results');expect(p.locator('#result-first h2')).to_have_text('1. 初期盤面は先手の勝ち');expect(p.locator('.result-first-choice')).to_have_count(10);expect(p.locator('.result-first-choice.is-win')).to_have_count(2);assert sum(u.endswith('/research.json') for u in reads)==1
            first=p.locator('#result-first');opening=p.locator('#result-opening');assert_path(p,'');first.get_by_role('button',name='3 → 5 先手 勝ち').click();board,turn,goals=assert_path(p,'35');expect(opening.locator('.status')).to_contain_text('先手が勝つ');assert opening.get_by_label('木の範囲').input_value()=='strategy';assert opening.locator('.result-branch:enabled').count()==6
            first.get_by_role('button',name='3 → 6 先手 勝ち').click();assert_path(p,'36');expect(opening.get_by_label('木の範囲')).to_have_value('strategy');expect(opening.locator('.result-branch:enabled')).to_have_count(6)
            opening.get_by_role('button',name='1手戻る').click();assert_path(p,'3');expect(opening.locator('.result-branch:enabled')).to_have_count(2);opening.locator('.result-branch[data-hole="5"]:enabled').click();assert_path(p,'36');opening.locator('.result-branch:enabled').first.click();assert_path(p,'361');opening.locator('.result-branch[data-hole="4"]:enabled').click();assert_path(p,'3615');opening.locator('.result-branch:enabled').first.click();assert_path(p,'36151');expect(opening.locator('.result-opening-view')).to_have_attribute('data-source','prepared');assert opening.locator('.result-branch:enabled').count()>0
            print('PASS lazy load, first-turn outcomes, exact boards, all replies and prepared depth remains playable')
            first.get_by_role('button',name='3 → 5 先手 勝ち').click();assert_path(p,'35');opening.get_by_role('button',name='先手側で続きを体験').click();expect(p.locator('.puzzle-stage')).to_have_attribute('data-problem-id','研究：3 → 5');expect(p.locator('.puzzle-evaluation')).to_contain_text('あなたが勝てる');assert snap(p.locator('.puzzle-stage .board'))==expected_ring(board,turn,goals);p.get_by_role('button',name='1手進む').click();expect(p.locator('.puzzle-history span')).to_have_count(1);expect(p.locator('.puzzle-unavailable')).to_be_visible();expect(p.locator('.puzzle-evaluation')).to_contain_text('未確認');expect(p.get_by_role('button',name='最後まで自動で進める')).to_be_disabled();p.get_by_role('button',name='1手戻る').click();expect(p.locator('.puzzle-evaluation')).to_contain_text('あなたが勝てる');p.get_by_role('button',name='研究結果へ戻る').click();expect(first).to_be_visible();assert sum(u.endswith('/research.json') for u in reads)==1;print('PASS start from known losing side, exact root, missing larger table pauses without guessing, return')
            heur=p.locator('#result-heuristics');expect(heur.locator('.result-rate-row')).to_have_count(9)
            for source,rows in data['accuracy'].items():
                heur.get_by_label('比べる盤の集め方').select_option(source);n=rows[0][0];heur.get_by_label('盤上の石数').fill(str(n));heur.get_by_label('盤上の石数').press('Tab');row=rows[0]
                assert heur.locator('.result-rate-label strong:last-child').all_text_contents()==[f'{x[1]*100:.1f}%' if x[1] is not None else '—' for x in row[4:-1]]+[f'{row[-1][0]*100:.1f}%' if row[-1][0] is not None else '—']
                expect(heur.locator('.result-trend tbody tr')).to_have_count(len(rows));expect(heur.locator('.result-sample')).to_contain_text(f'{row[3]:,}件')
            # Definitions precede all numbers; sources are separate, plain-language comparisons.
            assert heur.locator('.result-glossary').evaluate('e=>e.compareDocumentPosition(document.querySelector(".result-accuracy-view"))&Node.DOCUMENT_POSITION_FOLLOWING')
            expect(heur.locator('.result-glossary')).to_have_attribute('open','')
            heur.get_by_label('比べる盤の集め方').select_option('reach_uniform')
            count=heur.get_by_label('盤上の石数');count.fill('45');count.press('Tab')
            count.focus();count.press('ArrowRight');expect(count).to_have_value('46');expect(count).to_be_focused()
            count.press('ArrowLeft');expect(count).to_have_value('45')
            heur.get_by_role('button',name='石数を1つ増やす').click();expect(count).to_have_value('46')
            heur.get_by_role('button',name='石数を1つ減らす').click();expect(count).to_have_value('45')
            count.fill('48');count.press('Tab');expect(heur.get_by_role('button',name='石数を1つ増やす')).to_be_disabled()
            count.fill('43');count.press('Tab');expect(heur.get_by_role('button',name='石数を1つ減らす')).to_be_disabled()
            heur.get_by_label('比べる盤の集め方').select_option('endgame_all');expect(heur.locator('.result-source-note')).to_contain_text('初期盤面から到達可能かどうかを問わず')
            end=p.locator('#result-endgame');expect(end).to_contain_text('規則2　相手が次の手番で勝つ手を避ける')
            endrows=[r for r in data['endgame'] if r[1]]
            end.locator('.endgame-detail > summary').click()
            expect(end.locator('.result-endgame-table tbody tr')).to_have_count(len(endrows))
            for index,row in enumerate(endrows):
                cells=end.locator('.result-endgame-table tbody tr').nth(index)
                assert cells.locator('.result-count-rate > span').all_text_contents()==[f'{row[k]:,}' for k in (4,5,6)]
                assert cells.locator('.result-count-rate > small').all_text_contents()==[f'全体の{row[k]/row[1]*100:.1f}%' for k in (4,5,6)]
            expect(end.locator('.result-pattern-view')).to_have_count(0)
            pop=p.locator('#result-population');expect(pop.locator('.result-reachable-table tbody tr')).to_have_count(6)
            for index,row in enumerate(publication['reachable']):
                cells=pop.locator('.result-reachable-table tbody tr').nth(index)
                expect(cells.locator('th')).to_have_text(f'{row["stones"]}石')
                expect(cells.locator('td').first).to_have_text(f'{row["positions"]:,}')
                expect(cells.locator('.result-count-rate > span')).to_have_text(f'{row["wins"]:,}')
                expect(cells.locator('.result-count-rate > small')).to_have_text(f'{row["wins"]/row["positions"]*100:.1f}%')
            expect(pop).to_contain_text('終局 262件');expect(pop).to_contain_text('両陣は24・24')
            expect(pop.locator('.result-population-caveat')).to_contain_text('初期盤面から到達可能な局面はすべてこの中に含まれます')
            assert [r[0] for r in data['layers'] if r[0]<=42 and r[1]]==[int(t[:-1]) for t in pop.locator('.result-all-positions-table tbody th').all_text_contents()]
            verification=p.locator('#result-verification');expect(verification.locator('h2')).to_have_text('7. 模擬対局の先後比較')
            expect(verification.locator('.result-seat-table tbody tr')).to_have_count(len(data['seats']))
            expect(verification.locator('.result-checklist')).to_have_count(0)
            expect(p.locator('.results-host')).not_to_contain_text('.tsv')
            expect(verification).not_to_contain_text('SHA-256');expect(verification).not_to_contain_text('検査器')
            no_overflow(p);print('PASS four independent populations, exact rates, definitions, keyboard stone picker, rule percentages, reachable counts and public-facing verification')
            traps=p.locator('#result-mistakes');i=next(i for i,r in enumerate(data['examples']) if r[1]<=8);example=data['examples'][i];traps.get_by_label('例題').select_option(str(i));traps.get_by_role('button',name='答えを見る').click();expect(traps.locator('.status')).to_contain_text(f'{example[3]}番は負け');assert [a['hole'] for a in fixture.actions(example[2]) if a['value']]==example[4];traps.get_by_role('button',name='次の一手として試す').click();expect(p.locator('.puzzle-stage')).to_have_attribute('data-problem-id',f'研究：誤答例{i+1}');p.locator(f'.board [data-slot="{example[3]-1}"]').click();expect(p.locator('.puzzle-host .status').first).to_contain_text('不正解');
            # Let the exact opponent finish its reply; if nonterminal, auto-play the rest.
            p.wait_for_function("()=>document.querySelector('.puzzle-stage.finished')||!document.querySelector('.puzzle-stage .game-event.thinking')&&document.querySelector('.puzzle-navigation .primary:not(:disabled)')",timeout=20000)
            if not p.locator('.puzzle-stage.finished').count():p.get_by_role('button',name='最後まで自動で進める').click()
            expect(p.locator('.puzzle-stage.finished')).to_be_visible(timeout=30000);expect(p.locator('.puzzle-stage.finished .event-text')).to_have_text('相手の勝ち');print('PASS mistake: source agrees with local table; wrong move leads to loss')
            p.get_by_role('button',name='研究結果へ戻る').click();expect(first).to_be_visible()
            # Viewport-sized evidence for each part, with local board values and numeric graphs.
            heur.get_by_label('比べる盤の集め方').select_option('walk_mixed');heur.get_by_label('盤上の石数').fill('20');heur.get_by_label('盤上の石数').press('Tab')
            for width,height,label in [(1366,657,'pc'),(390,844,'phone')]:
                p.set_viewport_size({'width':width,'height':height});first.get_by_role('button',name='3 → 6 先手 勝ち').click();expect(opening).to_be_visible();no_overflow(p)
                # The results view is rebuilt on return from a puzzle. Open its
                # optional numerical details again before measuring or shooting.
                if end.locator('.endgame-detail').get_attribute('open') is None:
                    end.locator('.endgame-detail > summary').click()
                # Seven/six-row summaries fit as a whole: internal clipping must
                # never hide the last row or its percentage on a short desktop.
                for selector in ('.result-endgame-table', '.result-reachable-table'):
                    report=p.locator(selector).evaluate('t=>{const e=t.parentElement;return {scroll:e.scrollHeight,client:e.clientHeight}}')
                    assert report['scroll']<=report['client']+1,(width,selector,report)
                for id in ['first','opening','heuristics','endgame','mistakes','population','verification']:
                    shot(p,'#result-'+id,f'{label}_{id}')
                shot(p,'#result-heuristics .result-rate-chart',f'{label}_heuristics_rates');shot(p,'#result-endgame .result-endgame-table',f'{label}_endgame_rates');shot(p,'#result-population .result-reachable-table',f'{label}_population_reachable');shot(p,'#result-opening .result-branch-grid',f'{label}_opening_branches')
                if width==390:
                    dims=opening.locator('.board .pit').evaluate_all('xs=>xs.map(x=>({w:x.getBoundingClientRect().width,h:x.getBoundingClientRect().height}))');assert min(x['w'] for x in dims)>=44 and min(x['h'] for x in dims)>=44,dims
            # Original puzzle: after terminal, hint text must have inset and remain within viewport.
            go(p,'puzzles');expect(p.locator('.puzzle-stage')).to_have_attribute('data-problem-id',q['id']);p.locator(f'.board [data-slot="{q["winning"][0]-1}"]').click();p.wait_for_function("()=>document.querySelector('.puzzle-stage.finished')||!document.querySelector('.puzzle-stage .game-event.thinking')&&document.querySelector('.puzzle-navigation .primary:not(:disabled)')",timeout=20000)
            if not p.locator('.puzzle-stage.finished').count():p.get_by_role('button',name='最後まで自動で進める').click()
            expect(p.locator('.puzzle-stage.finished')).to_be_visible(timeout=30000);note=p.locator('.puzzle-hints > p.small');expect(note).to_contain_text('ヒントを表示すると');r=note.evaluate('e=>{let a=e.getBoundingClientRect(),b=e.parentElement.getBoundingClientRect();return {left:a.left,right:a.right,inset:a.left-b.left,vw:innerWidth}}');assert r['inset']>=10 and r['left']>=10 and r['right']<=r['vw']-10,r;no_overflow(p);shot(p,'.puzzle-hints','phone_puzzle_hint_after_terminal');print('PASS desktop/phone sections, 44px board, terminal hint inset',r)
            # Internal verification metadata must stay out of the reading UI, even
            # if the original data includes a complete record and long evidence text.
            x=b.new_page(viewport={'width':390,'height':844});boot(x,'results',complete=True)
            expect(x.locator('#result-verification h2')).to_have_text('7. 模擬対局の先後比較')
            expect(x.locator('#result-verification .result-checklist')).to_have_count(0)
            expect(x.locator('#result-verification')).not_to_contain_text('試験用の確認済み記録')
            expect(x.locator('#result-verification a')).to_have_attribute('href','https://github.com/imaeakira/mancala-basic-solved')
            x.close();print('PASS internal verification metadata remains hidden; public repository link retained')
            assert all(u.startswith(url) for u in reads),reads;assert not errors,errors;b.close();print('RESEARCH BROWSER PASS')
    finally:server.shutdown();server.server_close();worker.join()

if __name__=='__main__':run()
