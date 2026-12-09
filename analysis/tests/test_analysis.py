#!/usr/bin/env python3
"""Independent Python oracle: physical sowing ring, lexicographic enumeration, minimax."""
import csv, hashlib, math, struct, subprocess, tempfile, zlib
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RULES='rightmost leftmost extra_right fewest_own most_goals avoid_reply_extra finish_extra_own finish_safe_extra_own'.split()
def run(*args,ok=True):
    p=subprocess.run(list(map(str,args)),cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    assert (p.returncode==0)==ok,(args,p.returncode,p.stdout[-3000:]);return p.stdout
def rows(path):
    with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def board(r):return tuple(map(int,r['A_row'].split(','))),tuple(map(int,r['B_row'].split(',')))
def ml(s):return tuple(int(i)-1 for i in s.split(',')) if s!='-' else ()
def legal(a,b):return tuple(i for i in range(6) if a[i]) if sum(a) and sum(b) else ()
def sow(a,b,i):
    x=list(a)+[0]+list(b)+[0];k=x[i];x[i]=0;p=i
    for _ in range(k):p=(p+1)%14;x[p]+=1
    return tuple(x[:6]),tuple(x[7:13]),p in (6,13),x[6]+x[13]
def nxt(a,b,i):
    x,y,s,g=sow(a,b,i);return (x,y,s) if s else (y,x,s)
@lru_cache(None)
def comps(m,k=6):
    if k==1:return [(m,)]
    return [(i,)+r for i in range(m+1) for r in comps(m-i,k-1)]
@lru_cache(None)
def brute(a,b):
    if not sum(a):return True
    if not sum(b):return False
    for i in legal(a,b):
        x,y,s=nxt(a,b,i)
        if brute(x,y)==s:return True
    return False
@lru_cache(None)
def can_finish(a):
    if not sum(a):return True
    for i,v in enumerate(a):
        if v:
            x,y,s,g=sow(a,(0,)*6,i)
            if not sum(x) or (s and can_finish(x)):return True
    return False
def features(a,b):
    ls=legal(a,b);prop={}
    for i in ls:
        x,y,s,g=sow(a,b,i);now=not sum(x);f=now or (s and can_finish(x));u=not now and not s and can_finish(y)
        r=0 if now or s else sum((j+v)%7==6 for j,v in enumerate(y) if v)
        prop[i]=(int(s),sum(x),g,r,int(f),int(u),int(now))
    def scores(i):
        s,o,g,r,f,u,_=prop[i];return (i,-i,(s,i),(-o,i),(g,i),(-r,i),(f,s,-o,i),(f,-u,s,-o,-r,i))
    return [max(ls,key=lambda i:scores(i)[j]) for j in range(8)],*(tuple(i for i in ls if prop[i][k]) for k in (0,4,5,6))
class Table:
    def __init__(self,root):
        self.raw={};self.ranks={m:{r:i for i,r in enumerate(comps(m))} for m in range(15)}
        for r in rows(root/'manifest.tsv'):
            n,A,B=(int(r[k]) for k in ('n','A','B'));p=root/'blocks'/f'n{n:02}'/f'A{A:02}_B{B:02}.bits.z';raw=zlib.decompress(p.read_bytes());assert hashlib.sha256(raw).hexdigest()==r['sha256'];assert int.from_bytes(raw,'little').bit_count()==int(r['wins']);self.raw[A,B]=raw
    def value(self,a,b):
        A,B=sum(a),sum(b);j=self.ranks[A][a]*len(comps(B))+self.ranks[B][b];return bool((self.raw[A,B][j//8]>>(j%8))&1)
    def wins(self,a,b):
        result=[]
        for i in legal(a,b):
            x,y,s=nxt(a,b,i)
            if self.value(x,y)==s:result.append(i)
        return tuple(result)
def check_ci(r,k,n,ex,p='accuracy_given_win',lo='lo95',hi='hi95'):
    if not n:assert [r[x] for x in (p,lo,hi)]==['NA']*3;return
    v=k/n;assert abs(float(r[p])-v)<1e-9
    if ex:l=h=v
    else:
        z=1.959963984540054;d=1+z*z/n;mid=(v+z*z/(2*n))/d;w=z*math.sqrt(v*(1-v)/n+z*z/(4*n*n))/d;l=max(0,mid-w);h=min(1,mid+w)
    assert abs(float(r[lo])-l)<1e-9 and abs(float(r[hi])-h)<1e-9

def check_opening(t,out):
    root=((1,)*6,(1,)*6,0);nodes={};completed={};prefix={}
    def tree(a,b,seat,path):
        nodes[path]=(a,b,seat)
        if len(path)<5:
            for i in legal(a,b):
                x,y,s=nxt(a,b,i);tree(x,y,seat if s else 1-seat,path+str(i+1))
    def first(a,b,path):
        for i in legal(a,b):
            x,y,s=nxt(a,b,i);p=path+str(i+1)
            if s and legal(x,y):prefix[p]=(x,y,0);first(x,y,p)
            else:completed[p]=(x,y,0 if s else 1)
    tree(*root,'');first(*root[:2],'');data={r['path'] if r['path']!='root' else '':r for r in rows(out/'opening_tree.tsv')};assert set(data)==set(nodes)
    for path,(a,b,seat) in nodes.items():
        r=data[path];assert board(r)==(a,b) and int(r['seat'])==seat+1 and int(r['depth'])==len(path);assert int(r['seat_win'])==t.value(a,b)==brute(a,b);assert ml(r['legal_moves'])==legal(a,b) and ml(r['winning_moves'])==t.wins(a,b);assert int(r['winning_count'])==len(t.wins(a,b))
    seen=set()
    for r in rows(out/'first_turn.tsv'):
        p=r['path'];a,b,s=(prefix if r['status']=='continued' else completed)[p];assert board(r)==(a,b) and int(r['seat_after'])==s+1;assert int(r['first_player_win_if_optimal_after'])==(brute(a,b) if s==0 else not brute(a,b));seen.add(p)
    assert seen==set(completed)|set(prefix)
    r=rows(out/'opening_root.tsv')[0];a,b,seat=root;win=brute(a,b);winner=0 if win else 1;assert int(r['first_player_win'])==win and int(r['winner_seat'])==winner+1 and ml(r['winning_moves'])==t.wins(a,b) and int(r['first_turn_complete_paths'])==len(completed)
    strategy={r['path'] if r['path']!='root' else '':r for r in rows(out/'opening_strategy.tsv')};want=set()
    def verify(path):
        want.add(path);a,b,s=nodes[path];r=strategy[path];assert t.value(a,b)==(s==winner);ls=legal(a,b);ws=t.wins(a,b);pick=max(ws) if ls and s==winner else None;assert r['strategy_move']==('-' if pick is None else str(pick+1))
        if len(path)<5:
            for i in ls if s!=winner else (() if pick is None else (pick,)):verify(path+str(i+1))
    verify('');assert want==set(strategy)
    print(f'PASS opening {len(nodes)} nodes independent minimax; first turn {len(completed)} paths; strategy {len(want)} nodes all opponent replies',flush=True)
def check_population(t,out):
    count=0
    for r in rows(out/'population.tsv'):
        A,B=int(r['A']),int(r['B']);p=len(comps(A))*len(comps(B));w=int.from_bytes(t.raw[A,B],'little').bit_count();assert int(r['positions'])==p and int(r['wins'])==w
        if A+B<=8:assert w==sum(brute(a,b) for a in comps(A) for b in comps(B));count+=p
    for r in rows(out/'population_layers.tsv'):
        n=int(r['n']);assert int(r['all_positions'])==math.comb(n+11,11);assert int(r['nonterminal_positions'])==sum(len(comps(A))*len(comps(n-A)) for A in range(1,n));assert int(r['all_wins'])==sum(int.from_bytes(t.raw[A,n-A],'little').bit_count() for A in range(n+1));assert int(r['nonterminal_wins'])==sum(int.from_bytes(t.raw[A,n-A],'little').bit_count() for A in range(1,n))
    print(f'PASS {count} positions <=8 independent brute force; exact counts through 14',flush=True)
def check_samples(t,table,out):
    reach=defaultdict(set);non=Counter()
    for r in rows(table/'reach/manifest.tsv'):
        n,A,B=(int(r[k]) for k in ('n','A','B'));p=table/'reach'/f'n{n:02}'/f'A{A:02}_B{B:02}.u64';raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256']
        if A and B:
            non[n]+=int(r['count']);aa,bb=comps(A),comps(B);reach[n].update((aa[i//len(bb)],bb[i%len(bb)]) for (i,) in struct.iter_unpack('<Q',raw))
    a=b=(1,)*6;seen={(a,b)};front=[(a,b)]
    while front:
        a,b=front.pop()
        for i in legal(a,b):
            x,y,_=nxt(a,b,i)
            if sum(x)+sum(y)>=11 and (x,y) not in seen:seen.add((x,y));front.append((x,y))
    for n in (11,12):assert {p for p in seen if sum(p[0])+sum(p[1])==n and legal(*p)}==reach[n]
    hist=defaultdict(Counter);hits=Counter();random=Counter();ends=defaultdict(list);trap=defaultdict(Counter);cert=defaultdict(Counter);walk_seen=set();census=defaultdict(set);count=0
    for r in rows(out/'samples.tsv'):
        s=r['source'];n=int(r['n']);a,b=board(r);ws=t.wins(a,b);ls=legal(a,b);w=bool(ws);assert int(r['win'])==w==t.value(a,b) and ml(r['winning_moves'])==ws and ml(r['legal_moves'])==ls
        if s=='endgame_all':assert w==brute(a,b)
        if s=='reach_uniform':assert (a,b) in reach[n];census[n].add((a,b))
        if s.startswith('walk_'):
            key=s,n,r['game'];assert key not in walk_seen;walk_seen.add(key);assert (a,b) in reach[n] and r['seat'] in ('1','2')
        key=s,n;g=hist[key];g['n']+=1;g['w']+=w;g['legal']+=len(ls);g[len(ws)]+=1;count+=1;picks,extra,finish,unsafe,now=features(a,b);assert set(finish)<=set(ws) and not set(unsafe)&set(ws);g['finish']+=bool(finish)
        if w:
            random[key]+=len(ws)/len(ls)
            for h,i in zip(RULES,picks):hits[s,n,h]+=i in ws
            for f,v in [('winning_moves',len(ws)),('legal_moves',len(ls)),('extra_moves',len(extra)),('A_minus_B',sum(a)-sum(b)),('unsafe_pass_moves',len(unsafe)),('finish_turn_possible',int(bool(finish)))]:
                g2=trap[s,n,f,v];g2['n']+=1;g2['miss']+=picks[-1] not in ws
        if s=='endgame_all':
            c=cert[n];c['n']+=1;c['w']+=w;c['now']+=bool(now);c['finish']+=bool(finish);c['unsafe']+=unsafe==ls
            if sum(a)<=3:ends[sum(a),a,sum(b)].append(set(ws))
    for r in rows(out/'sample_stats.tsv'):
        s,n=r['source'],int(r['n']);g=hist[s,n];ex=r['mode']=='census';assert int(r['sample_n'])==g['n'] and int(r['winning_n'])==g['w'] and int(r['legal_sum'])==g['legal'] and int(r['finish_turn_n'])==g['finish'];assert [int(r[f'w{i}']) for i in range(7)]==[g[i] for i in range(7)];assert int(r['unique_winning_n'])==g[1];check_ci(r,g['w'],g['n'],ex,'win_rate','win_lo95','win_hi95');check_ci(r,g[1],g['w'],ex,'unique_given_win','unique_lo95','unique_hi95')
        if s=='reach_uniform':
            assert int(r['population_nonterminal'])==non[n] and g['n']==min(10000,non[n])
            if ex:assert census[n]==reach[n]
        if s=='endgame_all':assert g['n']==sum(len(comps(A))*len(comps(n-A)) for A in range(1,n))
    for r in rows(out/'heuristics.tsv'):
        s,n,h=r['source'],int(r['n']),r['rule'];g=hist[s,n];k=hits[s,n,h];assert int(r['correct_n'])==k and int(r['winning_n'])==g['w'];check_ci(r,k,g['w'],r['mode']=='census')
    for r in rows(out/'random_baseline.tsv'):
        s,n=r['source'],int(r['n']);g=hist[s,n];assert int(r['winning_n'])==g['w']
        if g['w']:
            v=random[s,n]/g['w'];e=0 if r['mode']=='census' else math.sqrt(math.log(40)/(2*g['w']));assert abs(float(r['expected_accuracy_given_win'])-v)<1e-9 and abs(float(r['lo95'])-max(0,v-e))<1e-9 and abs(float(r['hi95'])-min(1,v+e))<1e-9
    for r in rows(out/'trap_stats.tsv'):
        g=trap.pop((r['source'],int(r['n']),r['feature'],int(r['feature_value'])));assert int(r['winning_n'])==g['n'] and int(r['combo_errors'])==g['miss']
    assert not trap
    for r in rows(out/'endgame_patterns.tsv'):
        data=ends.pop((int(r['A']),tuple(map(int,r['A_row'].split(','))),int(r['B'])));assert int(r['positions'])==len(data) and int(r['wins'])==sum(bool(x) for x in data);assert set(ml(r['always_winning_moves']))==set.intersection(*data)
    assert not ends
    for r in rows(out/'endgame_rules.tsv'):
        g=cert[int(r['n'])];assert [int(r[k]) for k in ('positions','wins','immediate_win_positions','finish_this_turn_positions','all_moves_pass_to_opponent_finish_positions','undecided_by_two_certificates')]==[g['n'],g['w'],g['now'],g['finish'],g['unsafe'],g['n']-g['finish']-g['unsafe']]
    examples=set()
    for r in rows(out/'mistakes.tsv'):
        a,b=board(r);w=t.wins(a,b);p,extra,f,u,_=features(a,b);key=r['source'],r['n'],r['rule'],a,b;assert key not in examples;examples.add(key);i=p[RULES.index(r['rule'])];assert ml(r['winning_moves'])==w and int(r['chosen_losing_move'])-1==i and i not in w and w;assert ml(r['extra_moves'])==extra and ml(r['finish_turn_moves'])==f and ml(r['unsafe_pass_moves'])==u
    print(f'PASS {count} sample/census positions, reach membership, BFS n=11..12; all heuristic counts and intervals; {len(examples)} distinct mistakes',flush=True)
def fingerprint(root):return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
def main():
    print(run('make','-C','test_solver','all').strip(),flush=True)
    with tempfile.TemporaryDirectory(prefix='mancala_analysis_test_') as d:
        d=Path(d);table=d/'table';solver=ROOT/'test_solver/mancala';binary=ROOT/'mancala_analysis';run(solver,'solve','--out',table,'--max-stones',14,'--threads',4,'--zlib-level',6);run(solver,'reach','--out',table,'--initial-stones-per-hole',1,'--min-stones',0,'--threads',4);print('PASS generate zlib table 0..14 and reach 0..12',flush=True)
        before=fingerprint(table);base=[binary,'--table',table,'--max-stones',14,'--initial',1,'--reach-min',0,'--endgame',8,'--games',500,'--reach-samples',10000,'--depth',5,'--dump-samples'];out=d/'out';out2=d/'out2';print(run(*base,'--out',out,'--readers',4).strip(),flush=True);run(*base,'--out',out2,'--readers',1)
        for p in out.iterdir():
            if p.name not in ('run.tsv','performance.tsv'):assert p.read_bytes()==(out2/p.name).read_bytes(),p.name
        print('PASS identical analytic results readers=1 and 4',flush=True);t=Table(table);check_opening(t,out);check_population(t,out);check_samples(t,table,out);assert fingerprint(table)==before;print('PASS input hashes unchanged',flush=True)
        p=table/'blocks/n12/A06_B06.bits.z';orig=p.read_bytes();raw=Path(str(p)[:-2]);raw.write_bytes(zlib.decompress(orig));p.unlink();rawout=d/'raw';run(*base,'--out',rawout,'--readers',2)
        for x in out.iterdir():
            if x.name not in ('run.tsv','performance.tsv','io.tsv'):assert x.read_bytes()==(rawout/x.name).read_bytes(),x.name
        print('PASS raw/zlib identical results',flush=True);raw.unlink();p.write_bytes(orig+b'junk');bad=d/'bad';run(*base,'--out',bad,'--readers',2,ok=False);assert not (bad/'COMPLETE').exists();p.write_bytes(orig)
        rp=next((table/'reach/n12').glob('*.u64'));ro=rp.read_bytes();rp.write_bytes(ro[:-1]);bad=d/'badreach';run(*base,'--out',bad,'--readers',2,ok=False);assert not (bad/'COMPLETE').exists();rp.write_bytes(ro)
        p.unlink();bad=d/'missing';run(*base,'--out',bad,'--readers',1,ok=False);assert not (bad/'COMPLETE').exists();p.write_bytes(orig);print('PASS rejects trailing zlib data, truncated reach, missing block',flush=True)
        sk=d/'skip';run(binary,'--table',table,'--max-stones',14,'--initial',1,'--endgame',4,'--games',3,'--depth',1,'--skip-reach','--seed',2,'--out',sk);assert (sk/'COMPLETE').exists() and all(r['source']!='reach_uniform' for r in rows(sk/'sample_stats.tsv'));run(*base,'--out',out,'--readers',1,ok=False);assert fingerprint(table)==before;print('PASS skip-reach, existing output refusal, unchanged inputs',flush=True);print('ALL TESTS PASS',flush=True)
if __name__=='__main__':main()
