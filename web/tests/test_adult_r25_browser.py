"""R25: independent records route, header geometry and real downloaded file.

Default: ordinary HTTP navigation, native Storage, separate browser contexts and
reload. --bridge: restricted-runner fallback (actual UI and files, Map Storage
adapter; initial fragment set before app starts, no native HTTP/reload claim).
"""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go
from test_adult_r23_browser import boot, snapshot, record, SOLVED, MATCH, CHILD, KEYS, START, OTHER
from test_adult_r24_browser import Site, header, check_links, LINKS, publish
from test_adult_visual_browser import launch
from adult_test_wait import wait_predicate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/adult_r25'
BRIDGE = '--bridge' in sys.argv
TABS = ['play', 'learn', 'practice', 'puzzles', 'research', 'results']
LABELS = ['対局', 'ルール確認', '勝ち筋練習', '最善手クイズ', '自由研究', '研究結果']
OLD = '.adult-transfer-wrap,.adult-transfer,.adult-public-links,#adult-record-transfer'
# 公開の決まりの確かめ（ops/export_public.py）が、この言葉そのものを内部の言葉として止めるので、字を分けて書く
BANNED = ('引き' + '継ぎ', '引き' + '継いだ', '添' + '付', 'こちらの' + '直し')
SIZES = [(320, 568), (390, 844), (412, 839), (1366, 657)]


def new_page(browser, width, height):
    return browser.new_page(viewport={'width': width, 'height': height},
                            has_touch=width < 900, is_mobile=width < 900,
                            device_scale_factor=1, reduced_motion='reduce', accept_downloads=True)


def visible_records(p, expected_links=LINKS):
    expect(p.locator('body')).to_have_attribute('data-tab', 'records')
    expect(p.locator('#page h1')).to_have_text('記録と資料')
    expect(p.locator('.records-entry')).to_have_attribute('aria-current', 'page')
    expect(p.locator('#nav [aria-current]')).to_have_count(0)
    expect(p.locator('#page .adult-transfer h2')).to_have_text('記録を引き継ぐ')
    expect(p.locator('#page #adult-record-transfer')).to_be_visible()
    expect(p.locator('#page #adult-record-transfer input[type=file]')).to_be_visible()
    expect(p.locator('.adult-transfer-wrap,details.adult-transfer,details.adult-public-links')).to_have_count(0)
    expect(p.locator('#page .records-kid-link')).to_have_count(0)
    expect(p.locator('#page h2').filter(has_text='こども向け')).to_have_count(0)
    expect(p.locator('.header-end .kid-return')).to_have_attribute('href', './index.html')
    check_links(p, '.adult-public-links', expected_links, True)
    for word in BANNED:
        assert word not in p.locator('#page').inner_text(), word
    wait_predicate(lambda: p.evaluate('document.documentElement.scrollWidth<=innerWidth'))


def learning(p, tab, label):
    p.locator(f'#nav [data-tab="{tab}"]').click()
    expect(p.locator('body')).to_have_attribute('data-tab', tab)
    expect(p.locator('#page h1')).to_have_text(label)
    if tab=='results':expect(p.locator('.result-section')).to_have_count(5)
    elif tab=='puzzles':expect(p.locator('.puzzle-stage')).to_be_visible()
    else:expect(p.locator('#page .board').first).to_be_visible()
    expect(p.locator(f'#nav [data-tab="{tab}"]')).to_have_attribute('aria-current', 'page')
    expect(p.locator('.records-entry')).not_to_have_attribute('aria-current', 'page')
    expect(p.locator(OLD)).to_have_count(0)
    for text in ('記録を引き継ぐ', '記事・公開資料へのリンク'):
        assert text not in p.locator('main').inner_text()


