"""Native Chrome benchmark: real local 307 -> 302 -> 206, unchanged UI, no bridge.

python -X utf8 tests/measure_perf_r1_browser.py --hop-ms 100 --think-ms 2000
Uses synthetic high-layer binary fixtures. It does not contact Hugging Face.
Run on Windows with CHROMIUM set to Chrome's executable, or installed Chrome.
"""
import argparse
import json
import math
import os
import shutil
import statistics
import subprocess
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r"""
async ({variant,remote,thinkMs,animationMs,turns,indexBundle,flowOnly})=>{
 const {Table}=await import(`/${variant}/data.mjs`);
 const {chooseMove}=await import(`/${variant}/ai.mjs`);
 const M=await import(`/${variant}/model.mjs`);
 const rows=await (await fetch('/__boards')).json(),out={cold:[],flow:[]};
 const time=async fn=>{const t=performance.now(),v=await fn();return {ms:Math.round(performance.now()-t),value:v};};
 const sleep=ms=>new Promise(r=>setTimeout(r,ms));
 const sig=xs=>xs.map(x=>[x.hole,x.value,!!x.absent]);
 const extra=indexBundle&&variant==='after'?{indexBase:location.origin+'/after/indexes/',indexSource:remote+'/v2/'}:{};
 for(const n of (flowOnly?[]:[48,44,40,36,30,24,20,12])){
  const row=rows.find(x=>x.stones<=n&&x.stones>n-5);if(!row)continue;
  const table=new Table(remote,{prefetch:false,persistent:false,fallbackBase:location.origin+`/${variant}/data/`,fallbackMax:20,fallbackSparseMin:49,...extra});
  const cold=await time(()=>table.actions(row.board)),warm=await time(()=>table.actions(row.board));
  out.cold.push({stones:row.stones,cold_ms:cold.ms,warm_ms:warm.ms,values:sig(cold.value)});
 }
 if(!turns)return out;
 const table=new Table(remote,{prefetch:variant==='after',persistent:false,fallbackBase:location.origin+`/${variant}/data/`,fallbackMax:20,fallbackSparseMin:49,...extra});
 const remoteRows=rows.filter(x=>x.stones>20&&(!flowOnly||x.stones<=42));
 const selected=remoteRows.filter((x,i)=>i%Math.max(1,Math.floor(remoteRows.length/turns))===0).slice(0,turns);
 for(const [turn,row] of selected.entries()){
  let p=row.board;const prep=await time(()=>table.actions(p));await sleep(thinkMs);
  const ms=M.moves(p),human=ms[turn%ms.length];if(M.terminal(human.board)!==null)continue;
  const ai=await time(()=>chooseMove(human.board,4,table,()=>.375));
  if(!ai.value.move||!ai.value.exact)throw Error('Synthetic test continuation unexpectedly unknown');
  p=ai.value.move.board;await sleep(animationMs);const hint=await time(()=>table.actions(p));
  out.flow.push({turn,stones:M.sum(human.board),prepare_ms:prep.ms,ai_ms:ai.ms,hint_ms:hint.ms,hole:ai.value.move.hole,hint_values:sig(hint.value)});
 }
 return out;
}
"""

EARLY_SCRIPT = r"""
async ({variant,remote})=>{
 const {Table}=await import(`/${variant}/data.mjs`),{chooseMove}=await import(`/${variant}/ai.mjs`),M=await import(`/${variant}/model.mjs`);
 const rows=await (await fetch('/__boards')).json(),out=[];
 const options={persistent:false,prefetch:false,fallbackBase:location.origin+`/${variant}/data/`,fallbackMax:20,earlyBase:variant==='after'?location.origin+'/after/early/':'',earlyMin:45};
 const time=async fn=>{const t=performance.now(),value=await fn();return {ms:Math.round(performance.now()-t),value};};
 const chosen=rows.filter(x=>x.stones>=46&&M.moves(x.board).every(m=>M.sum(m.board)>=45)).slice(0,8);
 for(const row of chosen){
  const table=new Table(remote,options),hint=await time(()=>table.actions(row.board));
  const ai=await time(()=>chooseMove(row.board,4,new Table(remote,options),()=>.375));
  const warm=await time(()=>table.actions(row.board));
  if(hint.value.some(x=>x.value===null)||!ai.value.exact)throw Error('Actual opening bundle unexpectedly unknown');
  out.push({stones:row.stones,hint_ms:hint.ms,ai_ms:ai.ms,warm_ms:warm.ms,values:hint.value.map(x=>[x.hole,x.value]),hole:ai.value.move?.hole});
 }
 return out;
}
"""

