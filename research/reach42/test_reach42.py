#!/usr/bin/env python3
"""No network. Quick tests use original solver reach, plus artificial v2 win data.
Full test compares all layers of initial=1,2,3 to actual original reach lists.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import resource
from pathlib import Path
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import time
import zlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
RUN=[sys.executable,str(HERE/'run.py')]
SOLVER=ROOT/'solver/mancala'
COMPARE=HERE/'compare_ref'
COMPACT=HERE/'reference_compact'
PAT=bytes([0xa5,0x5a,0x3c,0xc3])


def rows(path):
    with open(path,encoding='utf-8',newline='') as f:return list(csv.DictReader(f,delimiter='\t'))

def invoke(cmd,log,expected=0,memory=None):
    def limit():
        cap=memory*1024*1024
        soft,hard=resource.getrlimit(resource.RLIMIT_AS)
        cap=min(cap,hard) if hard!=resource.RLIM_INFINITY else cap
        resource.setrlimit(resource.RLIMIT_AS,(cap,hard))
    env=dict(os.environ,MALLOC_ARENA_MAX='2')
    with open(log,'wb') as f:
        rc=subprocess.run([str(x) for x in cmd],stdout=f,stderr=subprocess.STDOUT,env=env,preexec_fn=limit if memory else None).returncode
    if rc!=expected:
        raise AssertionError(f'rc {rc}, expected {expected}: {cmd}\n'+Path(log).read_text(errors='replace')[-4000:])

def new(out,initial,threads=4,memory=512,minimum=0,extra=(),log=None,expected=0):
    invoke(RUN+['--out',out,'--initial-stones-per-hole',initial,'--threads',threads,'--memory-mib',memory,'--min-stones',minimum,*extra],log or out.with_suffix('.log'),expected)

def old(out,initial,minimum=0,threads=4,cap=50,memory=7000):
    invoke([SOLVER,'reach','--reach-dir',out,'--initial-stones-per-hole',initial,'--min-stones',minimum,'--threads',threads,'--disk-limit-gb',cap],out.with_suffix('.log'),memory=memory)

def compact(out,initial,minimum=0,threads=4,memory=7000):
    invoke([COMPACT,'--out',out,'--initial-stones-per-hole',initial,'--min-stones',minimum,'--threads',threads,'--memory-mib',memory,'--disk-limit-gb',20],out.with_suffix('.log'))

def compare(newdir,ref,pat=False):
    cmd=[COMPARE,newdir,ref]+(['pattern'] if pat else [])
    p=subprocess.run([str(x) for x in cmd],check=True,capture_output=True,text=True)
    print(p.stdout.strip(),flush=True)

def same_results(a,b,include_sha=True):
    keys=['n','A','B','count','terminal','hsum','hxor','mover_wins']+(['reach_sha256'] if include_sha else [])
    assert [[r[k] for k in keys] for r in rows(a/'blocks.tsv')]==[[r[k] for k in keys] for r in rows(b/'blocks.tsv')]
    assert (a/'layers.tsv').read_bytes()==(b/'layers.tsv').read_bytes()

def check_attached1(out):
    actual=rows(out/'layers.tsv');expected=rows(ROOT/'analysis/evidence/small_reach_counts.tsv')
    assert [{k:r[k] for k in ('n','count','terminal')} for r in actual]==expected
    actual=rows(out/'blocks.tsv');expected=rows(ROOT/'analysis/evidence/small_reach_manifest.tsv')
    assert [(r['n'],r['A'],r['B'],r['count'],r['reach_sha256']) for r in actual if int(r['count'])]==[(r['n'],r['A'],r['B'],r['count'],r['sha256']) for r in expected]
    print('PASS attached initial=1 counts and all 76 nonempty list SHA-256',flush=True)


def deflate(raw):
    obj=zlib.compressobj(1,zlib.DEFLATED,-15)
    return obj.compress(raw)+obj.flush()

def rawbits(a,b,pos):
    n=(pos+7)//8
    if a==0: v=bytearray(b'\xff'*n)
    elif b==0:v=bytearray(n)
    else:v=bytearray((PAT*((n+3)//4))[:n])
    if pos%8:v[-1]&=(1<<(pos%8))-1
    return v

def write_fixture(root,initial,boundary,ref=None):
    # Independent writer for format v2. Values deliberately synthetic, NOT actual game values.
    root.mkdir();m={'version':2,'rules':'mancala-basic-48','compression':'deflate-raw','chunk_positions':524288,'sparse_page_positions':4096,'dense_max':boundary,'blocks':[]}
    rmap={(int(r['A']),int(r['B'])):r for r in rows(ref/'manifest.tsv')} if ref else {}
    for n in range(initial*12+1):
        d=root/f'n{n:02}';d.mkdir()
        for a in range(n+1):
            b=n-a;pos=math.comb(a+5,5)*math.comb(b+5,5);v=rawbits(a,b,pos);fullwins=sum(x.bit_count() for x in v);source_sha=hashlib.sha256(v).hexdigest()
            st=d/f'A{a:02}_B{b:02}';idx=[];parts=[];offset=0;wins=0;count=pos;kind='dense';rsha=None
            if n<=boundary:
                idx.append(0)
                for start in range(0,len(v),65536):
                    p=deflate(v[start:start+65536]);parts.append(p);offset+=len(p);idx.append(offset)
                wins=fullwins
            else:
                kind='sparse';r=rmap.get((a,b));count=int(r['count']) if r else 0
                if count:
                    ids=(ref/f'n{n:02}'/f'A{a:02}_B{b:02}.u64').read_bytes();rsha=hashlib.sha256(ids).hexdigest();assert rsha==r['sha256']
                    for start in range(0,count,4096):
                        k=min(4096,count-start);raw=ids[start*8:(start+k)*8];values=bytearray((k+7)//8)
                        first=struct.unpack_from('<Q',raw)[0];idx.extend((first,offset))
                        for j,(i,) in enumerate(struct.iter_unpack('<Q',raw)):
                            val=(v[i//8]>>(i%8))&1;values[j//8]|=val<<(j%8);wins+=val
                        p=deflate(raw+values);parts.append(p);offset+=len(p)
                    idx.append(offset)
            if parts:
                st.with_suffix('.idx').write_bytes(struct.pack(f'<{len(idx)}Q',*idx));st.with_suffix('.dat').write_bytes(b''.join(parts))
            r={'n':n,'A':a,'B':b,'positions':pos,'wins':fullwins,'source_sha256':source_sha,'kind':kind,'count':count,'published_wins':wins,'chunks':len(parts),'dat_bytes':offset}
            if kind=='sparse':r['reach_sha256']=rsha
            m['blocks'].append(r)
    (root/'manifest.json').write_text(json.dumps(m,separators=(',',':')))


def quick(base):
    # all layers, 2 independent storage representations, two memory/seed grouping paths
    ref=base/'ref1';old(ref,1);a=base/'new1';new(a,1,extra=['--sha-all']);compare(a,ref);check_attached1(a)
    b=base/'new1_low';new(b,1,threads=1,memory=128,extra=['--sha-all']);same_results(a,b);assert (a/'blocks.tsv').read_bytes()==(b/'blocks.tsv').read_bytes();compare(b,ref)
    c=base/'new1_sparse';new(c,1,threads=3,memory=256,extra=['--sha-all','--sparse-above',8]);same_results(a,c);compare(c,ref)
    rc=base/'compact1';compact(rc,1);assert (rc/'manifest.tsv').read_bytes()==(ref/'manifest.tsv').read_bytes();assert (rc/'layer_counts.tsv').read_bytes()==(ref/'layer_counts.tsv').read_bytes();compare(a,rc)
    print('PASS compact reference adapter, logical list SHA matches original reach',flush=True)
    # controlled stop, then resume from layer commit; stale derived summary is regenerated
    d=base/'resume1';new(d,1,threads=2,memory=128,extra=['--sha-all','--stop-after-layers',3],expected=75)
    assert len(rows(d/'layers.tsv'))==3 and not (d/'.work').exists();(d/'layers.tsv').unlink();new(d,1,threads=4,memory=512,extra=['--sha-all']);assert (a/'blocks.tsv').read_bytes()==(d/'blocks.tsv').read_bytes();same_results(a,d)
    # payload corruption / removal must not silently produce a shorter report
    bad=base/'bad';shutil.copytree(a,bad);p=next(bad.glob('n*/*.bitmap'));x=bytearray(p.read_bytes());x[0]^=1;p.write_bytes(x);new(bad,1,extra=['--sha-all'],expected=2);shutil.rmtree(bad)
    shutil.copytree(a,bad);shutil.rmtree(bad/'n00');new(bad,1,extra=['--sha-all'],expected=2);shutil.rmtree(bad)
    print('PASS thread/memory/representation, layer resume, corrupted/missing commit rejection',flush=True)
    # mixed dense/sparse synthetic data, including multiple sparse chunks
    web1=base/'web1';write_fixture(web1,1,8,ref);w=base/'webnew1';new(w,1,extra=['--sha-all','--sparse-above',8,'--web-data',web1]);compare(w,ref,True)
    # deliberately damage a nonempty sparse dat and require failure, without publishing a bad layer
    src=web1/'n12/A06_B06.dat';data=src.read_bytes();src.write_bytes(data[:-1]);new(base/'badweb1',1,extra=['--sparse-above',8,'--web-data',web1],expected=2);src.write_bytes(data)
    print('PASS mixed v2 dense/sparse wins and truncated data refusal',flush=True)
    # multiple dense chunks, top 3 layers of initial=2, direct full ID comparison
    ref2=base/'ref2_top';old(ref2,2,minimum=22);a2=base/'new2_top';new(a2,2,minimum=22,extra=['--sha-all']);compare(a2,ref2)
    rc2=base/'compact2_top';compact(rc2,2,minimum=22);assert (rc2/'manifest.tsv').read_bytes()==(ref2/'manifest.tsv').read_bytes();compare(a2,rc2)
    web2=base/'web2';write_fixture(web2,2,24);w2=base/'webnew2';new(w2,2,minimum=22,extra=['--web-data',web2]);compare(w2,ref2,True)
    # actual process kill during an uncommitted layer. Wait for first committed layer then stage.
    kill=base/'kill2';log=base/'kill2.log'
    with log.open('wb') as f:
        cmd=RUN+['--out',str(kill),'--initial-stones-per-hole','2','--min-stones','22','--threads','1','--memory-mib','128','--sha-all']
        p=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT)
        try:
            deadline=time.monotonic()+60
            while not ((kill/'n24').is_dir() and (kill/'.work').is_dir()):
                assert p.poll() is None and time.monotonic()<deadline,'could not observe active work layer'
                time.sleep(.001)
            p.kill();assert p.wait()==-signal.SIGKILL
        finally:
            if p.poll() is None:p.kill();p.wait()
    assert (kill/'n24/.complete.tsv').exists()
    new(kill,2,minimum=22,threads=4,memory=512,extra=['--sha-all']);assert (a2/'blocks.tsv').read_bytes()==(kill/'blocks.tsv').read_bytes();same_results(a2,kill)
    print('PASS multiple dense chunks, real SIGKILL and resume',flush=True)


def high(base,web=None,threads=4,memory=3000):
    out=base/'high';extra=['--web-data',web] if web else []
    new(out,4,threads=threads,memory=memory,minimum=43,extra=extra)
    act=rows(out/'blocks.tsv');exp=rows(HERE/'data/published_reach_43_48.tsv');assert len(act)==len(exp)==279
    for a,b in zip(act,exp):
        assert all(a[k]==b[k] for k in ('n','A','B','count'))
        assert a['reach_sha256']==(b['reach_sha256'] if int(b['count']) else '-')
        if web:assert a['mover_wins']==b['mover_wins']
        else:assert a['mover_wins']=='NA'
    layer_expected={48:(12,0,'961882e3dd156e33','54a6869055b8b17f'),47:(343,0,'32082536e258b32a','b43ae6a9a96752e8'),46:(12635,0,'86aff43a06910c08','5f7a0c9a310ab592'),45:(548625,0,'f0b3aaa4ba6ef271','7cfffd52cf39473d'),44:(15524858,0,'7eee55f80d810d25','66b29b278823d1a9'),43:(192894462,262,'439c42a3b2d58fa9','530246c407173f89')}
    for r in rows(out/'layers.tsv'):assert (int(r['count']),int(r['terminal']),r['hsum'],r['hxor'])==layer_expected[int(r['n'])]
    print('PASS full-size 43..48: all 279 counts, 151 nonempty SHA-256, six layer fingerprints and terminals'+(', 279 win counts' if web else '; actual wins NOT tested (no data)'),flush=True)


def full(base,args):
    # For initial=3 use original traversal with compact storage, unless raw reference explicitly requested.
    for i in (1,2,3):
        minimum=args.small3_min if i==3 else 0
        r=Path(args.reference3).resolve() if i==3 and args.reference3 else base/f'full_ref{i}'
        a=base/f'full_new{i}'
        if not (i==3 and args.reference3):
            if i==3 and not args.raw_reference3:compact(r,i,minimum,args.threads,args.memory_mib)
            else:old(r,i,minimum,args.threads,args.reference_disk_gb,args.memory_mib)
        new(a,i,threads=args.threads,memory=args.memory_mib,minimum=minimum,extra=['--sha-all'] if i<3 else [])
        compare(a,r)
        if i==1:check_attached1(a)
        if not (i==3 and args.reference3):shutil.rmtree(r)
        shutil.rmtree(a)
    if args.small3_min:print(f'NOTE initial=3 partial only, minimum={args.small3_min}',flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['quick','high','full']);p.add_argument('--web-data',type=Path);p.add_argument('--work-parent',type=Path,default=Path(tempfile.gettempdir()));p.add_argument('--threads',type=int,default=4);p.add_argument('--memory-mib',type=int,default=3000);p.add_argument('--reference3',type=Path);p.add_argument('--raw-reference3',action='store_true',help='use unchanged raw-list solver for initial=3; requires extra scratch');p.add_argument('--reference-disk-gb',type=int,default=50,choices=range(1,121));p.add_argument('--small3-min',type=int,default=0,choices=range(37));args=p.parse_args()
    args.work_parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='reach42-test-',dir=args.work_parent) as d:
        base=Path(d)
        if args.mode=='quick':quick(base)
        elif args.mode=='high':high(base,args.web_data,args.threads,args.memory_mib)
        else:full(base,args)
    print('ALL REQUESTED TESTS PASSED',flush=True)

if __name__=='__main__':main()
