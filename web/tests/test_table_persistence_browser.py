"""Native Table reload and the supplied artifact shim in an opaque sandbox.

Uses real published early bytes and local HTTP. Does not contact Hugging Face.
Separately verifies ready-cache offline reload and immediate network fallback.
"""
import argparse
import base64
import json
import os
import shutil
import sys
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from serve import Handler


def run(throttle=1):
    requests = []
    rows = []
    for path in sorted((ROOT / 'site/data/v2').glob('n*/*')):
        if path.suffix in ('.dat', '.idx') and int(path.parent.name[1:]) <= 10:
            rows.append({'p': path.relative_to(ROOT / 'site/data/v2').as_posix(), 'b': base64.b64encode(path.read_bytes()).decode('ascii')})
    shim_bundle = json.dumps(rows, separators=(',', ':')).encode('utf-8')

    class Server(Handler):
        def log_message(self, *args):
            pass

        def end_headers(self):
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Expose-Headers', 'Content-Range,Content-Length')
            self.send_header('Access-Control-Allow-Headers', 'range')
            self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
            super().end_headers()

        def do_OPTIONS(self):
            self.send_response(204)
            self.send_header('Content-Length', '0')
            self.end_headers()

        def do_GET(self):
            requests.append({'path': self.path, 'range': self.headers.get('Range')})
            if self.path in ('/__cache_test__.html', '/__sandbox__.html'):
                body = b'<!doctype html><title>Table storage test</title>'
                kind = 'text/html; charset=utf-8'
            elif self.path == '/__artifact_shim.js':
                body = (ROOT / 'tests/fixtures/perf_r1/artifact_shim.js').read_bytes()
                kind = 'text/javascript; charset=utf-8'
            elif self.path == '/__before.mjs':
                body = (ROOT / 'tests/fixtures/perf_r1/data_before.mjs').read_text(encoding='utf-8').replace('../../../site/model.mjs', './model.mjs').encode('utf-8')
                kind = 'text/javascript; charset=utf-8'
            elif self.path == '/data/v2/tables.json':
                body = shim_bundle
                kind = 'application/json'
            else:
                return super().do_GET()
            self.send_response(200)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Server, directory=str(ROOT / 'site')))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            executable = os.environ.get('CHROMIUM') or shutil.which('chromium') or shutil.which('chromium-browser')
            browser = pw.chromium.launch(executable_path=executable, headless=True, args=['--no-sandbox'])
            context = browser.new_context()
            page = context.new_page()
            if throttle > 1:
                context.new_cdp_session(page).send('Emulation.setCPUThrottlingRate', {'rate': throttle})
            origin = f'http://127.0.0.1:{server.server_port}/'
            page.goto(origin + '__cache_test__.html')
            table_script = """async ({offline,mode='ready',commit='5723b7b3607be81d3e86b05ab5107b27afd23059',folder='v2'}) => {
                const {Table}=await import('./data.mjs');const {INITIAL}=await import('./model.mjs');
                // Test actual persisted bytes independently of the deliberate
                // production timeout. Ordinary calls below use the default budget.
                let calls=0;
                const fetcher=async (url,options) => {
                    calls++;if(offline)throw Error('offline test: table network disabled');
                    const path=String(url).split(/\\/(?:v2|data)\\//).at(-1);
                    return fetch('./early/v2/'+path,options);
                };
                const table=new Table('https://huggingface.co/datasets/imaeakira/mancala-basic-solved/resolve/'+commit,
                    {fetcher,folder,prefetch:false,persistent:mode!=='late',
                     persistenceOptions:mode==='ready'?{openTimeout:5000,readTimeout:5000,writeTimeout:15000}:undefined});
                if(mode==='ready'){
                    if(!await table.persistenceReady)throw Error('persistent module unavailable');
                }else if(mode==='late'){
                    // Reproduce initialization missing the normal 30ms budget,
                    // deterministically, without depending on CPU/IO scheduling.
                    table.persistenceReady=new Promise(()=>{});
                }
                const actions=await table.actions(INITIAL);await table.idle();
                if(actions.length!==6||actions.some(x=>x.value===null))throw Error(JSON.stringify(actions));
                const result={calls,values:actions.map(x=>[x.hole,x.value]),persistent_hits:table.stats.persistentHits};
                table.store?.close();return result;
            }"""
            cold = page.evaluate(table_script, {'offline': False})
            assert cold['calls'] > 0, cold
            page.reload()
            warm = page.evaluate(table_script, {'offline': True})
            assert warm['calls'] == 0 and warm['persistent_hits'] > 0, warm
            assert warm['values'] == cold['values'], (cold, warm)
            page.reload()
            immediate = page.evaluate(table_script, {'offline': False, 'mode': 'immediate'})
            assert immediate['values'] == cold['values'], immediate
            late = page.evaluate(table_script, {'offline': False, 'mode': 'late'})
            assert late['calls'] > 0 and late['persistent_hits'] == 0 and late['values'] == cold['values'], late
            other_commit = page.evaluate(table_script, {'offline': False, 'commit': 'b' * 40})
            assert other_commit['calls'] > 0, other_commit
            other_folder = page.evaluate(table_script, {'offline': False, 'folder': 'data'})
            assert other_folder['calls'] > 0, other_folder
            assert other_commit['values'] == cold['values'] == other_folder['values']

            with page.expect_event('frameattached') as attached:
                page.evaluate("""origin => {
                    const f=document.createElement('iframe');f.name='table-opaque';
                    f.sandbox='allow-scripts';f.src=origin+'__sandbox__.html';document.body.append(f);
                }""", origin)
            frame = attached.value
            frame.wait_for_load_state()
            frame.add_script_tag(url=origin + '__artifact_shim.js')
            start = len(requests)
            opaque = frame.evaluate("""async origin => {
                const {Table}=await import(origin+'data.mjs');
                const {Table:Before}=await import(origin+'__before.mjs');
                const board=[0,1,0,2,0,1,0,0,1,0,1,2],wrapped=window.fetch.bind(window);
                let responses206=0,calls=0;
                const fetcher=async(url,options)=>{
                    calls++;const path=String(url).split('/v2/').at(-1);
                    const response=await wrapped(origin+'data/v2/'+path,options);
                    if(response.status===206)responses206++;return response;
                };
                let idbDenied=false,cacheDenied=false,workerDenied=false;
                try{const request=indexedDB['open']('opaque-storage-check');request.onerror=()=>{}}catch{idbDenied=true}
                try{await caches.keys()}catch{cacheDenied=true}
                try{workerDenied=!navigator.serviceWorker}catch{workerDenied=true}
                const base='https://huggingface.co/datasets/test/opaque/resolve/'+'c'.repeat(40);
                const after=new Table(base,{fetcher,prefetch:false,persistent:true});
                const before=new Before(base,{fetcher});
                const [a,b]=await Promise.all([after.actions(board),before.actions(board)]);
                const signature=xs=>xs.map(x=>[x.hole,x.value,!!x.absent]);
                if(a.some(x=>x.value===null)||JSON.stringify(signature(a))!==JSON.stringify(signature(b)))throw Error('opaque shim answer mismatch');
                const [x,y]=await Promise.all([after.lookup(board),before.lookup(board)]);
                if(x.value!==y.value)throw Error('opaque shim lookup mismatch');
                await after.idle();return {idbDenied,cacheDenied,workerDenied,responses206,calls,values:signature(a),lookup:x.value};
            }""", origin)
            assert opaque['idbDenied'] and opaque['cacheDenied'] and opaque['workerDenied'], opaque
            assert opaque['responses206'] > 0, opaque
            shim_requests = requests[start:]
            assert any(row['path'] == '/data/v2/tables.json' for row in shim_requests), shim_requests
            assert not any(row['path'].endswith(('.idx', '.dat')) for row in shim_requests), shim_requests
            result = {'native_browser': True, 'ready_cache_reload': {'cold': cold, 'offline_reload': warm},
                      'immediate_default_budget': immediate, 'late_initialization_network_fallback': late, 'cpu_throttle': throttle,
                      'commit_and_folder_isolation': {'other_commit_calls': other_commit['calls'], 'other_folder_calls': other_folder['calls']},
                      'supplied_artifact_shim_in_opaque_iframe': opaque, 'direct_binary_requests_in_iframe': 0}
            out = ROOT / 'evidence/perf_r1/table_storage_integration.json'
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            print('TABLE PERSISTENCE + ACTUAL SHIM PASS ' + json.dumps(result, ensure_ascii=False))
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--throttle', type=int, default=1)
    parser.add_argument('--repeat', type=int, default=1)
    args = parser.parse_args()
    for _ in range(args.repeat):
        run(args.throttle)