KIDS_SCRIPT = r"""
async ({variant,remote,thinkMs,animationMs,turns})=>{
 const {Table}=await import(`/${variant}/data.mjs`),K=await import(`/${variant}/kids-coach.mjs`),M=await import(`/${variant}/model.mjs`);
 const all=await (await fetch('/__boards')).json(),rows=all.filter(x=>x.stones>=23&&x.stones<=42),out=[];
 const net={active:0,maxActive:0};
 const fetcher=async(...args)=>{net.active++;net.maxActive=Math.max(net.maxActive,net.active);try{return await fetch(...args);}finally{net.active--;}};
 const table=new Table(remote,{fetcher,persistent:false,prefetch:variant==='after',fallbackBase:location.origin+`/${variant}/data/`,fallbackMax:20,fallbackSparseMin:49,earlyBase:''});
 const time=async fn=>{const t=performance.now(),value=await fn();return {ms:Math.round(performance.now()-t),value};};
 const sleep=ms=>new Promise(r=>setTimeout(r,ms));
 const chosen=rows.filter((x,i)=>i%Math.max(1,Math.floor(rows.length/turns))===0).slice(0,turns);
 for(const [turn,row] of chosen.entries()){
  const prep=await time(()=>K.kidActions(row.board,table));await sleep(thinkMs);
  const legal=M.moves(row.board),child=legal[turn%legal.length].board;
  const ai=await time(()=>K.kidChoose(child,4,table,()=>.375));
  if(!ai.value.move||!ai.value.exact)throw Error('Teacher could not certify synthetic continuation');
  await sleep(animationMs);
  const hint=await time(async()=>K.hintAdvice(await K.kidActions(ai.value.move.board,table),table));
  out.push({turn,stones:M.sum(child),prepare_ms:prep.ms,ai_ms:ai.ms,hint_ms:hint.ms,hole:ai.value.move.hole,advice:hint.value,fetch_max_active:net.maxActive});
 }
 return {samples:out,stats:table.stats||null,fetch_max_active:net.maxActive};
}
"""

CONTINUOUS_SCRIPT = r"""
async ({variant,remote,thinkMs,animationMs,turns,kids,indexBundle})=>{
 const {Table}=await import(`/${variant}/data.mjs`),{chooseMove}=await import(`/${variant}/ai.mjs`),M=await import(`/${variant}/model.mjs`);
 const K=kids?await import(`/${variant}/kids-coach.mjs`):null;
 const rows=await (await fetch('/__boards')).json(),start=rows.find(x=>x.stones===36)||rows.find(x=>x.stones<36&&x.stones>20);
 let board=start.board.slice(),player=0,seed=20261210;
 const random=()=>((seed=seed*16807%2147483647)/2147483647),sleep=ms=>new Promise(r=>setTimeout(r,ms));
 const net={active:0,maxActive:0};
 const fetcher=async(...args)=>{net.active++;net.maxActive=Math.max(net.maxActive,net.active);try{return await fetch(...args);}finally{net.active--;}};
 const extra=indexBundle&&variant==='after'?{indexBase:location.origin+'/after/indexes/',indexSource:remote+'/v2/'}:{};
 const table=new Table(remote,{fetcher,persistent:false,prefetch:variant==='after',fallbackBase:location.origin+`/${variant}/data/`,fallbackMax:20,fallbackSparseMin:49,earlyBase:variant==='after'?location.origin+'/after/early/':'',earlyMin:45,...extra});
 const time=async fn=>{const t=performance.now(),value=await fn();return {ms:Math.round(performance.now()-t),value};};
 const hintFor=async p=>{const actions=await (kids?K.kidActions(p,table):table.actions(p));const advice=kids?await K.hintAdvice(actions,table):null;return {values:actions.map(x=>[x.hole,x.value,!!x.absent]),advice};};
 const initial=await time(()=>hintFor(board)),out={start_board:board.slice(),initial_analysis_ms:initial.ms,initial:initial.value,plies:[]};
 for(let ply=0;ply<turns&&M.sum(board)>20&&M.terminal(board)===null;ply++){
  const row={ply,player,board_before:board.slice(),stones_before:M.sum(board)};
  let m;
  if(player===0){await sleep(thinkMs);const legal=M.moves(board);m=legal[Math.floor(random()*legal.length)];row.choice_ms=0;}
  else{const ai=await time(()=>kids?K.kidChoose(board,4,table,()=>.375):chooseMove(board,4,table,()=>.375));if(!ai.value.move||!ai.value.exact)throw Error('Continuous fixture AI unexpectedly unknown');m=ai.value.move;row.choice_ms=ai.ms;row.exact=ai.value.exact;}
  row.hole=m.hole;row.same=m.same;board=m.board;if(!m.same)player=1-player;
  row.board_after=board.slice();row.player_after=player;
  await sleep(animationMs);
  if(player===0&&M.terminal(board)===null&&M.sum(board)>20){const hint=await time(()=>hintFor(board));row.hint_ms=hint.ms;row.hint=hint.value;}
  out.plies.push(row);
 }
 out.end_stones=M.sum(board);out.fetch_max_active=net.maxActive;out.stats=table.stats||null;
 return out;
}
"""


