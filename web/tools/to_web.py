"""v2 streaming conversion, parallel by block; verified per-block resume."""
import argparse, concurrent.futures, hashlib, json, os, zlib, multiprocessing
from contextlib import contextmanager
from pathlib import Path
from math import comb
from webdata import manifest_rows,stem,convert_block,json_write,Reader,CHUNK,INITIAL
from sparse import PAGE,reach_rows,source_file,convert_sparse
from to_web_v1 import convert as convert_v1
REACH_COUNTS={43:192894462,44:15524858,45:548625,46:12635,47:343,48:12}

def sha(path):
    with path.open('rb') as f:
        h=hashlib.sha256()
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
        return h.hexdigest()

def atomic_json(path,obj):
    tmp=path.with_suffix(path.suffix+'.tmp');json_write(tmp,obj);os.replace(tmp,path)

def inputs(src,row,reach):
    p,_=source_file(src,row); paths=[p]
    r=src/'reach'/(stem(row['A'],row['B'])+'.u64')
    if reach is not None:
        if reach['count']:paths.append(r)
        elif r.exists():raise ValueError(f'unlisted reach file: {r}')
    return [[str(p.resolve()),p.stat().st_size,p.stat().st_mtime_ns] for p in paths]

def worker(job):
    src,dest,work,row,reach,level=job;rel=stem(row['A'],row['B']);base=dest/rel;receipt=work/(rel+'.json');before=inputs(src,row,reach)
    paths=[base.with_suffix('.idx'),base.with_suffix('.dat')] if reach is None or reach['count'] else []
    if receipt.exists():
        try:
            saved=json.loads(receipt.read_text(encoding='utf-8'))
            if saved['inputs']==before and saved['files']==[sha(p) for p in paths]:return saved['entry'],True
        except (OSError,ValueError,KeyError):pass
    receipt.unlink(missing_ok=True)
    if reach is None:
        entry=convert_block(src,dest,row,level);entry.update(kind='dense',count=row['positions'],published_wins=row['wins'])
    else:entry=convert_sparse(src,dest,row,reach,level)
    if inputs(src,row,reach)!=before:raise ValueError(f'input changed during conversion: {rel}')
    entry['source_sha256']=row['sha256']
    atomic_json(receipt,dict(inputs=before,files=[sha(p) for p in paths],entry=entry));return entry,False

@contextmanager
def output_lock(output):
    # OS releases the lock even on interrupted process. Leave the file itself in place.
    output.mkdir(parents=True,exist_ok=True)
    with (output/'.v2-convert.lock').open('a+b') as f:
        f.seek(0,2)
        if f.tell()==0:f.write(b'0');f.flush()
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield

def convert(source,output,level=6,*,dense_max=42,workers=1,require_full=False):
    with output_lock(Path(output).resolve()):
        return _convert(source,output,level,dense_max=dense_max,workers=workers,require_full=require_full)

