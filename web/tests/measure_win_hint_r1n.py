"""Deterministic reachable-position sample; independent Python table reader.
Run from any directory: python tests/measure_win_hint_r1n.py
"""
import json
import random
import sys
from pathlib import Path
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from model import INITIAL, moves, terminal, action_value
from webdata import Reader

R=Reader(ROOT/'site/data')
class Incomplete(Exception): pass

def evaluate(p):
    actions=R.actions(p)
    win=[a for a in actions if a['value']==1]
    if len(win)<2 or any(a['value'] is None for a in actions):return actions,None
    positions=set();nodes=0
    def enter():
        nonlocal nodes
        nodes+=1
        if nodes>128:raise Incomplete()
    def own(q):
        enter();t=terminal(q)
        if t is not None:
            if t!=1:raise Incomplete()
            return Fraction(1),Fraction(1),6
        vals=[]
        for _,r,same,_,_ in moves(q):
            if terminal(r) is None:
                positions.add(r)
                if len(positions)>96:raise Incomplete()
            v=action_value(R.value(r),same)
            if v is None:raise Incomplete()
            vals.append(v)
        if not sum(vals):raise Incomplete()
        ratio=Fraction(sum(vals),len(vals));return ratio,ratio,sum(vals)
    def opponent(q,left):
        enter();t=terminal(q)
        if t is not None:
            if t!=0:raise Incomplete()
            return Fraction(1),Fraction(1),6
        if not left:raise Incomplete()
        vals=[opponent(r,left-1) if same else own(r) for _,r,same,_,_ in moves(q)]
        return min(v[0] for v in vals),sum(v[1] for v in vals)/len(vals),min(v[2] for v in vals)
    try:
        scores=[(a['hole']-1,*(own(tuple(a['board'])) if a['same'] else opponent(tuple(a['board']),3))) for a in win]
        return actions,scores
    except Incomplete:return actions,None

@lru_cache(maxsize=None)
def distance(p):
    if terminal(p) is not None:return 0
    winning=R.value(p)==1
    candidates=[1+distance(q) for _,q,same,_,_ in moves(p) if action_value(R.value(q),same)==int(winning)]
    return (min if winning else max)(candidates)

def report():
    rng=random.Random(20261212);layers=defaultdict(set)
    for _ in range(1400):
        p=INITIAL
        while terminal(p) is None:
            n=sum(p)
            if 2<=n<=20 and len(layers[n])<250:layers[n].add(p)
            p=rng.choice(list(moves(p)))[1]
    nwin=nmulti=complete=diff=mean_diff=count_diff=0; totals=defaultdict(lambda:[0.,0.,0.]);fixtures={};sizes={};dtm_n=0;dtm_sum=[0.,0.,0.]
    for n,ps in sorted(layers.items()):
        sizes[n]=len(ps)
        for p in sorted(ps):
            actions,sc=evaluate(p);wins=[a for a in actions if a['value']==1]
            nwin+=bool(wins);nmulti+=len(wins)>=2
            if not wins and 'loss' not in fixtures:fixtures['loss']={'board':p,'wins':[],'scores':None}
            if len(wins)==1 and 'single' not in fixtures:fixtures['single']={'board':p,'wins':[wins[0]['hole']-1],'scores':None}
            if sc is None:
                if len(wins)>=2 and 'bounded' not in fixtures:fixtures['bounded']={'board':p,'wins':[a['hole']-1 for a in wins],'scores':None}
                continue
            complete+=1
            def selected(key):
                high=max(key(v) for v in sc);return [v for v in sc if key(v)==high]
            primary=selected(lambda v:(v[1],v[2]));mean=selected(lambda v:(v[2],v[1]));count=selected(lambda v:(v[3],v[1],v[2]))
            diff+=len(primary)<len(sc);mean_diff+=set(primary)!=set(mean);count_diff+=set(primary)!=set(count)
            for label,chosen in [('worst_then_mean',primary),('mean_then_worst',mean),('count_then_ratio',count),('uniform',sc)]:
                for j in range(3):totals[label][j]+=float(sum(v[j+1] for v in chosen)/len(chosen))
            if n<=8:
                ds={a['hole']-1:1+distance(tuple(a['board'])) for a in wins};dtm_n+=1
                dtm_sum[0]+=min(ds.values());dtm_sum[1]+=sum(ds[v[0]] for v in primary)/len(primary);dtm_sum[2]+=sum(ds.values())/len(ds)
            ranked=sorted(sc,key=lambda v:(-v[1],-v[2]));rankmap={};previous=None
            for i,v in enumerate(ranked):
                if previous!=(v[1],v[2]):rank=i+1;previous=v[1],v[2]
                rankmap[v[0]]=rank
            fixture={'board':p,'wins':[a['hole']-1 for a in wins],'scores':[{'hole':v[0],'worst':float(v[1]),'mean':float(v[2]),'count':v[3],'rank':rankmap[v[0]]} for v in sc]}
            if len(primary)<len(sc):
                fixtures.setdefault('different',fixture)
                if any(a['same'] for a in wins) and any(not a['same'] for a in wins):fixtures.setdefault('mixed',fixture)
                if len(primary)>1:fixtures.setdefault('top_tie',fixture)
            else:fixtures.setdefault('tie',fixture)
            if set(primary)!=set(mean):fixtures.setdefault('mean_conflict',fixture)
            if n>=12 and len(primary)<len(sc):fixtures.setdefault('midgame',fixture)
    # Opening with one stone in each hole, for real child match UI.
    start=(1,)*12;acts,sc=evaluate(start)
    if sc:
        order=sorted(sc,key=lambda v:(-v[1],-v[2]));rankmap={};previous=None
        for i,v in enumerate(order):
            if previous!=(v[1],v[2]):rank=i+1;previous=v[1],v[2]
            rankmap[v[0]]=rank
        fixtures['one_start']={'board':start,'wins':[a['hole']-1 for a in acts if a['value']==1],'scores':[{'hole':v[0],'worst':float(v[1]),'mean':float(v[2]),'count':v[3],'rank':rankmap[v[0]]} for v in sc]}
    out={'seed':20261212,'games':1400,'sample_by_stones':sizes,'positions':sum(sizes.values()),'winning_positions':nwin,'multi_win_positions':nmulti,'complete_comparisons':complete,'distinct_best':diff,'mean_policy_differs':mean_diff,'count_policy_differs':count_diff,'averages':{k:[v/complete for v in vs] for k,vs in totals.items()},'dtm_le8':{'positions':dtm_n,'optimal_worst_case_plies':dtm_sum[0]/dtm_n,'rank_policy_worst_case_plies':dtm_sum[1]/dtm_n,'uniform_worst_case_plies':dtm_sum[2]/dtm_n},'fixtures':fixtures}
    path=ROOT/'tests/fixtures/win_hint_r1n.json';path.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in out.items() if k!='fixtures'},ensure_ascii=False,indent=2))

if __name__=='__main__':report()