def summarize(values):
    xs = sorted(values)
    if not xs:
        return {'n': 0, 'median_ms': None, 'p90_ms': None, 'max_ms': None}
    return {
        'n': len(xs), 'median_ms': round(statistics.median(xs)),
        'p90_ms': xs[max(0, math.ceil(len(xs) * .9) - 1)], 'max_ms': xs[-1],
    }


def launch(pw):
    executable = os.environ.get('CHROMIUM')
    if executable:
        return pw.chromium.launch(executable_path=executable, headless=True, args=['--no-sandbox'])
    try:
        return pw.chromium.launch(channel='chrome', headless=True)
    except Exception:
        executable = shutil.which('chromium') or shutil.which('chromium-browser')
        return pw.chromium.launch(executable_path=executable, headless=True, args=['--no-sandbox'])


def quiet_records(page, wait_ms):
    deadline = time.monotonic() + 6
    previous = None
    unchanged_since = time.monotonic()
    while time.monotonic() < deadline:
        records = page.evaluate("fetch('/__stats').then(r=>r.json())")
        count = len(records)
        if count != previous:
            previous = count
            unchanged_since = time.monotonic()
        elif (time.monotonic() - unchanged_since) * 1000 >= wait_ms:
            return records
        page.wait_for_timeout(100)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hop-ms', type=int, default=100)
    parser.add_argument('--think-ms', type=int, default=2000)
    parser.add_argument('--animation-ms', type=int, default=700)
    parser.add_argument('--turns', type=int, default=12)
    parser.add_argument('--startup-samples', type=int, default=5)
    parser.add_argument('--startup-only', action='store_true')
    parser.add_argument('--index-bundle', action='store_true')
    parser.add_argument('--early-only', action='store_true')
    parser.add_argument('--kids-only', action='store_true')
    parser.add_argument('--flow-only', action='store_true')
    parser.add_argument('--continuous', action='store_true')
    parser.add_argument('--only-after', action='store_true')
    parser.add_argument('--reference-file', type=Path)
    parser.add_argument('--output', type=Path, default=ROOT / 'evidence/perf_r1/browser_latency.json')
    args = parser.parse_args()
    if args.only_after and (not args.continuous or args.reference_file is None):
        parser.error('--only-after needs --continuous and --reference-file with a paired result')
    node = os.environ.get('CODEX_PRIMARY_RUNTIME_NODE') or shutil.which('node')
    proc = subprocess.Popen(
        [node, str(ROOT / 'tests/perf_r1_server.mjs'), str(args.hop_ms)] + (['--index-bundle'] if args.index_bundle else []),
        cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8',
    )
    result = {
        'mode': 'native Chrome; no bridge; real localhost redirects and CORS',
        'fixture': ('Actual public 45..48 byte-for-byte opening bundle; same source before/after' if args.early_only else 'Real shipped dense <=20; synthetic valid dense 21..42 / sparse 43..48 values'),
        'hop_ms': args.hop_ms, 'think_ms': args.think_ms, 'animation_ms': args.animation_ms,
        'index_bundle': args.index_bundle,
        'flow_only_dense': args.flow_only,
        'actual_opening_bundle': [],
        'kids_teacher_flow': [],
        'continuous_flow': [],
        'startup': [], 'versions': [], 'page_errors': [],
    }
    try:
        connection = json.loads(proc.stdout.readline())
        with sync_playwright() as pw:
            browser = launch(pw)
            result['browser_version'] = browser.version
            for variant in (('after',) if args.only_after else ('before', 'after')):
                if args.continuous:
                    context = browser.new_context()
                    page = context.new_page()
                    page.goto(connection['pages'] + '/blank.html')
                    quiet_records(page, 4 * args.hop_ms + 150)
                    page.evaluate("fetch('/__reset')")
                    data = page.evaluate(CONTINUOUS_SCRIPT, {
                        'variant': variant, 'remote': connection['dataBase'],
                        'thinkMs': args.think_ms, 'animationMs': args.animation_ms, 'turns': args.turns,
                        'kids': args.kids_only,
                        'indexBundle': args.index_bundle,
                    })
                    records = quiet_records(page, 4 * args.hop_ms + 150)
                    result['continuous_flow'].append({
                        'version': variant, 'path': 'kidChoose + hintAdvice' if args.kids_only else 'chooseMove + actions',
                        'ai': summarize([x['choice_ms'] for x in data['plies'] if x['player'] == 1]),
                        'hint': summarize([x['hint_ms'] for x in data['plies'] if 'hint_ms' in x]),
                        'network_hops': len(records), 'fetch_responses': sum(x['phase'] == 'cdn' for x in records),
                        'bytes': sum(x['bytes'] for x in records), **data,
                    })
                    context.close()
                    continue
                if args.kids_only:
                    context = browser.new_context()
                    page = context.new_page()
                    page.goto(connection['pages'] + '/blank.html')
                    quiet_records(page, 4 * args.hop_ms + 150)
                    page.evaluate("fetch('/__reset')")
                    data = page.evaluate(KIDS_SCRIPT, {
                        'variant': variant, 'remote': connection['dataBase'],
                        'thinkMs': args.think_ms, 'animationMs': args.animation_ms, 'turns': args.turns,
                    })
                    records = quiet_records(page, 4 * args.hop_ms + 150)
                    result['kids_teacher_flow'].append({
                        'version': variant, 'ai': summarize([x['ai_ms'] for x in data['samples']]),
                        'hint': summarize([x['hint_ms'] for x in data['samples']]),
                        'network_hops': len(records), 'bytes': sum(x['bytes'] for x in records), **data,
                    })
                    context.close()
                    continue
                if args.early_only:
                    context = browser.new_context()
                    page = context.new_page()
                    page.goto(connection['pages'] + '/blank.html')
                    quiet_records(page, 4 * args.hop_ms + 150)
                    page.evaluate("fetch('/__reset')")
                    data = page.evaluate(EARLY_SCRIPT, {'variant': variant, 'remote': connection['actualBase']})
                    records = quiet_records(page, 4 * args.hop_ms + 150)
                    result['actual_opening_bundle'].append({
                        'version': variant, 'ai': summarize([x['ai_ms'] for x in data]),
                        'hint': summarize([x['hint_ms'] for x in data]),
                        'network_hops': len(records), 'bytes': sum(x['bytes'] for x in records), 'samples': data,
                    })
                    context.close()
                    continue
                for kind, file, selector in (
                    ('adult', 'adult.html', '.board .pit:not([disabled])'),
                    ('kids', 'index.html', '.home-card.primary:not([disabled])'),
                ):
                    if args.flow_only:
                        continue
                    measurements = []
                    for index in range(args.startup_samples):
                        context = browser.new_context(viewport={'width': 1280, 'height': 900}, reduced_motion='reduce')
                        page = context.new_page()
                        page.on('pageerror', lambda error: result['page_errors'].append(str(error)))
                        page.add_init_script('''(() => {
                          const selector = %s;
                          const poll = () => {
                            const e = document.querySelector(selector);
                            if(e && e.getBoundingClientRect().width > 0 && !e.disabled) {
                              window.__perfReadyMs = performance.now(); return;
                            }
                            requestAnimationFrame(poll);
                          }; requestAnimationFrame(poll);
                        })();''' % json.dumps(selector))
                        page.goto(f"{connection['pages']}/{variant}/{file}", wait_until='commit')
                        page.wait_for_function('window.__perfReadyMs !== undefined')
                        measurements.append(round(page.evaluate('window.__perfReadyMs')))
                        if kind == 'adult':
                            page.locator('.board [data-slot="2"]').click()
                            expect(page.locator('.history span')).to_have_count(1)
                        else:
                            page.locator('.home-card.primary').click()
                            expect(page.locator('#kids')).to_have_attribute('data-screen', 'game')
                        context.close()
                    result['startup'].append({'version': variant, 'screen': kind, **summarize(measurements), 'samples_ms': measurements, 'real_click': 'passed'})
                if args.startup_only:
                    continue
                context = browser.new_context()
                page = context.new_page()
                page.on('pageerror', lambda error: result['page_errors'].append(str(error)))
                page.goto(connection['pages'] + '/blank.html')
                quiet_records(page, 4 * args.hop_ms + 150)
                page.evaluate("fetch('/__reset')")
                timings = page.evaluate(SCRIPT, {
                    'variant': variant, 'remote': connection['dataBase'],
                    'thinkMs': args.think_ms, 'animationMs': args.animation_ms, 'turns': args.turns,
                    'indexBundle': args.index_bundle,
                    'flowOnly': args.flow_only,
                })
                records = quiet_records(page, 4 * args.hop_ms + 150)
                timings.update({
                    'version': variant, 'ai': summarize([x['ai_ms'] for x in timings['flow']]),
                    'hint': summarize([x['hint_ms'] for x in timings['flow']]),
                    'network_hops': len(records), 'fetch_responses': sum(x['phase'] == 'cdn' for x in records),
                    'bytes': sum(x['bytes'] for x in records),
                    'redirect_phases': sorted(set(x['phase'] for x in records)),
                })
                assert timings['redirect_phases'] == ['cache', 'cdn', 'resolve'], timings['redirect_phases']
                result['versions'].append(timings)
                context.close()
            browser.close()
        if result['versions']:
            before, after = result['versions']
            assert [x['values'] for x in before['cold']] == [x['values'] for x in after['cold']]
            assert [(x['hole'], x['hint_values']) for x in before['flow']] == [(x['hole'], x['hint_values']) for x in after['flow']]
            result['values_and_ai_moves_match'] = True
        if result['actual_opening_bundle']:
            before, after = result['actual_opening_bundle']
            assert [(x['values'], x['hole']) for x in before['samples']] == [(x['values'], x['hole']) for x in after['samples']]
            assert after['network_hops'] == 0, after
            result['actual_opening_values_and_ai_moves_match'] = True
        if result['kids_teacher_flow']:
            before, after = result['kids_teacher_flow']
            assert [(x['advice'], x['hole']) for x in before['samples']] == [(x['advice'], x['hole']) for x in after['samples']]
            result['kids_advice_and_teacher_moves_match'] = True
        if result['continuous_flow']:
            if args.only_after:
                reference = json.loads(args.reference_file.read_text(encoding='utf-8'))
                for name in ('hop_ms', 'think_ms', 'animation_ms'):
                    assert reference[name] == result[name], name
                before = next(x for x in reference['continuous_flow'] if x['version'] == 'before')
                after = result['continuous_flow'][0]
                assert before['path'] == after['path']
                result['comparison_before_file'] = str(args.reference_file)
            else:
                before, after = result['continuous_flow']
            assert before['start_board'] == after['start_board']
            assert before['initial'] == after['initial']
            fields = ('player', 'board_before', 'hole', 'same', 'board_after', 'player_after', 'hint', 'exact')
            assert [[x.get(k) for k in fields] for x in before['plies']] == [[x.get(k) for k in fields] for x in after['plies']]
            result['continuous_boards_seats_holes_values_and_advice_match'] = True
        assert not result['page_errors'], result['page_errors']
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({**result, 'versions': [{k: v for k, v in x.items() if k not in ('cold', 'flow')} for x in result['versions']]}, ensure_ascii=False, indent=2))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


if __name__ == '__main__':
    main()
