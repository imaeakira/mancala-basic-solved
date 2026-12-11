"""R26: described public links, standalone parent box, no duplicate kid link.
Ordinary local HTTP by default; --bridge uses the existing restricted-runner
adapter. The publication builder and actual DOM are used in both modes.
"""
import itertools
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import expect, sync_playwright
from test_adult_r24_browser import Site, SITE, LINKS, publish, check_links, header, BRIDGE
from test_adult_r25_browser import new_page, visible_records, learning, BANNED, SIZES
from test_adult_visual_browser import launch
from adult_test_wait import wait_predicate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/adult_r26'
DESCRIPTIONS = [
    '解析を始めたきっかけ、初期盤面は先手必勝という解析結果、練習用サイトを作った経緯を紹介します。勝敗表からコツを引き出す研究についても読めます。',
    '解析器・検査器・練習用サイトのコードと、勝ち筋や最善手を選ぶ目安の研究、検証の記録を公開しています。勝敗表を作り直すこともできます。',
    '初期盤面から現れ得るすべての局面を含む勝敗表です。双方が最善を尽くしたときに、手番の人が勝つか負けるかが分かります。',
]
PARENT_HEADINGS = ['マンカラを楽しみながら強くなる', '遊び方を選ぶ', '相手の強さ', 'ヒントの色', '星とショップ', '保存と通信', '大人向け・研究室', '記録を引き継ぐ', '記録を消す']


def configured_config(original, mask):
    # With no remote table configured, use the local development settings.
    source = original if mask[2] else (SITE/'config.mjs').read_text(encoding='utf-8')
    values = {'ARTICLE_URL': LINKS[0][1] if mask[0] else '',
              'GITHUB_URL': LINKS[1][1] if mask[1] else ''}
    lines = source.splitlines()
    for name, value in values.items():
        indices = [i for i, line in enumerate(lines) if line.startswith(f'export const {name}=')]
        assert len(indices) == 1
        lines[indices[0]] = f'export const {name}={json.dumps(value)};'
    return '\n'.join(lines)+'\n'


def described_links(p, adult, expected, descriptions):
    selector = '.adult-public-links' if adult else '.parent-public-links'
    check_links(p, selector, expected, adult)
    box = p.locator(selector)
    if not expected:
        expect(box).to_have_count(0)
        return []
    items = box.locator('ul > li')
    expect(items).to_have_count(len(expected))
    metrics = []
    for i, description in enumerate(descriptions):
        item = items.nth(i)
        a = item.locator('a')
        text = item.locator('p')
        expect(text).to_have_count(1)
        expect(text).to_be_visible()
        expect(text).to_have_text(description)
        assert not any(word in description for word in (*BANNED, '分析', '調査', '計算'))
        assert not text.locator('a').count()
        a.scroll_into_view_if_needed()
        script = '''e=>{const r=e.getBoundingClientRect();return {width:r.width,height:r.height,left:r.left,right:r.right,hit:e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}}'''
        def fits():
            d = a.evaluate(script)
            return d['width']>=44 and d['height']>=44 and d['left']>=0 and d['right']<=p.evaluate('innerWidth')+.1 and d['hit']
        wait_predicate(fits)
        metrics.append({'label':expected[i][0],**a.evaluate(script)})
    wait_predicate(lambda:p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
    return metrics


def parent(p, expected, descriptions):
    expect(p.locator('.parent-public-links')).to_have_count(0)
    p.locator('#parent').click()
    expect(p.locator('#kids')).to_have_attribute('data-screen','parent')
    headings = PARENT_HEADINGS[:]
    if expected:headings.insert(7,'記事・公開資料へのリンク')
    expect(p.locator('.parent-help > section > h2')).to_have_text(headings)
    intro = p.locator('.parent-help > section.parent-box').filter(has=p.get_by_role('heading',name='大人向け・研究室',exact=True))
    expect(intro.locator('p').first).to_have_text('対局、ルール確認、勝ち筋練習、最善手クイズ、自由研究、研究結果、棋譜の入出力を利用できます。')
    expect(intro.locator('a')).to_have_count(1)
    expect(intro.locator('a')).to_have_text('おとなの けんきゅうしつへ')
    expect(intro.locator('a')).to_have_attribute('href','adult.html')
    expect(intro.locator('.parent-public-links')).to_have_count(0)
    expect(p.locator('details.parent-public-links')).to_have_count(0)
    return described_links(p,False,expected,descriptions)


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    geometry=[]
    with TemporaryDirectory() as td, sync_playwright() as pw:
        directory = Path(td)/'published'
        publish(directory)
        config = directory/'config.mjs'
        original = config.read_text(encoding='utf-8')
        browser = launch(pw)
        print('Browser',browser.version,'bridge' if BRIDGE else 'direct',flush=True)
        for mask in reversed(list(itertools.product((False,True),repeat=3))):
            config.write_text(configured_config(original,mask),encoding='utf-8')
            expected = [link for enabled,link in zip(mask,LINKS) if enabled]
            descriptions = [text for enabled,text in zip(mask,DESCRIPTIONS) if enabled]
            site = Site(directory)
            try:
                for w,h in SIZES if all(mask) else [(390,844)]:
                    p = new_page(browser,w,h)
                    site.boot(p,True,tab='records')
                    visible_records(p,expected)
                    assert p.evaluate('location.hash')=='#records'
                    head = header(p,w)
                    expect(p.locator('#page a[href="./index.html"]')).to_have_count(0)
                    adult = described_links(p,True,expected,descriptions)
                    if all(mask) and w in (390,1366):
                        p.evaluate('window.scrollTo(0,0)')
                        p.screenshot(path=str(OUT/f'adult_records_{w}.png'),full_page=True,animations='disabled')
                    learning(p,'play','対局')
                    p.locator('.records-entry').click()
                    visible_records(p,expected)
                    p.close()
                    p = new_page(browser,w,h)
                    site.boot(p,False)
                    kids = parent(p,expected,descriptions)
                    wait_predicate(lambda:p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                    if all(mask) and w in (390,1366):
                        p.locator('.parent-public-links').screenshot(path=str(OUT/f'kids_links_{w}.png'),animations='disabled')
                    p.locator('#home-link').click()
                    expect(p.locator('#kids')).to_have_attribute('data-screen','home')
                    expect(p.locator('.parent-public-links')).to_have_count(0)
                    p.close()
                    geometry.append({'mask':list(mask),'width':w,'header':head,'adult':adult,'kids':kids})
                    print('PASS',mask,w,'links, descriptions, omissions, parent order, header and touch targets',flush=True)
                site.check_no_outside()
            finally:site.close()
        browser.close()
    (OUT/'geometry.json').write_text(json.dumps(geometry,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('R26 BROWSER PASS',flush=True)


if __name__=='__main__':run()
