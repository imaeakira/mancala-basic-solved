import unittest, tempfile, hashlib, csv, zlib, random, sys, json
from pathlib import Path
from functools import lru_cache
from itertools import product
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from model import *
from webdata import *
from to_web import convert_v1 as convert
from make_test_data import Solver,compositions
from make_puzzles import generate as puzzles
from make_opening_tree import generate as tree

RANKS=[((0,0,0,0,0,0),0),((0,0,0,0,0,1),0),((0,0,0,0,1,0),1),((1,0,0,0,0,0),5),((0,0,0,0,0,24),0),((24,0,0,0,0,0),118754),((4,)*6,71970),((1,2,3,4,5,6),16538)]
EXAMPLES=[((4,4,4,4,4,4,0,5,5,5,5,4),False,24,24,8546809900),((4,4,4,4,4,4,4,0,5,5,5,5),False,24,24,8546864005),((4,4,0,5,5,5,4,4,4,4,4,4),True,23,24,7223938620),((5,4,4,4,4,4,4,4,4,0,5,5),False,25,22,7727608065),((5,5,4,4,4,4,4,4,4,4,0,5),False,26,21,7400293425),((5,5,5,4,4,4,4,4,4,4,4,0),False,27,20,6925319110)]

def independent_sow(p,h):
    # Explicit one stone at a time, rotate list (independent of optimized loops).
    a=list(p[:6]); b=list(p[6:]); k=a[h];a[h]=0; slots=[(a,i) for i in range(6)]+[(None,0)]+[(b,i) for i in range(6)]+[(None,1)];seq=slots[h+1:]+slots[:h+1];goals=[0,0]
    for i in range(k):
        row,j=seq[i%14]
        if row is None:goals[j]+=1
        else:row[j]+=1
    same=row is None;return tuple(a+b if same else b+a),same,(h+k)%14,tuple(goals)

@lru_cache(None)
def independent_value(p):
    if not sum(p[:6]):return 1
    if not sum(p[6:]):return 0
    for h in range(6):
        if p[h]:
            q,same,_,_=independent_sow(p,h);v=independent_value(q)
            if v==int(same):return 1
    return 0

