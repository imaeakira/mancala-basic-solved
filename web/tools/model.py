"""rules.md / format.md v1. Boards use side-to-move perspective."""
from math import comb
MAX=48
N6=tuple(comb(m+5,5) for m in range(MAX+1))
INITIAL=(4,)*12

def validate(p):
    p=tuple(p)
    if len(p)!=12 or any(type(x) is not int or x<0 for x in p) or sum(p)>MAX: raise ValueError('12 nonnegative integers, total <=48 required')
    return p

def terminal(p):
    if not any(p[:6]): return 1
    if not any(p[6:]): return 0
    return None

def rank(x):
    m=sum(x); r=0
    for j,v in enumerate(x[:5]):
        k=5-j; r+=comb(m+k,k)-comb(m-v+k,k); m-=v
    return r

def unrank(m,r):
    if not 0<=r<N6[m]: raise ValueError('rank out of range')
    result=[]
    for k in range(5,0,-1):
        v=0
        while r>=comb(m-v+k-1,k-1):
            r-=comb(m-v+k-1,k-1); v+=1
        result.append(v); m-=v
    return tuple(result+[m])

def locate(p):
    a,b=p[:6],p[6:]; A,B=sum(a),sum(b)
    return A,B,rank(a)*N6[B]+rank(b)

def sow(p,h):
    """Zero based hole; also supports format.md terminal sow illustrations."""
    if not 0<=h<6 or not p[h]: raise ValueError('illegal hole')
    q=list(p[:6])+[0]+list(p[6:])+[0]; k=q[h]; q[h]=0
    loops,rem=divmod(k,14)
    if loops: q=[v+loops for v in q]
    for j in range(1,rem+1): q[(h+j)%14]+=1
    last=(h+k)%14; same=last in (6,13)
    a,b=tuple(q[:6]),tuple(q[7:13])
    return (a+b if same else b+a),same,last,(q[6],q[13])

def moves(p):
    if terminal(p) is None:
        for h in range(6):
            if p[h]:
                child,same,last,goals=sow(p,h)
                yield h,child,same,last,goals

def action_value(value,same): return None if value is None else (value if same else 1-value)
