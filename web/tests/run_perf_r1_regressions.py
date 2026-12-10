"""Run all original browser scripts natively; preserve their shipped evidence.

python -X utf8 tests/run_perf_r1_regressions.py
CHROMIUM may name Chrome's executable. No --bridge is added.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/perf_r1/browser_regressions'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, choices=range(1, 5), default=1)
    parser.add_argument('--include-new', action='store_true')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    evidence = ROOT / 'evidence'
    scripts = sorted((ROOT / 'tests').glob('test*browser.py'))
    if not args.include_new:
        scripts = [p for p in scripts if not p.name.startswith('test_table_')]
    results = []
    with tempfile.TemporaryDirectory(prefix='mancala-evidence-') as temp:
        saved = Path(temp) / 'evidence'
        shutil.copytree(evidence, saved, ignore=shutil.ignore_patterns('perf_r1'))
        original = {p.relative_to(saved).as_posix() for p in saved.rglob('*') if p.is_file()}
        try:
            def run_one(script):
                start = time.monotonic()
                with (OUT / (script.stem + '.log')).open('w', encoding='utf-8') as log:
                    try:
                        proc = subprocess.run([sys.executable, '-X', 'utf8', str(script)], cwd=ROOT, env=os.environ.copy(), stdout=log, stderr=subprocess.STDOUT, timeout=180)
                        code = proc.returncode
                    except subprocess.TimeoutExpired:
                        code = 124
                        log.write('\nTIMEOUT after 180 seconds\n')
                row = {'script': script.name, 'exit_code': code, 'seconds': round(time.monotonic() - start, 2), 'mode': 'native Chrome without --bridge'}
                return row

            with ThreadPoolExecutor(max_workers=args.jobs) as workers:
                futures = [workers.submit(run_one, script) for script in scripts]
                for future in as_completed(futures):
                    row = future.result()
                    results.append(row)
                    print(json.dumps(row), flush=True)
                    (OUT / 'summary.json').write_text(json.dumps(sorted(results, key=lambda x: x['script']), indent=2) + '\n', encoding='utf-8')
        finally:
            # Existing UI scripts write screenshots into their old evidence
            # folders. Do not accidentally deliver changes to those files.
            for path in list(evidence.rglob('*')):
                if path.is_file() and not path.is_relative_to(OUT.parent) and path.relative_to(evidence).as_posix() not in original:
                    path.unlink()
            shutil.copytree(saved, evidence, dirs_exist_ok=True)
    failures = [x for x in results if x['exit_code']]
    print(f'Browser scripts: {len(results) - len(failures)}/{len(results)} passed', flush=True)
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
