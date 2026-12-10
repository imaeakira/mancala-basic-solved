"""Actual IndexedDB persistence, commit separation and transactional cache bounds."""
import json
import os
import shutil
import sys
import threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path != '/__cache_test__.html':
            return super().do_GET()
        body = b'<!doctype html><title>cache</title>'
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def run():
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT / 'site')))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            chrome = os.environ.get('CHROMIUM') or shutil.which('chromium') or shutil.which('chromium-browser')
            browser = pw.chromium.launch(executable_path=chrome, headless=True, args=['--no-sandbox'])
            context = browser.new_context()
            page = context.new_page()
            origin = f'http://127.0.0.1:{server.server_port}/'
            if '--bridge' in sys.argv:
                # Serve the same bytes through Playwright when loopback is restricted.
                page.route(origin + '**', lambda route: route.fulfill(
                    status=200,
                    content_type='text/javascript' if route.request.url.endswith('.mjs') else 'text/html',
                    body=(ROOT / 'site' / route.request.url.removeprefix(origin)).read_bytes()
                    if route.request.url.endswith('.mjs') else b'<!doctype html><title>cache</title>'))
            page.goto(origin + '__cache_test__.html')
            result = page.evaluate("""async () => {
                const {createPersistentByteCache,pinnedTableNamespace}=await import('./table-cache.mjs');
                const assert=(condition,message)=>{if(!condition)throw Error(message)};
                const base='https://huggingface.co/datasets/example/table/resolve/'+'a'.repeat(40)+'/data/';
                const ns=pinnedTableNamespace(base),other=pinnedTableNamespace(base.replace('a'.repeat(40),'b'.repeat(40)));
                const opts={databaseName:'mancala-cache-browser-'+Date.now(),openTimeout:1000,readTimeout:1000,writeTimeout:3000,maxBytes:10,maxEntries:3};
                let cache=createPersistentByteCache(ns,opts);
                const bytes=new Uint8Array([1,2,3]);const writing=cache.put('a',bytes);bytes[0]=9;
                assert(await writing,'first write');assert((await cache.get('a'))[0]===1,'caller buffer copied');
                cache.close();cache=createPersistentByteCache(ns,opts);
                assert((await cache.get('a')).join(',')==='1,2,3','new instance reused bytes');
                const next=createPersistentByteCache(other,opts);
                assert(await next.get('a')===null,'new commit is isolated');
                assert(await next.put('b',new Uint8Array([4,5,6,7])),'second namespace');
                assert(await cache.put('c',new Uint8Array([8,9,10,11])),'third write');
                assert(await cache.get('a')===null,'global byte cap evicts oldest');
                assert((await next.get('b')).length===4,'unrelated namespace survives');
                assert(await cache.put('d',new Uint8Array([12])),'fourth write');
                assert(await cache.put('e',new Uint8Array([13])),'fifth write');
                assert(await next.get('b')===null,'global entry cap evicts oldest');
                assert(await cache.put('too-big',new Uint8Array(11))===false,'single oversize rejected');
                assert(await cache.put('c',new Uint8Array([14,15])),'replacement');
                assert((await cache.get('c')).join(',')==='14,15','replacement bytes');
                assert(await cache.delete('d'),'delete');assert(await cache.get('d')===null,'delete persisted');
                assert(await next.put('z',new Uint8Array([16])),'other namespace rewrite');
                assert(await cache.clear(),'namespace clear');assert(await cache.get('c')===null,'clear own bytes');
                assert((await next.get('z'))[0]===16,'clear keeps other namespace');
                const concurrent=await Promise.all(Array.from({length:6},(_,i)=>[
                    cache.put('parallel-'+i,new Uint8Array([i,i])),
                    next.put('parallel-'+i,new Uint8Array([i,i])),
                ]).flat());
                assert(concurrent.every(Boolean),'concurrent writes through two connections');
                const survivors=await Promise.all(Array.from({length:6},(_,i)=>[
                    cache.get('parallel-'+i),next.get('parallel-'+i),
                ]).flat());
                assert(survivors.filter(Boolean).length===3,'concurrent cap across connections');
                await Promise.all([cache.flush(),next.flush()]);cache.close();next.close();
                const noStorage=createPersistentByteCache(ns,{indexedDB:{['open']:()=>{throw new DOMException('denied','SecurityError')}}});
                assert(await noStorage.get('a')===null,'sandbox denial is quiet');
                assert(await noStorage.put('a',new Uint8Array([1]))===false,'denial write is quiet');
                return {scenarios:14,persistence:true,namespace:true,entry_and_byte_caps:true};
            }""")
            # A new document in the same context exercises actual browser persistence.
            persisted = page.evaluate("""async () => {
                const {createPersistentByteCache}=await import('./table-cache.mjs');
                const cache=createPersistentByteCache('reload-test',{databaseName:'mancala-cache-reload',openTimeout:1000,readTimeout:1000});
                const result=await cache.put('bytes',new Uint8Array([21,22]));cache.close();return result;
            }""")
            assert persisted
            page.reload()
            restored = page.evaluate("""async () => {
                const {createPersistentByteCache}=await import('./table-cache.mjs');
                const cache=createPersistentByteCache('reload-test',{databaseName:'mancala-cache-reload',openTimeout:1000,readTimeout:1000});
                const bytes=await cache.get('bytes');cache.close();return bytes ? [...bytes] : null;
            }""")
            assert restored == [21, 22], restored
            with page.expect_event('frameattached') as attached:
                page.evaluate("""() => {
                    const frame=document.createElement('iframe');frame.name='cache-denied';
                    frame.sandbox='allow-scripts';frame.srcdoc='<!doctype html><title>opaque</title>';
                    document.body.append(frame);
                }""")
            frame = attached.value
            frame.wait_for_load_state()
            source = (ROOT / 'site/table-cache.mjs').read_text(encoding='utf-8').replace('export ', '')
            opaque = frame.evaluate("""async source => {
                const make=new Function(source+'; return createPersistentByteCache;')();
                const cache=make('opaque-origin');
                return {read:await cache.get('bytes'),write:await cache.put('bytes',new Uint8Array([1]))};
            }""", source)
            assert opaque == {'read': None, 'write': False}, opaque
            result['opaque_sandbox_fallback'] = True
            print('PERSISTENT CACHE BROWSER PASS ' + json.dumps(result, ensure_ascii=False))
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == '__main__':
    run()
