#!/usr/bin/env python3
"""No network, no external data. All fixtures are temporary and generated locally."""
import csv, hashlib, math, os, pathlib, shutil, signal, subprocess, tempfile, time, zlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
EXE=ROOT/'mancala'; CORE=ROOT/'tests/test_core'

def run(*args, rc=0, show=True):
    r=subprocess.run([str(x) for x in args],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if r.returncode!=rc:
        raise AssertionError((args,r.returncode,rc,r.stdout[-1500:],r.stderr[-1500:]))
    if show:
        for v in (r.stdout,r.stderr):
            if v: print(v.decode(errors='replace').strip(),flush=True)
    return r.stdout

def solve(p,n,t, *args,rc=0):
    return run(EXE,'solve','--out',p,'--max-stones',n,'--threads',t,*args,rc=rc,show=False)

def manifest(p): return (p/'manifest.tsv').read_bytes()

def inspect(p,N):
    rows=list(csv.DictReader((p/'manifest.tsv').open(),delimiter='\t'))
    assert [(int(r['n']),int(r['A']),int(r['B'])) for r in rows]==[(n,a,n-a) for n in range(N+1) for a in range(n+1)]
    total=0
    for r in rows:
        n,a,b=map(int,(r['n'],r['A'],r['B'])); count=math.comb(a+5,5)*math.comb(b+5,5)
        assert int(r['positions'])==count and int(r['bytes'])==(count+7)//8
        f=p/'blocks'/f'n{n:02}'/f'A{a:02}_B{b:02}.bits'; z=f.with_suffix('.bits.z'); assert f.exists()!=z.exists()
        if z.exists():
            d=zlib.decompressobj(); raw=d.decompress(z.read_bytes())+d.flush(); assert d.eof and not d.unused_data and not d.unconsumed_tail
        else: raw=f.read_bytes()
        assert len(raw)==int(r['bytes']) and hashlib.sha256(raw).hexdigest()==r['sha256']
        assert sum(x.bit_count() for x in raw)==int(r['wins'])
        if count%8: assert raw[-1]>>(count%8)==0
        assert run(EXE,'cat','--out',p,a,b,show=False)==raw
        total+=count
    assert total==math.comb(N+12,12)
    print(f'PASS independent Python format/SHA/wins/padding/cat blocks={len(rows)} positions={total}',flush=True)

def snapshot(p):
    return {f.relative_to(p):(f.stat().st_ino,f.stat().st_mtime_ns,hashlib.sha256(f.read_bytes()).digest()) for f in (p/'blocks').rglob('*.bits*') if not f.name.endswith('.tmp')}

def main():
    run(CORE,'basic')
    with tempfile.TemporaryDirectory(prefix='mancala-r1-test-') as temp:
        base=pathlib.Path(temp); a,b,c,d=[base/x for x in 'abcd']; N=14
        solve(a,N,1,'--raw','--cache-mb',0)
        solve(b,N,16,'--zlib-level',1)
        assert manifest(a)==manifest(b)
        print('PASS 1-thread raw/no-cache vs 16-thread zlib/cache: identical 120-row manifest',flush=True)
        inspect(b,N)
        run(CORE,'exhaustive',b,N)
        solve(c,N,4,'--stop-after-blocks',9,rc=75)
        before=snapshot(c); assert len(before)==9 and (c/'state/A01_B02.rec').exists() and not (c/'state/A02_B01.rec').exists()
        # Simulate a crash after block publication but before the record, and an interrupted manifest rebuild.
        orphan=c/'blocks/n03/A02_B01.bits.z'; orphan.write_bytes(b'not committed'); (c/'manifest.tsv').write_text('torn manifest\n'); (c/'state/A02_B01.rec.tmp').write_text('partial journal\n')
        solve(c,N,7,'--zlib-level',3)
        assert manifest(c)==manifest(b) and all(snapshot(c)[k]==v for k,v in before.items())
        print('PASS stop-after=9 (half pair), orphan/partial record/stale manifest recovery; completed block bytes/inode/mtime unchanged',flush=True)
        # Actual hard kill; the solver may be killed at any instruction. The N=18 job is long enough to observe several commits.
        p=subprocess.Popen([str(EXE),'solve','--out',str(d),'--max-stones','18','--threads','4'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                recs=list((d/'state').glob('*.rec'))
                if len(recs)>=15 and p.poll() is None:
                    p.kill(); break
                if p.poll() is not None: raise AssertionError('process completed before kill')
                time.sleep(.001)
            else: raise AssertionError('kill observation timeout')
            assert p.wait()==-signal.SIGKILL
        finally:
            if p.poll() is None:p.kill();p.wait()
        solve(d,N,3)
        assert manifest(d)==manifest(b)
        print(f'PASS real SIGKILL after >=15 commits; resumed manifest identical (observed {len(recs)} records)',flush=True)
        # Real SIGTERM; verify a new job can recover after normal interrupt handling.
        e=base/'term';p=subprocess.Popen([str(EXE),'solve','--out',str(e),'--max-stones','18','--threads','4'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if len(list((e/'state').glob('*.rec')))>=12 and p.poll() is None:p.terminate();break
                if p.poll() is not None:raise AssertionError('process completed before SIGTERM')
                time.sleep(.001)
            else:raise AssertionError('term observation timeout')
            assert p.wait(timeout=15)==75
        finally:
            if p.poll() is None:p.kill();p.wait()
        solve(e,N,2);assert manifest(e)==manifest(b)
        print('PASS real SIGTERM (rc=75) and resume',flush=True)
        # Legacy fixture from frozen original code, not from new bits.
        old=base/'old.raw';run(CORE,'legacy-fixture',N,old)
        report=run(EXE,'compare_legacy','--out',b,'--legacy',old,'--legacy-n',N,show=False).decode();assert f'legacy_checked={math.comb(N+12,12)} mismatches=0 invalid_codes=0' in report
        print('PASS '+report.splitlines()[-1],flush=True)
        # Change one actual code and ensure comparator reports an exact discrepancy.
        with old.open('r+b') as f:
            x=f.read(1)[0];f.seek(0);f.write(bytes([(x&~3)|1])) # all-empty is win=2, now lose=1
        report=run(EXE,'compare_legacy','--out',b,'--legacy',old,'--legacy-n',N,rc=1,show=False).decode();assert 'mismatches=1 invalid_codes=0' in report and 'MISMATCH (0,0,0,0,0,0) (0,0,0,0,0,0)' in report
        print('PASS legacy comparator detects injected mismatch',flush=True)
        # File corruption must be an error, never interpreted as a loss or missing block.
        f=b/'blocks/n02/A01_B01.bits.z';orig=f.read_bytes();f.write_bytes(orig[:-1]+bytes([orig[-1]^1]));run(EXE,'cat','--out',b,1,1,rc=2,show=False);f.write_bytes(orig)
        run(EXE,'query','--out',b,0,0,0,0,0,1,1,0,0,0,0,0)
        run(EXE,'root_report','--out',b,rc=2,show=False)
        print('PASS corrupted block rejected, query succeeds, unavailable 48-stone root rejected',flush=True)
        # A missing journal record behind a published manifest is data loss, not an orphan.
        lost=base/'lost_record'; solve(lost,4,2); block=lost/'blocks/n04/A02_B02.bits.z'; before=block.read_bytes(); (lost/'state/A02_B02.rec').unlink()
        solve(lost,4,2,rc=2); assert block.read_bytes()==before
        print('PASS published manifest with missing journal record refuses resume without deleting published block',flush=True)
        run(CORE,'budget',base/'compressed_budget')
        run(EXE,'solve','--out',base/'disk','--max-stones',48,'--raw','--disk-limit-gb',1,rc=2,show=False)
        print('PASS raw disk budget refusal',flush=True)
    print('ALL TEST GROUPS PASS',flush=True)

if __name__=='__main__': main()
