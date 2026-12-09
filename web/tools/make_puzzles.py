"""Deterministic stratified sampling of positions with one or two winning moves."""
import argparse,random
from collections import defaultdict
from pathlib import Path
from model import N6,unrank
from webdata import Reader,json_write

def generate(reader,per_level=30,seed=20261208,attempts=20000):
    rng=random.Random(seed); buckets=defaultdict(list); seen=set()
    # Sample blocks by stratum, not by global cardinality; avoids starving endgames.
    eligible=[b for b in reader.blocks.values() if b['A'] and b['B'] and b.get('published_wins',b['wins'])]
    max_n=max((b['n'] for b in eligible),default=0)
    groups={1:[b for b in eligible if b['n']<=min(8,max_n)],2:[b for b in eligible if 5<=b['n']<=min(20,max_n)],3:[b for b in eligible if 9<=b['n']<=max_n]}
    for level,blocks in groups.items():
        if not blocks: continue
        for _ in range(attempts):
            if len(buckets[level])>=per_level: break
            b=rng.choice(blocks); A,B=b['A'],b['B']; i=reader.number_at(b,rng.randrange(b.get('count',b['positions']))); a,j=divmod(i,N6[B]); p=unrank(A,a)+unrank(B,j)
            if p in seen or reader.value(p)!=1: continue
            acts=reader.actions(p); wins=[a['hole'] for a in acts if a['value']==1]
            if any(a['value'] is None for a in acts) or not (1<=len(wins)<= (2 if level==1 else 1)) or len(wins)==len(acts): continue
            # Require more choices at higher difficulty. No claim of human calibration.
            if len(acts)<(2 if level==1 else 3): continue
            if level==3 and len(acts)<4: continue
            seen.add(p); buckets[level].append(dict(board=list(p),level=level,stones=sum(p),winning= wins,actions=acts))
    puzzles=[]
    for level in (1,2,3):
        for p in sorted(buckets[level],key=lambda p:(p['stones'],len(p['actions']),p['board'])):
            p['id']=f'L{level}-{len(puzzles)+1:04d}'; puzzles.append(p)
    return dict(version=1,rules='mancala-basic-48',seed=seed,requested_per_level=per_level,counts={str(i):len(buckets[i]) for i in (1,2,3)},puzzles=puzzles)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('data',type=Path); p.add_argument('output',type=Path); p.add_argument('--per-level',type=int,default=30); p.add_argument('--seed',type=int,default=20261208); p.add_argument('--attempts',type=int,default=20000);p.add_argument('--require-count',action='store_true'); a=p.parse_args()
    if a.per_level<1 or a.attempts<1: p.error('positive per-level and attempts required')
    result=generate(Reader(a.data),a.per_level,a.seed,a.attempts)
    if a.require_count and any(v<a.per_level for v in result['counts'].values()):raise ValueError('not enough puzzles; increase attempts')
    json_write(a.output,result); print(result['counts'])
if __name__=='__main__':main()
