#!/usr/bin/env python3
"""Exact logical bytes for worst-case dense reach bitmaps and pair matrices."""
from math import comb

def size(a,b):
    return comb(a+5,5)*((comb(b+5,5)+63)//64)*8

for top in (12,24,36,42):
    disk=sum(size(a,n-a) for n in range(top+1) for a in range(n+1))
    pair,n,a=max((2*size(a,n-a)+2*size(n-a,a),n,a) for n in range(top+1) for a in range(n//2+1))
    print(f'top={top} bitmap_bytes={disk} max_4_matrices={pair} n={n} A={a} B={n-a}')
    if top==42:
        sparse=208980935*8
        print(f'full_disk_payload_upper={disk+sparse} margin={64*1024**2} default_cap={60*10**9}')
