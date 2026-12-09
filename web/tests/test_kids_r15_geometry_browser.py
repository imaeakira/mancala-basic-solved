"""R15 rendered wearables: actual SVG fill/stroke coverage, invariant coordinates.
Pure inline SVG, no local server or browser navigation necessary.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]


def run():
    code='''import {AVATAR_IDS,SHOP_ITEMS} from './site/kids-core.mjs';import {KID_AVATARS,seedSVG} from './site/kids-art.mjs';const out=[];for(const id of AVATAR_IDS)for(let stage=0;stage<6;stage++)for(const item of SHOP_ITEMS.filter(x=>x.kind==='clothes'||x.kind==='accessory'))out.push({id,stage,item:item.id,svg:seedSVG({...KID_AVATARS[id],stage,[item.kind]:item.id},'joy')});console.log(JSON.stringify(out));'''
    items=json.loads(subprocess.check_output(['node','--input-type=module','-e',code],cwd=ROOT,encoding='utf-8'))
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        p=b.new_page();p.set_content('<div id="g"></div>')
        result=p.evaluate('''items=>{let cases=0,min=1;const seen=new Set(),worst=[],host=document.querySelector('#g');for(const m of items){host.innerHTML=m.svg;const svg=host.firstElementChild,body=svg.querySelector('[data-character-body]');for(const piece of svg.querySelectorAll('[data-clothes] > *, [data-accessory] > *')){const key=body.getAttribute("d")+piece.outerHTML;if(seen.has(key))continue;seen.add(key);let n=0,inside=0;const r=piece.getBBox();for(let x=Math.floor(r.x)-2;x<=r.x+r.width+2;x++)for(let y=Math.floor(r.y)-2;y<=r.y+r.height+2;y++){const pt=new DOMPoint(x+.5,y+.5);if(!(getComputedStyle(piece).fill!=='none'&&piece.isPointInFill(pt))&&!piece.isPointInStroke(pt))continue;n++;if(body.isPointInFill(pt))inside++}if(!n||inside/n<.70)throw Error(m.id+' '+m.item+' '+piece.outerHTML+' '+inside+'/'+n);if(inside/n<min){min=inside/n;worst.splice(0,worst.length,{id:m.id,item:m.item,stage:m.stage,inside,n})}}for(const size of [24,48,96,220,268]){svg.style.width=size+'px';svg.style.height=size+'px';const r=svg.getBoundingClientRect();if(Math.abs(r.width-size)>1||Math.abs(r.height-size)>1)throw Error('size');cases++}}return {cases,min,worst}}''',items)
        b.close()
    assert result['cases']==12*6*15*5,result
    print('PASS',json.dumps(result,ensure_ascii=False))

if __name__=='__main__':run()
