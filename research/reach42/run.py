#!/usr/bin/env python3
"""Linux/WSL2 launcher: validate local web manifest, then exec the bounded C++ process."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SHA = re.compile(r"[0-9a-f]{64}\Z")


def checked_index(root: Path, initial: int) -> bytes:
    def need(ok, msg):
        if not ok:
            raise ValueError(msg)
    def integer(obj, key):
        v = obj[key]
        need(type(v) is int and v >= 0, f"invalid integer {key}")
        return v
    def sha(v):
        return isinstance(v, str) and SHA.fullmatch(v) is not None
    data = json.loads((root / "manifest.json").read_bytes())
    need(data['version'] == 2 and data['rules'] == 'mancala-basic-48' and
         data['compression'] == 'deflate-raw' and data['chunk_positions'] == 524288 and
         data['sparse_page_positions'] == 4096, 'unsupported web format')
    boundary = integer(data, 'dense_max')
    need(initial != 4 or boundary == 42, 'production dense_max must be 42')
    top = initial * 12
    expected = {(n,a,n-a) for n in range(top+1) for a in range(n+1)}
    rows = {}
    for r in data['blocks']:
        n,a,b = [integer(r,k) for k in ('n','A','B')]
        key = n,a,b
        need(n <= 48 and a+b == n and key not in rows, 'bad/duplicate partition')
        pos,count,wins,chunks,size,fullwins = [integer(r,k) for k in ('positions','count','published_wins','chunks','dat_bytes','wins')]
        kind = 'dense' if n <= boundary else 'sparse'
        need(r['kind'] == kind and pos == math.comb(a+5,5)*math.comb(b+5,5) and
             wins <= count <= pos and fullwins <= pos and sha(r['source_sha256']), 'bad block metadata')
        if kind == 'dense':
            need(count == pos and wins == fullwins and chunks == (pos+524287)//524288, 'bad dense metadata')
            reach_sha = '-'
        else:
            need(chunks == (count+4095)//4096 and (sha(r['reach_sha256']) if count else r['reach_sha256'] is None), 'bad sparse metadata')
            reach_sha = r['reach_sha256'] or '-'
        need(bool(chunks) == bool(size), 'bad data size')
        rows[key] = (n,a,b,kind,pos,count,wins,chunks,size,r['source_sha256'],reach_sha)
    need(expected <= rows.keys(), 'manifest misses a required partition')
    header = 'n A B kind positions count published_wins chunks dat_bytes source_sha256 reach_sha256\n'
    return (header + ''.join(' '.join(map(str,rows[k]))+'\n' for k in sorted(expected))).encode()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--initial-stones-per-hole',type=int,choices=range(1,5),default=4)
    p.add_argument('--min-stones',type=int,default=0)
    p.add_argument('--threads',type=int,choices=range(1,17),default=16)
    p.add_argument('--memory-mib',type=int,default=7000,help='address-space cap, 64..7000 MiB')
    p.add_argument('--disk-limit-gb',type=int,default=60,help='decimal GB, 1..60')
    p.add_argument('--web-data',type=Path,help='local directory containing manifest.json and nXX/ files; omit for counts only')
    p.add_argument('--sha-all',action='store_true',help='also hash sorted IDs in dense partitions (extra time)')
    p.add_argument('--sparse-above',type=int,default=42,help='test-only representation threshold; 42 required for initial=4')
    p.add_argument('--stop-after-layers',type=int,help='test: stop after K new commits (exit 75)')
    args = p.parse_args()
    binary = HERE/'reach42'
    cmd = [str(binary),'--out',str(args.out.resolve()),'--initial-stones-per-hole',str(args.initial_stones_per_hole),'--min-stones',str(args.min_stones),'--threads',str(args.threads),'--memory-mib',str(args.memory_mib),'--disk-limit-gb',str(args.disk_limit_gb),'--sparse-above',str(args.sparse_above)]
    if args.sha_all: cmd += ['--sha-all']
    if args.stop_after_layers is not None: cmd += ['--stop-after-layers',str(args.stop_after_layers)]
    if args.initial_stones_per_hole == 4:
        cmd += ['--reference-tsv',str(HERE/'data/published_reach_43_48.tsv')]
    if args.web_data:
        root = args.web_data.resolve()
        if args.out.resolve() == root or root in args.out.resolve().parents:
            raise ValueError('output must be outside the input web directory')
        index = checked_index(root,args.initial_stones_per_hole)
        # Private anonymous in-memory file; survives exec, no scratch file or cleanup race.
        fd = os.memfd_create('reach42-web-index',0)
        with os.fdopen(os.dup(fd),'wb') as f: f.write(index)
        os.lseek(fd,0,os.SEEK_SET)
        os.set_inheritable(fd,True)
        cmd += ['--web-data',str(root),'--web-index',f'/proc/self/fd/{fd}']
    os.execv(binary,cmd)

if __name__ == '__main__':
    try: main()
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f'ERROR: {e}',file=sys.stderr);sys.exit(2)
