#!/usr/bin/env python3
"""Reach regressions, including independent BFS, crash/resume and v1 isolation."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time
from check_reach import inspect

ROOT=Path(__file__).resolve().parents[1]
EXE=ROOT/'mancala'
ORACLE=ROOT/'tests/reach_oracle'

def run(*args,rc=0):
    p=subprocess.run([str(a) for a in args],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    assert p.returncode==rc,(args,p.returncode,p.stdout[-2000:],p.stderr[-2000:])
    return p.stdout.decode()

def reach(out,initial=1,minimum=0,threads=4,*extra,rc=0):
    return run(EXE,'reach','--out',out,'--initial-stones-per-hole',initial,'--min-stones',minimum,'--threads',threads,*extra,rc=rc)

def snapshot(root,pattern='*.u64'):
    result={}
    for p in root.rglob(pattern):
        if not p.is_file() or '.work' in p.relative_to(root).parts:continue
        s=p.stat()
        with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
        result[p.relative_to(root)]=(s.st_ino,s.st_mtime_ns,s.st_size,digest)
    return result

def compare_oracle(out,initial,minimum,base):
    expect=base/f'oracle{initial}'
    print(run(ORACLE,initial,minimum,expect).strip(),flush=True)
    public=out/'reach';files,counts=inspect(public,12*initial,minimum)
    assert files=={p.relative_to(expect) for p in expect.rglob('*.u64')}
    for file in files:
        with (expect/file).open('rb') as a,(public/file).open('rb') as b:
            while x:=a.read(1<<20):assert x==b.read(len(x)),file
            assert not b.read(1)
    print(f'PASS independent naive BFS exact all IDs initial={initial} min={minimum} positions={sum(c[0] for c in counts.values())} blocks={len(files)}',flush=True)

def kill_in_layer(out,initial,minimum,layer,sig,threads=4):
    r=out/'reach';proc=subprocess.Popen([str(EXE),'reach','--out',str(out),'--initial-stones-per-hole',str(initial),'--min-stones',str(minimum),'--threads',str(threads)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        deadline=time.monotonic()+60
        while time.monotonic()<deadline:
            if proc.poll() is not None:raise AssertionError(('finished before signal',proc.returncode))
            try:
                progress=json.loads((r/'progress.json').read_text())
                if progress['layer']==layer and progress['stage']=='pairs' and progress['layer_positions_so_far']>0:
                    proc.send_signal(sig);break
            except (FileNotFoundError,json.JSONDecodeError):pass
            time.sleep(.001)
        else:raise AssertionError('signal observation timeout')
        assert proc.wait(timeout=20)==(-signal.SIGKILL if sig==signal.SIGKILL else 75)
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
    assert not (r/f'n{layer:02}').exists(),'test must interrupt unfinished layer'
    assert (r/'.work').exists()


def main():
    with tempfile.TemporaryDirectory(prefix='mancala-reach-test-') as d:
        base=Path(d);a=base/'one';b=base/'two';c=base/'resume';r1=base/'existing_table'
        reach(a,1,0,1);compare_oracle(a,1,0,base)
        reach(b,2,22,4);compare_oracle(b,2,22,base)
        # An actual R1 table, not a fake directory. reach must not change its bytes,
        # inode, timestamps, manifest, state or metadata.
        run(EXE,'solve','--out',r1,'--max-stones',6,'--threads',2)
        before=snapshot(r1,'*');reach(r1,1,0,16);after=snapshot(r1,'*');assert all(after[k]==v for k,v in before.items())
        assert (a/'reach/manifest.tsv').read_bytes()==(r1/'reach/manifest.tsv').read_bytes()
        print('PASS 1 vs 16 threads identical manifest; R1 existing table all files unchanged',flush=True)
        # Stop after two layers, then resume and extend the requested lower bound.
        reach(c,1,0,2,'--stop-after-layers',2,rc=75);r=c/'reach';old=snapshot(r);assert {p.name for p in r.glob('n??')}=={'n11','n12'}
        # Simulate rename committed before report publication. Its old manifest
        # is valid but stale; the layer journal remains authoritative.
        m=r/'manifest.tsv';lines=m.read_text().splitlines(keepends=True);m.write_text(lines[0]+''.join(x for x in lines[1:] if x.startswith('12\t')))
        reach(c,1,5,7);after=snapshot(r);assert all(after[k]==v for k,v in old.items());reach(c,1,0,3)
        assert m.read_bytes()==(a/'reach/manifest.tsv').read_bytes() and (r/'layer_counts.tsv').read_bytes()==(a/'reach/layer_counts.tsv').read_bytes()
        after=snapshot(r);assert all(after[k]==v for k,v in old.items());assert not (r/'.work').exists()
        reach(c,1,0,4,'--verify-only');print('PASS layer checkpoint/stale manifest/extension/restart; committed blocks never rewritten',flush=True)
        # Both signals interrupt an actual incomplete layer. Use 22 stones from
        # the 2-per-hole start to make the interruption observable on fast CPUs.
        for sig in (signal.SIGKILL,signal.SIGTERM):
            p=base/f'kill{sig}';kill_in_layer(p,2,22,22,sig)
            old=snapshot(p/'reach');assert old;reach(p,2,22,16);assert (p/'reach/manifest.tsv').read_bytes()==(b/'reach/manifest.tsv').read_bytes()
            after=snapshot(p/'reach');assert all(after[k]==v for k,v in old.items());print(f'PASS actual {sig.name} during incomplete layer; resumed manifest and committed files identical',flush=True)
        # Corrupt a committed block without changing file size: a resume must
        # refuse, not discard a previously published layer or infer zero IDs.
        p=next((c/'reach').rglob('*.u64'));orig=p.read_bytes();p.write_bytes(bytes([orig[0]^1])+orig[1:]);reach(c,1,0,2,rc=2);assert p.read_bytes()!=orig;p.write_bytes(orig)
        # Missing data must also be rejected. Restore the exact bytes afterward.
        missing=p.with_suffix('.hold');p.rename(missing);reach(c,1,0,2,rc=2);missing.rename(p)
        reach(c,2,22,2,rc=2);reach(c,1,0,2,'--verify-only')
        print('PASS corrupted/missing committed file and different initial position rejected',flush=True)
        # Explicit separate destination, without accessing the R1 table at all.
        x=base/'separate';run(EXE,'reach','--out',base/'not_a_table','--reach-dir',x,'--initial-stones-per-hole',1,'--min-stones',0,'--threads',2)
        assert not (base/'not_a_table').exists() and (x/'manifest.tsv').read_bytes()==(a/'reach/manifest.tsv').read_bytes()
        print('PASS separate reach directory without win table',flush=True)
    print('ALL REACH TEST GROUPS PASS',flush=True)

if __name__=='__main__':main()
