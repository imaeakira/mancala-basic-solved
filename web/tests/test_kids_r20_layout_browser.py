"""R20: every home size, all sorted shop tabs, zero growth, collection and parent copy."""
from kids_visual_support import visual_check
import json
import os
import shutil
import sys
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT, SIZES


def run():
    h = KidsBrowser('--bridge' in sys.argv)
    fixture = json.loads((ROOT/'tests/fixtures/r19-price-guide.json').read_text(encoding='utf-8'))['items']
    records = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            p = b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce')
            h.boot(p)
            for w, height in SIZES:
                p.set_viewport_size({'width':w,'height':height})
                h.home(p)
                def visual_read():
                    d = p.evaluate('''()=>{const r=e=>{const x=e.getBoundingClientRect();return {x:x.x,y:x.y,right:x.right,bottom:x.bottom,w:x.width,h:x.height}};return {w:innerWidth,h:innerHeight,sw:document.documentElement.scrollWidth,scroll:scrollY,hero:r(document.querySelector('.home-hero')),main:[...document.querySelectorAll('.home-options .home-card')].map(r),extra:[...document.querySelectorAll('.home-extras .home-card')].map(r),grid:r(document.querySelector('.home-extras'))}}''')
                    assert d['sw']<=w and d['scroll']==0,d
                    assert len(d['main'])==4 and len(d['extra'])==4,d
                    assert d['hero']['bottom']<=height,d
                    for card in d['main'][:2 if height<=390 else 4]:
                        assert card['bottom']<=height+1 and card['x']>=0 and card['right']<=w+1,d
                    shop = d['extra'][-1]
                    assert abs(shop['right']-d['grid']['right'])<1,d
                    assert shop['bottom']>=max(x['bottom'] for x in d['extra'])-1,d
                    if (w>=621 and height>520) or (w,height)==(390,844):
                        assert max(x['bottom'] for x in d['extra'])<=height+1,d
                    return d, shop
                d, shop = visual_check(p, visual_read)
                assert 'きょうの もんだい' not in p.locator('#kids').inner_text()
                h.child_text(p)
                h.balances(p)
                records.append({'viewport':[w,height],'home':d})
                if (w,height) in [(390,844),(1366,657),(844,390)]:
                    h.screenshot(p,f'home_{w}x{height}')
                print(f'PASS home {w}x{height}; shop bottom {shop["bottom"]:.1f}, right {shop["right"]:.1f}',flush=True)
            for w,height,label in [(390,844,'phone390'),(1366,657,'pc1366')]:
                p.set_viewport_size({'width':w,'height':height})
                h.home(p)
                p.locator('button.home-self').click()
                expect(p.locator('#kids')).to_have_attribute('data-screen','friendship')
                expect(p.get_by_role('progressbar')).to_have_attribute('aria-valuenow','0')
                def read_meter():
                    meter=p.locator('.growth-meter').evaluate('(e)=>({background:getComputedStyle(e).backgroundColor,border:getComputedStyle(e).borderTopColor,fill:e.firstChild.getBoundingClientRect().width})')
                    assert meter['background']=='rgb(233, 243, 228)' and meter['fill']==0,meter
                    return meter
                meter = visual_check(p, read_meter)
                assert 'あたらしい ずかん' not in p.locator('#kids').inner_text()
                h.child_text(p);h.balances(p);h.screenshot(p,f'{label}_friendship_zero',True)
                p.get_by_role('button',name='‹ もどる',exact=True).click()
                expect(p.locator('#kids')).to_have_attribute('data-screen','home')
                p.get_by_role('button',name='なかま・ずかん',exact=False).click()
                expect(p.locator('#kids')).to_have_attribute('data-screen','collection')
                expect(p.locator('.lesson-copy').first).to_contain_text('12の うち 6')
                h.child_text(p);h.balances(p);h.screenshot(p,f'{label}_collection',True)
                h.home(p);p.get_by_role('button',name='ショップ ほしで かおう',exact=True).click()
                for kind in ['all','set','accessory','clothes','food','companion','background']:
                    p.locator(f'[data-shop-kind="{kind}"]').click()
                    seen=p.locator('.shop-item[data-price]').evaluate_all('(xs)=>xs.map(x=>({id:x.dataset.shopItem,price:Number(x.dataset.price)}))')
                    kinds=['set','accessory','clothes','food','companion','background']
                    expected=[x for group in kinds if kind in ('all',group) for x in sorted([x for x in fixture if x['price']>0 and x['kind']==group],key=lambda x:x['price'])]
                    assert [x['id'] for x in seen]==[x['id'] for x in expected],(kind,seen)
                    if kind=='all':assert p.locator('[data-shop-category]').evaluate_all('xs=>xs.map(x=>x.dataset.shopCategory)')==kinds
                    h.child_text(p);h.balances(p)
                    h.screenshot(p,f'{label}_shop_{kind}')
                    assert p.locator('[data-shop-filter="buyable"]').count()==0
                h.home(p);p.locator('#parent').click()
                paras=p.locator('.parent-help p,.parent-help dd,.parent-help li').all_inner_texts()
                assert paras and max(map(len,paras))<=150,paras
                print(f'PASS {label}: all shop tabs ascending, stable ties; zero bar; parent paragraphs <=150',flush=True)
            assert not h.errors,h.errors
            (ROOT/'evidence/r20').mkdir(parents=True,exist_ok=True)
            (ROOT/'evidence/r20/layout.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
            b.close()
    finally:
        h.close()


if __name__=='__main__':
    run()
