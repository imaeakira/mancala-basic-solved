import unittest,tempfile,sys,hashlib,csv,struct,zlib,random,json,shutil
from pathlib import Path
from itertools import product
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from model import *
from webdata import *
from sparse import PAGE,REACH_HEADER
from to_web import convert
from make_test_data import Solver,compositions
from make_reach_fixture import write_reach
from make_puzzles import generate as puzzles
from make_opening_tree import generate as tree

class V2(unittest.TestCase):
    def test_real_closure(self):
        seed=(0,0,1,0,1,2,0,0,0,2,0,2)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);src=root/'raw';out=root/'out';Solver(8).write(src);count=write_reach(src,seed,6);self.assertGreater(count,0);s=convert(src,out,dense_max=6,workers=2);r=Reader(out)
            seen={seed};todo=[seed];reachable=set()
            while todo:
                p=todo.pop();reachable.add(p)
                for _,q,_,_,_ in moves(p):
                    if q not in seen:seen.add(q);todo.append(q)
            ref=Reader(ROOT/'site/data');
            for p in reachable:self.assertEqual(r.value(p),ref.value(p))
            self.assertEqual(sum(sum(p)>6 for p in reachable),count)
            # Every listed sparse ID, including terminal IDs, matches independent closure.
            for b in r.blocks.values():
                if b['kind']=='sparse':
                    actual={r.number_at(b,j) for j in range(b['count'])};expected={i for p in reachable for A,B,i in [locate(p)] if (A,B)==(b['A'],b['B'])};self.assertEqual(actual,expected)
            # A nonterminal missing number in an otherwise present sparse block.
            b=next(b for b in r.blocks.values() if b['kind']=='sparse' and b['A'] and b['B'] and 0<b['count']<b['positions']);A,B=b['A'],b['B'];ids={r.number_at(b,j) for j in range(b['count'])};i=next(i for i in range(b['positions']) if i not in ids);a,j=divmod(i,N6[B]);self.assertIsNone(r.value(unrank(A,a)+unrank(B,j)))
            ps=puzzles(r,4);self.assertGreater(len(ps['puzzles']),0)
            for p in ps['puzzles']:self.assertEqual(p['actions'],r.actions(tuple(p['board'])))
            tr=tree(r,seed,4);self.assertTrue(all(n['value'] in (0,1) and all(m['value'] in (0,1) for m in n['moves']) for n in tr['nodes'].values()))
            self.assertEqual(s['published_positions'],comb(18,12)+count)
            # Multiple blocks: parallel and serial conversion are byte-identical.
            other=root/'serial';convert(src,other,dense_max=6,workers=1)
            files={str(p.relative_to(out/'v2')):p.read_bytes() for p in (out/'v2').rglob('*') if p.is_file()}
            self.assertEqual(files,{str(p.relative_to(other/'v2')):p.read_bytes() for p in (other/'v2').rglob('*') if p.is_file()})
            victim=next(p for p in (out/'v2').rglob('*.dat'));victim.write_bytes(b'interrupted');(out/'v2/manifest.json').unlink();convert(src,out,dense_max=6,workers=2)
            self.assertEqual(files,{str(p.relative_to(out/'v2')):p.read_bytes() for p in (out/'v2').rglob('*') if p.is_file()})
    def synthetic(self,root):
        src=root/'raw';A=B=8;p=N6[A]*N6[B];rel=stem(A,B);raw=bytearray(random.Random(78).randbytes((p+7)//8));raw[-1]&=(1<<(p%8 or 8))-1
        f=src/'blocks'/(rel+'.bits.z');f.parent.mkdir(parents=True);f.write_bytes(zlib.compress(raw));row=[16,A,B,p,int.from_bytes(raw,'little').bit_count(),len(raw),hashlib.sha256(raw).hexdigest()]
        with (src/'manifest.tsv').open('w',newline='') as f:w=csv.writer(f,delimiter='\t');w.writerow(HEADER);w.writerow(row)
        ids=sorted({0,p-1,*random.Random(17).sample(range(1,p-1),PAGE*2+9)});b=struct.pack(f'<{len(ids)}Q',*ids);f=src/'reach'/(rel+'.u64');f.parent.mkdir(parents=True);f.write_bytes(b)
        with (src/'reach/manifest.tsv').open('w',newline='') as f:w=csv.writer(f,delimiter='\t');w.writerow(REACH_HEADER);w.writerow([16,A,B,len(ids),hashlib.sha256(b).hexdigest()])
        return src,raw,ids,rel
    def test_sparse_multiple_pages_resume_deterministic(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);src,raw,ids,rel=self.synthetic(root);a=root/'a';b=root/'b';s=convert(src,a,dense_max=15);convert(src,b,dense_max=15,workers=2)
            def snapshot(out):return {str(p.relative_to(out/'v2')):hashlib.sha256(p.read_bytes()).hexdigest() for p in (out/'v2').rglob('*') if p.is_file()}
            expected=snapshot(a);self.assertEqual(expected,snapshot(b));r=Reader(a);entry=r.blocks[8,8];self.assertEqual(entry['chunks'],3)
            for k,i in enumerate(ids):
                self.assertEqual(r.number_at(entry,k),i);x,y=divmod(i,N6[8]);self.assertEqual(r.value(unrank(8,x)+unrank(8,y)),(raw[i//8]>>(i%8))&1)
            data=a/'v2'/(rel+'.dat');mt=data.stat().st_mtime_ns;convert(src,a,dense_max=15);self.assertEqual(mt,data.stat().st_mtime_ns);self.assertEqual(expected,snapshot(a))
            # Simulate interruption during a page write and absence of final publication.
            (a/'v2/manifest.json').unlink();data.write_bytes(b'partial');convert(src,a,dense_max=15);self.assertEqual(expected,snapshot(a))
            # Same manifest, changed input content: must not trust stale receipt.
            f=src/'reach'/(rel+'.u64');v=f.read_bytes();f.write_bytes(v[:-8]);self.assertRaises(ValueError,convert,src,a,dense_max=15);self.assertFalse((a/'v2/manifest.json').exists())
            f.write_bytes(v);convert(src,a,dense_max=15);self.assertEqual(expected,snapshot(a))
    def test_bad_reach_sha_order_range(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);src,raw,ids,rel=self.synthetic(root);f=src/'reach'/(rel+'.u64');orig=f.read_bytes()
            for k,data in enumerate([orig[:-1],orig+b'0',orig[:8]+orig[:8]+orig[16:],struct.pack('<Q',N6[8]**2)+orig[8:],orig[:-8]+struct.pack('<Q',ids[-1]-1)]):
                f.write_bytes(data);out=root/f'bad{k}';self.assertRaises(ValueError,convert,src,out,dense_max=15);self.assertFalse((out/'v2/manifest.json').exists())
    def test_full_guard(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);src,*_=self.synthetic(root);self.assertRaises(ValueError,convert,src,root/'out',dense_max=42,require_full=True)
    def test_prepare_pages(self):
        from prepare_pages import prepare
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);pu=ROOT/'site/content/puzzles.json';op=root/'op.json'
            # Synthetic opening fixture for packaging only, not a solved initial value.
            obj=dict(version=1,rules='mancala-basic-48',root='0',nodes={'0':dict(board=list(INITIAL),value=1,moves=[dict(hole=i,value=1) for i in range(1,7)])})
            op.write_text(json.dumps(obj),encoding='utf-8');out=root/'pages'
            self.assertRaises(ValueError,prepare,out,'owner/table','main',pu,op)
            prepare(out,'owner/table','a'*40,pu,op)
            self.assertIn('/resolve/'+'a'*40+'/',(out/'config.mjs').read_text(encoding='utf-8'));self.assertIn('FALLBACK_MAX=20',(out/'config.mjs').read_text(encoding='utf-8'));self.assertTrue((out/'data/v2/manifest.json').exists());self.assertFalse((out/'data/v1').exists());self.assertTrue((out/'.nojekyll').exists())
            for f in ('index.html','adult.html','kids.mjs','kids-core.mjs','kids.css','content/kids-puzzles.json','content/kids-tips.json','data/v2/manifest.json','data/v2/stats.json','data/v2/n20/A10_B10.dat','data/v2/n20/A10_B10.idx'):
                self.assertEqual((out/f).read_bytes(),(ROOT/'site'/f).read_bytes())
            self.assertIn('kids.mjs',(out/'index.html').read_text(encoding='utf-8'));self.assertIn('app.mjs',(out/'adult.html').read_text(encoding='utf-8'))
if __name__=='__main__':unittest.main(verbosity=2)
