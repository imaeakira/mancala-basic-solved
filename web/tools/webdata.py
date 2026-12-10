"""Shared v1 local reader and streaming conversion (stdlib)."""
import csv,hashlib,json,struct,zlib
from pathlib import Path
from functools import lru_cache
from model import N6,locate,terminal,INITIAL,moves,action_value
CHUNK=524288
RAW=CHUNK//8
HEADER=['n','A','B','positions','wins','bytes','sha256']

def stem(A,B): return f'n{A+B:02d}/A{A:02d}_B{B:02d}'
def json_write(path,obj):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def manifest_rows(src):
    with (src/'manifest.tsv').open(encoding='utf-8',newline='') as f:
        rd=csv.DictReader(f,delimiter='\t')
        if rd.fieldnames!=HEADER: raise ValueError('manifest.tsv header mismatch')
        last=(-1,-1)
        for row in rd:
            d={k:int(row[k]) for k in HEADER[:-1]}; d['sha256']=row['sha256']
            n,A,B,p,w,s=(d[k] for k in HEADER[:-1])
            if not (0<=A<=n<=48 and B==n-A and (n,A)>last and p==N6[A]*N6[B] and 0<=w<=p and s==(p+7)//8 and len(d['sha256'])==64 and all(c in '0123456789abcdef' for c in d['sha256'])): raise ValueError(f'invalid manifest row: {row}')
            last=(n,A); yield d

def raw_chunks(path,compressed,size):
    with path.open('rb') as f:
        if not compressed:
            while (b:=f.read(RAW)): yield b
            return
        z=zlib.decompressobj(); pending=b''; out=bytearray(); total=0
        while True:
            if not pending: pending=f.read(RAW)
            if not pending: break
            out.extend(z.decompress(pending,RAW-len(out))); pending=z.unconsumed_tail
            if z.unused_data: raise ValueError('trailing compressed data')
            if len(out)==RAW:
                total+=len(out)
                if total>size: raise ValueError('source too large')
                yield bytes(out); out.clear()
            if z.eof:
                if pending or f.read(1): raise ValueError('trailing compressed data')
                break
        if not z.eof: raise ValueError('truncated zlib stream')
        if out: yield bytes(out)

def inflate(payload,length):
    z=zlib.decompressobj(-15); b=z.decompress(payload,length+1)
    if len(b)!=length or not z.eof or z.unused_data or z.unconsumed_tail: raise ValueError('invalid raw deflate chunk')
    return b

def verify_block(root,row,entry):
    A,B,p=row['A'],row['B'],row['positions']; base=root/stem(A,B)
    hash_=hashlib.sha256(); wins=0; total=0
    with base.with_suffix('.idx').open('rb') as ix,base.with_suffix('.dat').open('rb') as dat:
        start=struct.unpack('<Q',ix.read(8))[0]
        if start!=0: raise ValueError('index does not start at zero')
        for c in range(entry['chunks']):
            end=struct.unpack('<Q',ix.read(8))[0]
            if not start<end<=entry['dat_bytes']: raise ValueError('bad index offset')
            length=(min(CHUNK,p-c*CHUNK)+7)//8
            b=inflate(dat.read(end-start),length); hash_.update(b); wins+=int.from_bytes(b,'little').bit_count(); total+=len(b); start=end
            if c==entry['chunks']-1 and p%8 and b[-1]>>(p%8): raise ValueError('nonzero padding')
        if start!=entry['dat_bytes'] or ix.read(1) or dat.read(1): raise ValueError('extra bytes')
    if (hash_.hexdigest(),wins,total)!=(row['sha256'],row['wins'],row['bytes']): raise ValueError(f'source SHA/wins/size mismatch {A},{B}')

def convert_block(src,root,row,level=6):
    A,B,p=row['A'],row['B'],row['positions']; rel=stem(A,B); base=root/rel
    raw=src/'blocks'/(rel+'.bits'); comp=raw.with_suffix('.bits.z')
    if raw.exists()==comp.exists(): raise ValueError(f'exactly one .bits or .bits.z required: {rel}')
    base.parent.mkdir(parents=True,exist_ok=True)
    offset=0; count=0; chunks=(p+CHUNK-1)//CHUNK
    with base.with_suffix('.idx').open('wb') as ix,base.with_suffix('.dat').open('wb') as dat:
        ix.write(struct.pack('<Q',0))
        for c,b in enumerate(raw_chunks(comp if comp.exists() else raw,comp.exists(),row['bytes'])):
            if c>=chunks or len(b)!=(min(CHUNK,p-c*CHUNK)+7)//8: raise ValueError(f'bad source size: {rel}')
            z=zlib.compressobj(level,zlib.DEFLATED,-15); enc=z.compress(b)+z.flush()
            dat.write(enc); offset+=len(enc); ix.write(struct.pack('<Q',offset)); count+=1
    if count!=chunks: raise ValueError(f'missing chunks: {rel}')
    entry=dict(n=A+B,A=A,B=B,positions=p,chunks=chunks,dat_bytes=offset,wins=row['wins'])
    verify_block(root,row,entry); return entry

class Reader:
    def __init__(self,root):
        # 目録は、渡したフォルダの直下・data/（公開のデータセットの形）・v2/・v1/（変換の出力の形）の順に探す（12/10 の独立レビュー）
        root=Path(root); self.root=next((d for d in (root,root/'data',root/'v2') if (d/'manifest.json').exists()),root/'v1')
        self._init(json.loads((self.root/'manifest.json').read_text(encoding='utf-8')))
    @classmethod
    def from_manifest(cls,root,m):
        r=cls.__new__(cls);r.root=Path(root);r._init(m);return r
    def _init(self,m):
        if m['version'] not in (1,2) or (m['rules'],m['chunk_positions'],m['compression'])!=('mancala-basic-48',CHUNK,'deflate-raw'):raise ValueError('manifest version')
        if m['version']==2 and m['sparse_page_positions']!=4096:raise ValueError('sparse page size')
        self.blocks={(b['A'],b['B']):b for b in m['blocks']}
    @lru_cache(maxsize=256)
    def chunk(self,A,B,c):
        b=self.blocks[A,B]; base=self.root/stem(A,B)
        with base.with_suffix('.idx').open('rb') as f:
            f.seek(8*c); lo,hi=struct.unpack('<QQ',f.read(16))
        if not 0<=lo<hi<=b['dat_bytes']: raise ValueError('bad offset')
        with base.with_suffix('.dat').open('rb') as f:
            f.seek(lo); enc=f.read(hi-lo)
        return inflate(enc,(min(CHUNK,b['positions']-c*CHUNK)+7)//8)
    @lru_cache(maxsize=16)
    def sparse_index(self,A,B):
        b=self.blocks[A,B];raw=(self.root/stem(A,B)).with_suffix('.idx').read_bytes();v=struct.unpack(f'<{2*b["chunks"]+1}Q',raw)
        return v[:-1:2],v[1::2]+(v[-1],)
    @lru_cache(maxsize=128)
    def sparse_page(self,A,B,c):
        b=self.blocks[A,B];first,off=self.sparse_index(A,B);count=min(4096,b['count']-c*4096)
        with (self.root/stem(A,B)).with_suffix('.dat').open('rb') as f:
            f.seek(off[c]);data=inflate(f.read(off[c+1]-off[c]),8*count+(count+7)//8)
        ids=struct.unpack(f'<{count}Q',data[:8*count]);return ids,data[8*count:]
    def number_at(self,b,j):
        if b.get('kind')!='sparse':return j
        c,k=divmod(j,4096);return self.sparse_page(b['A'],b['B'],c)[0][k]
    def value(self,p):
        from bisect import bisect_right,bisect_left
        t=terminal(p)
        if t is not None:return t
        A,B,i=locate(p);b=self.blocks.get((A,B))
        if b is None:return None
        if b.get('kind')=='sparse':
            if not b['count']:return None
            first,_=self.sparse_index(A,B);c=bisect_right(first,i)-1
            if c<0:return None
            ids,bits=self.sparse_page(A,B,c);j=bisect_left(ids,i)
            if j==len(ids) or ids[j]!=i:return None
            return (bits[j//8]>>(j%8))&1
        c,j=divmod(i,CHUNK);return (self.chunk(A,B,c)[j//8]>>(j%8))&1
    def actions(self,p):
        return [dict(hole=h+1,board=list(q),same=same,value=action_value(self.value(q),same)) for h,q,same,_,_ in moves(p)]
