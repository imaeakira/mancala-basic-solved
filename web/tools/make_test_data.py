"""Small complete retrograde tables: memoized DFS over the acyclic graph."""
import argparse,csv,hashlib,tempfile
from pathlib import Path
from functools import lru_cache
from itertools import product
from math import comb
from model import *
from webdata import HEADER,stem
from to_web import convert

@lru_cache(maxsize=None)
def compositions(m): return tuple(unrank(m,i) for i in range(N6[m]))
class Solver:
    def __init__(self,max_n):
        self.max_n=max_n
        self.ranks=[{x:i for i,x in enumerate(compositions(m))} for m in range(max_n+1)]
        self.cache={(A,n-A):bytearray(N6[A]*N6[n-A]) for n in range(max_n+1) for A in range(n+1)}
    def solve(self,p,A=None,B=None,i=None):
        a,b=p[:6],p[6:]
        if A is None: A,B=sum(a),sum(b)
        if i is None: i=self.ranks[A][a]*N6[B]+self.ranks[B][b]
        block=self.cache[A,B]; v=block[i]
        if v: return v-1
        if A==0: v=1
        elif B==0: v=0
        else:
            v=0
            for h in range(6):
                if a[h]:
                    q,same,_,_=sow(p,h)
                    if action_value(self.solve(q),same)==1: v=1; break
        block[i]=v+1; return v
    def write(self,root):
        root=Path(root); root.mkdir(parents=True,exist_ok=True)
        with (root/'manifest.tsv').open('w',encoding='utf-8',newline='') as f:
            wr=csv.writer(f,delimiter='\t',lineterminator='\n'); wr.writerow(HEADER)
            for n in range(self.max_n+1):
                for A in range(n+1):
                    B=n-A; size=N6[A]*N6[B]; bits=bytearray((size+7)//8); wins=0
                    for i,(a,b) in enumerate(product(compositions(A),compositions(B))):
                        v=self.solve(a+b,A,B,i)
                        if v: bits[i//8]|=1<<(i%8); wins+=1
                    path=root/'blocks'/(stem(A,B)+'.bits'); path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(bits)
                    wr.writerow([n,A,B,size,wins,len(bits),hashlib.sha256(bits).hexdigest()])
                print(f'layer {n}: {comb(n+11,11):,}',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('--max-stones',type=int,choices=range(0,15),default=10);p.add_argument('--raw-output',type=Path);p.add_argument('--dense-max',type=int,default=42);p.add_argument('--reach-board',help='12 comma-separated counts: development seed for sparse fixtures');p.add_argument('--workers',type=int,default=1);a=p.parse_args()
    if a.dense_max<a.max_stones and not a.reach_board:p.error('sparse development requires --reach-board')
    def run(raw):
        Solver(a.max_stones).write(raw)
        if a.dense_max<a.max_stones:
            from make_reach_fixture import write_reach
            board=validate(map(int,a.reach_board.split(',')))
            if sum(board)>a.max_stones:p.error('seed outside small table')
            write_reach(raw,board,a.dense_max)
        convert(raw,a.output,dense_max=a.dense_max,workers=a.workers)
    if a.raw_output:
        if a.raw_output.exists():raise FileExistsError(a.raw_output)
        run(a.raw_output)
    else:
        with tempfile.TemporaryDirectory() as t:run(t)
if __name__=='__main__':main()