def _convert(source,output,level=6,*,dense_max=42,workers=1,require_full=False):
    src,output=Path(source).resolve(),Path(output).resolve();rows=list(manifest_rows(src));bykey={(r['A'],r['B']):r for r in rows}
    if not rows or not 0<=dense_max<=48 or not 1<=workers<=16:raise ValueError('empty manifest or invalid settings')
    sparse=any(r['n']>dense_max for r in rows); reaches=reach_rows(src,bykey) if sparse else {}
    if require_full:
        if len(rows)!=1225 or dense_max!=42:raise ValueError('full publication needs all 1225 blocks and dense-max 42')
        for n,count in REACH_COUNTS.items():
            if sum(v['count'] for (A,B),v in reaches.items() if A+B==n)!=count:raise ValueError(f'reach count mismatch layer {n}')
    dest=output/'v2';work=output/'.v2-work';work.mkdir(parents=True,exist_ok=True);dest.mkdir(parents=True,exist_ok=True)
    config=dict(format='v2-r2',manifest=sha(src/'manifest.tsv'),reach=sha(src/'reach/manifest.tsv') if sparse else None,level=level,dense_max=dense_max,zlib=zlib.ZLIB_RUNTIME_VERSION)
    cfg=work/'config.json'
    if cfg.exists():
        if json.loads(cfg.read_text(encoding='utf-8'))!=config:raise ValueError('input/settings changed; use a new output root')
    else:
        if any(dest.iterdir()) or any(work.iterdir()):raise ValueError('unrecognized existing output; use a new root')
        atomic_json(cfg,config)
    # Never advertise a partially rebuilt release. Do not upload while converting.
    (dest/'manifest.json').unlink(missing_ok=True)
    jobs=[(src,dest,work,r,None if r['n']<=dense_max else reaches.get((r['A'],r['B']),dict(count=0)),level) for r in rows]
    entries=[];reused=0
    if workers==1:
        for j in jobs:
            e,old=worker(j);entries.append(e);reused+=old
    else:
        # Largest blocks first to avoid a long tail. Results sorted independently of completion order.
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers,mp_context=multiprocessing.get_context("spawn")) as pool:
            futures=[pool.submit(worker,j) for j in sorted(jobs,key=lambda j:j[3]['bytes'],reverse=True)]
            for f in concurrent.futures.as_completed(futures):
                e,old=f.result();entries.append(e);reused+=old
                if len(entries)%25==0 or len(entries)==len(jobs):print(f'Verified {len(entries)}/{len(jobs)} (resumed {reused})',flush=True)
    entries.sort(key=lambda b:(b['n'],b['A'])); layers=[]
    for n in sorted({b['n'] for b in entries}):
        es=[b for b in entries if b['n']==n];size=sum(b['dat_bytes']+((8*(b['chunks']+1) if b['kind']=='dense' else 16*b['chunks']+8) if b['count'] else 0) for b in es)
        layers.append(dict(n=n,positions=sum(b['positions'] for b in es),wins=sum(b['wins'] for b in es),expected_positions=comb(n+11,11),complete=len(es)==n+1,published_positions=sum(b['count'] for b in es),published_wins=sum(b['published_wins'] for b in es),bytes=size));print(f'n{n:02d}: {layers[-1]["published_positions"]:,} published, {size:,} bytes',flush=True)
    m=dict(version=2,rules='mancala-basic-48',chunk_positions=CHUNK,sparse_page_positions=PAGE,compression='deflate-raw',dense_max=dense_max,blocks=entries)
    r=Reader.from_manifest(dest,m);stats=dict(version=2,positions=sum(b['positions'] for b in entries),wins=sum(b['wins'] for b in entries),published_positions=sum(b['count'] for b in entries),published_wins=sum(b['published_wins'] for b in entries),published_bytes=sum(l['bytes'] for l in layers),complete=len(entries)==1225,layers=layers,initial=dict(board=list(INITIAL),value=r.value(INITIAL),moves=r.actions(INITIAL)),verification='密区画は全塊のSHA-256・勝ち数・長さを照合。疎区画は番号列SHA-256と全収録値を元表に照合。全局面統計は元目録の値。')
    if require_full and (stats['initial']['value'] is None or any(a['value'] is None for a in stats['initial']['moves'])):raise ValueError('initial/children missing')
    atomic_json(dest/'stats.json',stats);atomic_json(dest/'manifest.json',m)
    print(f'VERIFIED {len(entries)} blocks; reused {reused}; {stats["published_positions"]:,} published; {stats["published_bytes"]:,} bytes',flush=True);return stats

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--level',type=int,choices=range(10),default=6);p.add_argument('--dense-max',type=int,default=42);p.add_argument('--workers',type=int,default=4);p.add_argument('--require-full',action='store_true');a=p.parse_args();convert(a.source,a.output,a.level,dense_max=a.dense_max,workers=a.workers,require_full=a.require_full)
if __name__=='__main__':main()