class TestRules(unittest.TestCase):
    def test_spec_rank(self):
        for x,r in RANKS:self.assertEqual(rank(x),r);self.assertEqual(unrank(sum(x),r),x)
        self.assertEqual(N6[24],118755);self.assertEqual(comb(60,12),1399358844975);self.assertEqual(locate(INITIAL),(24,24,8546869320))
    def test_spec_moves(self):
        for h,(q,same,A,B,i) in enumerate(EXAMPLES):
            m=sow(INITIAL,h);self.assertEqual(m[:2],(q,same));self.assertEqual(locate(q),(A,B,i))
        self.assertEqual(sow((0,0,13,0,0,0)+(0,)*6,2),((1,)*6+(1,1,0,1,1,1),False,1,(1,1)))
        self.assertEqual(sow((0,0,0,0,0,20)+(0,)*6,5),((2,2,2,2,2,1)+(1,)*6,False,11,(2,1)))
    def test_independent_sow(self):
        rng=random.Random(11)
        for _ in range(4000):
            n=rng.randrange(1,49);p=[0]*12
            for i in range(n):p[rng.randrange(12)]+=1
            for h in range(6):
                if not p[h]:continue
                q,s,last,g=sow(tuple(p),h);self.assertEqual((q,s,last,g),independent_sow(p,h));self.assertEqual(sum(q)+sum(g),sum(p));self.assertEqual(sum(g),(h+1+p[h])//7)
                if sum(q)==sum(p):self.assertGreater(sum((i%6+1)*v for i,v in enumerate(q)),sum((i%6+1)*v for i,v in enumerate(p)))
    def test_rank_enum(self):
        for m in range(11):
            xs=compositions(m);self.assertEqual(len(xs),N6[m]);self.assertEqual(xs,tuple(sorted(set(xs))))
            for i,x in enumerate(xs):self.assertEqual(rank(x),i)
    def test_terminal(self):
        self.assertEqual(terminal((0,)*12),1);self.assertEqual(terminal((1,)+(0,)*11),0);self.assertFalse(list(moves((1,)+(0,)*11)))
        p=(0,0,0,0,0,8)+(1,)*6;self.assertEqual(sow(p,5)[1:3],(True,13))

class TestData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.r=Reader(ROOT/'site/data')
    def test_full_independent_6(self):
        # All 18,564 positions through 6 stones vs independent engine; no shared rank/sow in oracle.
        count=0
        for n in range(7):
            for A in range(n+1):
                for a,b in product(compositions(A),compositions(n-A)):
                    p=a+b;self.assertEqual(self.r.value(p),independent_value(p));count+=1
        self.assertEqual(count,18564)
    def test_sample_large(self):
        rng=random.Random(23)
        for _ in range(1500):
            A=rng.randint(1,9);B=rng.randint(1,10-A);p=unrank(A,rng.randrange(N6[A]))+unrank(B,rng.randrange(N6[B]));self.assertEqual(self.r.value(p),independent_value(p))
        self.assertIsNone(self.r.value(INITIAL));self.assertEqual(len(self.r.blocks),231)
    def test_puzzles(self):
        obj=json.loads((ROOT/'site/content/puzzles.json').read_text(encoding='utf-8'));old_reader=Reader(ROOT/'site/data');old_reader.blocks={k:b for k,b in old_reader.blocks.items() if b['n']<=10};self.assertEqual(obj,puzzles(old_reader,20));self.assertEqual(len(obj['puzzles']),60)
        for p in obj['puzzles']:
            a=self.r.actions(tuple(p['board']));self.assertEqual(a,p['actions']);self.assertEqual(p['winning'],[x['hole'] for x in a if x['value']==1]);self.assertEqual(self.r.value(tuple(p['board'])),1)
    def test_trees(self):
        for name in ('opening','sample-tree'):
            path=ROOT/'tests/fixtures/adult_r23/sample-tree.json' if name=='sample-tree' else ROOT/f'site/content/{name}.json';t=json.loads(path.read_text(encoding='utf-8'));self.assertEqual(t,tree(self.r,tuple(t['nodes'][t['root']]['board']),t['depth'],t['budget']))
            for n in t['nodes'].values():
                p=tuple(n['board']);self.assertEqual(n['value'],self.r.value(p));a=self.r.actions(p)
                if n['expanded']:
                    self.assertEqual(len(a),len(n['moves']))
                    for x,y in zip(a,n['moves']):
                        self.assertEqual((x['hole'],x['same'],x['value']),(y['hole'],y['same'],y['value']));self.assertEqual(t['nodes'][y['child']]['board'],x['board'])
    def test_multichunk_raw_and_zlib_and_bad(self):
        # Synthetic pattern tests file mechanics, not game values.
        A,B=8,8;p=N6[A]*N6[B];n=A+B;size=(p+7)//8;raw=bytearray(random.Random(31).randbytes(size));raw[-1]&=(1<<(p%8 or 8))-1;row=dict(n=n,A=A,B=B,positions=p,wins=int.from_bytes(raw,'little').bit_count(),bytes=size,sha256=hashlib.sha256(raw).hexdigest())
        with tempfile.TemporaryDirectory() as t:
            base=Path(t);src=base/'src';src.mkdir();f=src/'blocks'/(stem(A,B)+'.bits');f.parent.mkdir(parents=True)
            def write_manifest(r):
                with (src/'manifest.tsv').open('w',newline='') as out:w=csv.DictWriter(out,HEADER,delimiter='\t');w.writeheader();w.writerow(r)
            write_manifest(row);f.write_bytes(raw);convert(src,base/'out1');f.unlink();z=f.with_suffix('.bits.z');z.write_bytes(zlib.compress(raw));convert(src,base/'out2')
            for file in (base/'out1/v1').rglob('*'):
                if file.is_file():self.assertEqual(file.read_bytes(),(base/'out2/v1'/file.relative_to(base/'out1/v1')).read_bytes())
            r=Reader(base/'out2');self.assertEqual(b''.join(r.chunk(A,B,c) for c in range((p+CHUNK-1)//CHUNK)),raw)
            for i in (0,CHUNK-1,CHUNK,2*CHUNK,p-1):
                a,j=divmod(i,N6[B]);self.assertEqual(r.value(unrank(A,a)+unrank(B,j)),(raw[i//8]>>(i%8))&1)
            write_manifest({**row,'sha256':'0'*64});self.assertRaises(ValueError,convert,src,base/'bad');self.assertFalse((base/'bad/v1').exists());write_manifest(row)
            z.write_bytes(zlib.compress(raw)[:-1]);self.assertRaises(ValueError,convert,src,base/'truncated');self.assertFalse((base/'truncated/v1').exists())
            z.write_bytes(zlib.compress(raw)+b'x');self.assertRaises(ValueError,convert,src,base/'trailing')
    def test_raw_chunks_high_compression(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'x'; b=b'\0'*(RAW*5+7);f.write_bytes(zlib.compress(b));self.assertEqual(b''.join(raw_chunks(f,True,len(b))),b)
if __name__=='__main__':unittest.main(verbosity=2)