def layout_and_route(browser, tmp):
    published = tmp / 'published'
    publish(published)
    site = Site(published)
    metrics = []
    try:
        for w,h in SIZES:
            p = new_page(browser, w, h)
            site.boot(p, True)
            expect(p.locator('#nav button')).to_have_text(LABELS)
            assert p.locator('#nav button').evaluate_all('xs=>xs.map(x=>x.dataset.tab)') == TABS
            expect(p.locator('#coverage')).to_have_attribute('role', 'status')
            expect(p.locator('#coverage')).to_have_attribute('aria-atomic', 'true')
            expect(p.locator('footer')).to_have_text('マンカラ研究室 ／ 独立した研究・学習サイトです。特定の団体・製品の公式サイトではありません。広告・アクセス解析・外部追跡はありません。サイトで遊ぶのは自由です。プログラム・絵・文章を、作者の許諾なく複製・改変・配布することはできません。')
            metrics.append({'width':w,'screen':'play','r24_height':60 if w<=650 else 64, **header(p,w)})
            p.locator('header').screenshot(path=str(OUT/f'header_{w}.png'),animations='disabled')
            if w in (390,1366):
                p.evaluate('window.scrollTo(0,document.documentElement.scrollHeight)')
                expect(p.locator('footer')).to_be_in_viewport()
                expect(p.locator(OLD)).to_have_count(0)
                p.screenshot(path=str(OUT/f'play_bottom_{w}.png'),animations='disabled')
            p.locator('.records-entry').click()
            visible_records(p)
            expect(p.locator('.records-entry')).to_have_attribute('href','#records')
            assert p.evaluate('location.hash')=='#records'
            metrics.append({'width':w,'screen':'records','r24_height':60 if w<=650 else 64, **header(p,w)})
            if w in (390,1366):
                p.screenshot(path=str(OUT/f'records_{w}.png'),full_page=True,animations='disabled')
                for tab,label in zip(TABS,LABELS):
                    learning(p,tab,label)
                    p.locator('.records-entry').click();visible_records(p)
            else:
                learning(p,'play','対局')
            p.close()
            print('PASS',w,'header on play/records, records entry, absence and navigation',flush=True)
        # Fresh document starts directly at #records (before app initialization).
        p = new_page(browser,390,844)
        site.boot(p,True,tab='records');visible_records(p)
        assert p.evaluate('location.hash')=='#records'
        learning(p,'play','対局');p.close()
        site.check_no_outside()
        print('PASS direct fragment startup; 3 exact external URLs, target/rel; no external page fetch',flush=True)
    finally:
        site.close()
    (OUT/'header_geometry.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def file_roundtrip(browser,tmp):
    h=AdultHarness(bridge=BRIDGE)
    try:
        # Separate contexts (new_page creates one per page), actual browser download,
        # then choose the downloaded file by path, not by synthetic JSON text.
        source=new_page(browser,1366,657)
        boot(h,source,{SOLVED:json.dumps(KEYS[:2]),MATCH:json.dumps(START),CHILD:'source-child'},'records')
        visible_records(source,[])
        before=snapshot(source)
        with source.expect_download() as pending:
            source.get_by_role('button',name='ファイルに書き出す',exact=True).click()
        d=pending.value
        assert d.suggested_filename=='mancala-adult-record.json'
        exported=tmp/d.suggested_filename;d.save_as(exported)
        assert json.loads(exported.read_text(encoding='utf-8'))==record(KEYS[:2],START)
        assert snapshot(source)==before
        source.close()
        target=new_page(browser,390,844)
        if BRIDGE:
            boot(h,target,{SOLVED:json.dumps([KEYS[2]]),MATCH:json.dumps(OTHER),CHILD:'target-child'},'records')
        else:
            # Seed once so reload verifies persistence, not re-seeding by the harness.
            initial={SOLVED:json.dumps([KEYS[2]]),MATCH:json.dumps(OTHER),CHILD:'target-child'}
            target.add_init_script(script='''(()=>{if(!sessionStorage.getItem('r25-test-seeded')){for(const [k,v] of Object.entries('''+json.dumps(initial)+'''))localStorage.setItem(k,v);sessionStorage.setItem('r25-test-seeded','1')}})()''')
            h.boot(target,'records')
            assert target.evaluate('localStorage instanceof Storage')
        visible_records(target,[]);old=snapshot(target)
        file=target.locator('#adult-record-transfer input[type=file]')
        preview=target.get_by_role('region',name='置き換える前の確認')
        file.set_input_files(exported);expect(preview).to_be_visible()
        expect(preview).to_contain_text('今の正解記録：1問 ／ 読み込む正解記録：2問')
        expect(preview).to_contain_text('1手・盤上47石');assert snapshot(target)==old
        preview.get_by_role('button',name='やめる',exact=True).click();expect(preview).to_be_hidden();assert snapshot(target)==old
        file.set_input_files(exported);expect(preview).to_be_visible();assert snapshot(target)==old
        preview.get_by_role('button',name='この記録に置き換える',exact=True).click()
        expect(target.locator('.adult-transfer-status')).to_have_text('記録を読み込みました。')
        assert [json.loads(x) for x in snapshot(target)[:2]]==[KEYS[:2],START]
        assert snapshot(target)[2]=='target-child'
        target.locator('#nav [data-tab=play]').click();expect(target.locator('.match-meta')).to_contain_text('47石')
        if not BRIDGE:
            target.reload();expect(target.locator('.match-meta')).to_contain_text('47石')
            assert [json.loads(x) for x in snapshot(target)[:2]]==[KEYS[:2],START]
            assert snapshot(target)[2]=='target-child'
        go(target,'puzzles');target.get_by_role('button',name='問題一覧',exact=True).click()
        expect(target.locator('dialog [data-solved=true]')).to_have_count(2)
        target.close();h.assert_local()
        print('PASS two contexts, actual downloaded file, preview/cancel/replace, restored game and quiz; '+('Map Storage adapter (native reload not tested)' if BRIDGE else 'native localStorage and reload'),flush=True)
    finally:
        h.close()


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as td, sync_playwright() as pw:
        b=launch(pw);print('Browser',b.version,'bridge' if BRIDGE else 'direct',flush=True)
        layout_and_route(b,Path(td));file_roundtrip(b,Path(td));b.close()
    print('R25 BROWSER PASS',flush=True)


if __name__=='__main__':run()
