#!/usr/bin/env python3
"""Optional production-scale regression. Uses ~4 GB disk in a temporary directory.
Pass --reference-dir with an existing 48..43 reach directory to skip its regeneration.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile
from check_reach import inspect
from test_reach import EXE, ROOT, snapshot


def run(*args, rc=0):
    p=subprocess.run([str(a) for a in args])
    assert p.returncode==rc,(args,p.returncode,rc)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--reference-dir',type=Path);args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='mancala-full-reach-') as td:
        base=Path(td);a=args.reference_dir or base/'ref';b=base/'resume'
        if args.reference_dir is None:run(EXE,'reach','--reach-dir',a,'--threads',4,'--min-stones',43)
        inspect(a,48,43,True)
        run(EXE,'reach','--reach-dir',b,'--threads',16,'--min-stones',43,'--stop-after-layers',5,rc=75)
        old=snapshot(b);assert old and not (b/'n43').exists()
        run(EXE,'reach','--reach-dir',b,'--threads',16,'--min-stones',43)
        assert (a/'manifest.tsv').read_bytes()==(b/'manifest.tsv').read_bytes()
        assert (a/'layer_counts.tsv').read_bytes()==(b/'layer_counts.tsv').read_bytes()
        after=snapshot(b);assert all(after[k]==v for k,v in old.items())
        run(EXE,'reach','--reach-dir',b,'--min-stones',43,'--verify-only')
        print('PASS full 48..43 4-thread reference vs 16-thread stop/resume: every block SHA-256 identical; committed files unchanged',flush=True)
    print('ALL FULL REACH TEST GROUPS PASS',flush=True)

if __name__=='__main__':main()
