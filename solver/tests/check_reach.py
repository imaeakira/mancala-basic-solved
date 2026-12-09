#!/usr/bin/env python3
"""Independent streaming checker for the public v1.1 bytes. Standard library only."""
import argparse
import array
import csv
import hashlib
import math
import pathlib
import sys
from collections import defaultdict

HEADER = ['n', 'A', 'B', 'count', 'sha256']
REFERENCE = {48:(12,0), 47:(343,0), 46:(12635,0), 45:(548625,0), 44:(15524858,0), 43:(192894462,262)}

def inspect(root, top, minimum, reference=False):
    root=pathlib.Path(root)
    counts={n:[0,0] for n in range(minimum,top+1)}
    files=set()
    previous=(-1,-1)
    with (root/'manifest.tsv').open(encoding='utf-8', newline='') as f:
        reader=csv.DictReader(f,delimiter='\t')
        assert reader.fieldnames==HEADER,reader.fieldnames
        for r in reader:
            assert set(r)==set(HEADER) and all(v is not None for v in r.values())
            n,a,b,count=map(int,(r['n'],r['A'],r['B'],r['count']))
            assert minimum<=n<=top and 0<=a<=n and b==n-a and (n,a)>previous
            previous=(n,a)
            bound=math.comb(a+5,5)*math.comb(b+5,5)
            assert 0<count<=bound
            p=root/f'n{n:02}'/f'A{a:02}_B{b:02}.u64';files.add(p.relative_to(root))
            assert p.stat().st_size==8*count,(p,count)
            sha=hashlib.sha256();seen=0;last=-1
            with p.open('rb') as data:
                while raw:=data.read(1<<20):
                    assert len(raw)%8==0;sha.update(raw);ids=array.array('Q');ids.frombytes(raw)
                    assert ids.itemsize==8
                    if sys.byteorder!='little':ids.byteswap()
                    # Check within and between every chunk. No reliance on reach's bitmap.
                    assert ids[0]>last and ids[-1]<bound,(p,last)
                    assert all(x<y for x,y in zip(ids,ids[1:])),p
                    seen+=len(ids);last=ids[-1]
            assert seen==count and sha.hexdigest()==r['sha256'],p
            counts[n][0]+=count
            if a==0 or b==0:counts[n][1]+=count
    assert files=={p.relative_to(root) for p in root.rglob('*.u64') if '.work' not in p.relative_to(root).parts}
    with (root/'layer_counts.tsv').open(encoding='utf-8',newline='') as f:
        r=csv.DictReader(f,delimiter='\t');assert r.fieldnames==['n','count','terminal']
        actual=[(int(row['n']),int(row['count']),int(row['terminal'])) for row in r]
    assert actual==[(n,*counts[n]) for n in range(minimum,top+1)],(actual,counts)
    if reference:
        for n in counts:assert tuple(counts[n])==REFERENCE[n],(n,counts[n])
    print(f'PASS independent reach format/SHA/order/range/counts blocks={len(files)} positions={sum(x[0] for x in counts.values())} terminal={sum(x[1] for x in counts.values())}',flush=True)
    return files,counts

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('reach_dir');p.add_argument('--top',type=int,default=48);p.add_argument('--min-stones',type=int,default=43);p.add_argument('--reference',action='store_true');a=p.parse_args();inspect(a.reach_dir,a.top,a.min_stones,a.reference)
