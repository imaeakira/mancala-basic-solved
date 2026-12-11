"""Actual browser UI with intercepted navigation bridged to real local HTTP Range server."""
import sys,threading,shutil,os,json,tempfile,urllib.request,urllib.error,urllib.parse,re
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
from webdata import Reader
from playwright.sync_api import sync_playwright,expect

class Quiet(Handler):
    def log_message(self,*args):pass

def run():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();local_url=f'http://127.0.0.1:{server.server_port}/'; bridged='--bridge' in sys.argv
    responses=[]
    def boot(page,hash_=''):
        if not bridged:
            page.on('response',lambda r:responses.append((r.url,r.status)))
            page.goto(local_url+'adult.html'+hash_);return
        # Browser navigation is blocked in this sandbox. Inject the exact module
        # bodies into about:blank, and pass fetches through the real Range server.
        def bridge(path,headers):
            target=urllib.parse.urljoin(local_url,path)
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
            except urllib.error.HTTPError as e:r=e
            with r:
                responses.append((target,r.status));return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
        page.expose_function('__http',bridge)
        html=(ROOT/'site/adult.html').read_text(encoding='utf-8');html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'site/style.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="app.mjs"></script>','')
        page.set_content(html);page.evaluate("window.fetch=async (path,options={})=>{if(window.__failIdx&&path.endsWith('.idx'))throw Error('offline');const r=await window.__http(path,options.headers||{});return new Response(Uint8Array.from(r.body),{status:r.status,headers:r.headers})}")
        if hash_:page.evaluate('(h)=>location.hash=h',hash_)
        code='\n'.join(re.sub(r'^import .*?;\s*$', '',(ROOT/'site'/name).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for name in ('model.mjs','data.mjs','ai.mjs','config.mjs','app.mjs'))
        page.add_script_tag(content=code)
    try:
        with sync_playwright() as pw:
            chromium=os.environ.get('CHROMIUM') or shutil.which('chromium') or shutil.which('chromium-browser');b=pw.chromium.launch(executable_path=chromium,headless=True,args=['--no-sandbox'])
            p=b.new_page(viewport={'width':1280,'height':900},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
            boot(p);expect(p.locator('#coverage')).to_be_hidden();expect(p.locator('#coverage')).to_have_text('');p.locator('nav [data-tab=learn]').click();expect(p.locator('nav [data-tab=learn]')).to_have_attribute('aria-current','page');expect(p.locator('h1')).to_contain_text('ルール');p.locator('[data-slot="0"]').click();expect(p.locator('.status')).to_contain_text('そこでは');expect(p.locator('.board.sowing')).to_have_count(0);p.get_by_role('button',name='もう一度',exact=True).click();p.locator('[data-slot="4"]').click();expect(p.locator('.status')).to_contain_text('正解');p.get_by_role('button',name='3. 相手のゴール').click();p.locator('[data-slot="13"]').click();expect(p.locator('.status')).to_contain_text('もう一度同じ人の番');print('PASS lesson (own/opponent goals)')
            p.locator('nav [data-tab=play]').click();p.get_by_role('button',name='途中盤面から開始').click();p.get_by_role('button',name='ヒントを表示').click()
            # Random reachable start: compare the actual position with the unchanged local table.
            pits=p.locator('.board .pit').evaluate_all('xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)')
            acts=Reader(ROOT/'site/data').actions(pits)
            expect(p.locator('.actions .tag')).to_have_text(['勝ち' if a['value']==1 else '負け' for a in acts]);assert any(s==206 and u.endswith('.idx') for u,s in responses);assert any(s==206 and u.endswith('.dat') for u,s in responses);p.screenshot(path=str(ROOT/'evidence/play_desktop.png'),full_page=True)
            hole=acts[0]['hole'];p.locator(f'.board [data-slot="{hole-1}"]').click();expect(p.locator('.history span').first).to_contain_text(f'{hole}番');p.get_by_role('button',name='待った').click();expect(p.locator('.history')).to_contain_text('まだ手を選んでいません');print('PASS play, hints, actual 206, undo')
            # export + import a completed legal game with controlled start
            with p.expect_download() as dl:p.get_by_role('button',name='棋譜を書き出す').click()
            exported=json.loads(Path(dl.value.path()).read_text(encoding='utf-8'));assert exported['moves']==[] and len(exported['start'])==12
            record=dict(version=1,rules='mancala-basic-48',start=[0,0,0,0,0,1,1,0,0,0,0,0],initialTurn=0,human=0,moves=[6]);p.locator('input[type=file]').set_input_files({'name':'game.json','mimeType':'application/json','buffer':json.dumps(record).encode()});expect(p.locator('.meta strong')).to_contain_text('先手の勝ち');p.get_by_role('button',name='待った').click();expect(p.locator('.meta strong')).to_contain_text('あなた');print('PASS game record export/import/terminal')
            # exact puzzle with a known losing action; use practice import to start it
            data=json.loads((ROOT/'site/content/puzzles.json').read_text(encoding='utf-8'));q=data['puzzles'][0];bad=next(a['hole'] for a in q['actions'] if a['value']==0);good=q['winning'][0]
            p.locator('nav [data-tab=practice]').click();expect(p.locator('h1')).to_contain_text('勝ち筋練習');p.locator('input[type=file]').set_input_files({'name':'puzzle.json','mimeType':'application/json','buffer':json.dumps({**record,'start':q['board'],'moves':[]}).encode()});expect(p.locator('.status')).to_contain_text('読み込みました');p.locator(f'.board [data-slot="{bad-1}"]').click();expect(p.locator('.status')).to_contain_text('勝ち筋を失う');expect(p.locator('.history')).to_contain_text('まだ手を選んでいません');p.locator(f'.board [data-slot="{good-1}"]').click();expect(p.locator('.history')).to_contain_text(f'{good}番');print('PASS practice rejects losing move and accepts winning move')
            p.locator('nav [data-tab=puzzles]').click();expect(p.locator('h1')).to_contain_text('最善手クイズ');expect(p.locator('.puzzle-stage')).to_have_attribute('data-problem-id',q['id']);p.locator(f'.board [data-slot="{bad-1}"]').click();expect(p.locator('.status')).to_contain_text('負け');p.get_by_role('button',name='もう一度').click();expect(p.locator('.board [data-slot="0"]')).to_have_attribute('data-count',str(q['board'][0]));p.locator(f'.board [data-slot="{good-1}"]').click();expect(p.locator('.status')).to_contain_text('正解');p.get_by_role('button',name='次の問題').click();expect(p.locator('.puzzle-stage')).not_to_have_attribute('data-problem-id',q['id']);print('PASS puzzle wrong/right/next')
            p.locator('nav [data-tab=research]').click();p.get_by_role('button',name='練習用の盤面').click();expect(p.locator('.actions .tag').first).to_be_visible();p.get_by_role('spinbutton',name='手番側の穴1番').fill('49');p.get_by_role('button',name='この盤面を調べる').click();expect(p.locator('.losstext').first).to_be_visible();expect(p.get_by_text('合計48以下にしてください')).to_be_visible();p.get_by_role('button',name='手順探索').click();p.get_by_label('探索の開始盤面').select_option('sample-tree');p.get_by_role('button',name='選んだ盤面から探索').click();expect(p.locator('.actions .tag').first).to_be_visible();p.locator('.actions button').first.click();expect(p.get_by_text('深さ 1手（4手まで事前に用意）',exact=False)).to_be_visible();p.get_by_role('button',name='1手戻る').click();expect(p.get_by_text('深さ 0手（4手まで事前に用意）',exact=False)).to_be_visible();print('PASS edit/invalid board/tree navigation')
            p.locator('nav [data-tab=results]').click();expect(p.locator('#result-population .result-reachable-table tbody tr')).to_have_count(6);expect(p.locator('#result-population .result-reachable-table tbody tr').first).to_contain_text('48石');expect(p.locator('#result-population .result-reachable-table tbody tr').first.locator('td').first).to_have_text('12');expect(p.locator('#result-first .result-first-choice')).to_have_count(10);print('PASS research statistics')
            # Fresh context: deliberate Range failure, then manual recovery, no false loss.
            x=b.new_page(viewport={'width':390,'height':844});x.on('pageerror',lambda e:errors.append(str(e)));
            if not bridged:x.route('**/*.idx',lambda r:r.abort())
            boot(x,'#research');
            if bridged:x.evaluate('window.__failIdx=true')
            x.get_by_role('button',name='練習用の盤面').click();expect(x.get_by_text('表を読めません',exact=False).first).to_be_visible();expect(x.locator('.actions .tag').first).to_have_text('未確認');
            if bridged:x.evaluate('window.__failIdx=false')
            else:x.unroute('**/*.idx')
            x.get_by_role('button',name='再取得').click();expect(x.locator('.actions .tag').first).not_to_have_text('未確認');x.locator('nav [data-tab=play]').click();x.get_by_role('button',name='途中盤面から開始').click();x.get_by_role('button',name='ヒントを表示').click();expect(x.locator('.actions .tag').first).not_to_have_text('未確認');assert x.evaluate('document.documentElement.scrollWidth <= innerWidth');x.screenshot(path=str(ROOT/'evidence/play_mobile.png'),full_page=True);print('PASS Range failure/retry, 390px mobile layout')
            assert not errors,errors;b.close();print('BROWSER PASS: 8 scenarios, no page errors')
    finally:server.shutdown();server.server_close();thread.join()
if __name__=='__main__':run()
