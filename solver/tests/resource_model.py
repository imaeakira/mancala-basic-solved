#!/usr/bin/env python3
"""Exact matrix dimensions and dependency-cache trace (not game values)."""
import math, collections
N=lambda a:math.comb(a+5,5)
def pos(a,b):return N(a)*N(b)
def raw(a,b):return (pos(a,b)+7)//8
def mat(a,b):return N(a)*((N(b)+63)//64)*8
def groups(a,b):
    out=set()
    for i in range(6):
        for k in range(1,a+1):
            g=(i+k+1)//7
            if not g:continue
            z=sum(7<=p%14<=12 for p in range(i+1,i+k+1))
            A,B=a-g-z,b+z
            assert A>=0 and A+B<a+b
            same=(i+k)%7==6
            out.add((A,B,False) if same else (B,A,True))
    return sorted(out)

def model(cap=4*2**30,lim=48):
    cache=collections.OrderedDict(); used=0; reads=readbytes=transbytes=hits=0; by=[]
    for n in range(lim+1):
        before=(reads,readbytes,transbytes,hits)
        for a in range(1,n//2+1):
            b=n-a
            for A,B in [(a,b)]+([] if a==b else [(b,a)]):
                for x,y,t in groups(A,B):
                    key=(x,y,t);sz=mat(y,x) if t else mat(x,y)
                    if key in cache:cache.move_to_end(key);hits+=1;continue
                    while cache and used+sz>cap:
                        _,s=cache.popitem(last=False);used-=s
                    cache[key]=sz;used+=sz;reads+=1;readbytes+=raw(x,y);transbytes+=raw(x,y) if t else 0
        by.append((n,reads-before[0],readbytes-before[1],transbytes-before[2],hits-before[3]))
    return reads,readbytes,transbytes,hits,by
if __name__=='__main__':
    maxmat=max((mat(a,b),a,b) for a in range(49) for b in range(49-a))
    maxraw=max((raw(a,b),a,b) for a in range(49) for b in range(49-a))
    print('max matrix bytes,A,B=',maxmat,'max raw=',maxraw,'max row count=',N(48))
    print('all raw bytes=',sum(raw(a,b) for a in range(49) for b in range(49-a)))
    for cap in (4,8):
      for lim in (20,27,32,40,48):
        reads,bs,ts,hits,by=model(cap*2**30,lim=lim);print(f'cache_GiB={cap} N={lim} cache misses={reads} hits={hits} decompressed_bytes={bs} transposed_raw_bytes={ts}')
        if lim==48:
            for n,rd,bs,ts,hi in by[-8:]: print(f'layer={n} misses={rd} raw_read_bytes={bs} transposed_bytes={ts} hits={hi}')
