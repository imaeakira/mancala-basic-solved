"""v2 sparse pages: sorted u64 IDs followed by packed LSB values, raw deflate."""
import csv, hashlib, struct, zlib
from pathlib import Path
from bisect import bisect_right, bisect_left
from webdata import RAW, CHUNK, stem, raw_chunks, inflate
PAGE=4096
REACH_HEADER=['n','A','B','count','sha256']

def source_file(src,row):
    p=src/'blocks'/(stem(row['A'],row['B'])+'.bits'); z=p.with_suffix('.bits.z')
    if p.exists()==z.exists(): raise ValueError(f'exactly one source required: {p}')
    return (z,True) if z.exists() else (p,False)

def reach_rows(src,rows):
    result={}; prev=(-1,-1)
    with (src/'reach/manifest.tsv').open(encoding='utf-8',newline='') as f:
        rd=csv.DictReader(f,delimiter='\t')
        if rd.fieldnames!=REACH_HEADER: raise ValueError('reach manifest header')
        for r in rd:
            n,A,B,count=map(int,(r[k] for k in REACH_HEADER[:-1])); sha=r['sha256']; key=(A,B)
            if key not in rows or n!=A+B or (n,A)<=prev or not 0<count<=rows[key]['positions'] or len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha): raise ValueError(f'bad reach row: {r}')
            result[key]=dict(count=count,sha256=sha);prev=(n,A)
    return result

def id_pages(src,row,reach):
    path=src/'reach'/(stem(row['A'],row['B'])+'.u64'); h=hashlib.sha256(); prev=-1
    with path.open('rb') as f:
        for start in range(0,reach['count'],PAGE):
            count=min(PAGE,reach['count']-start); raw=f.read(8*count)
            if len(raw)!=8*count: raise ValueError('short reach file')
            h.update(raw); ids=struct.unpack(f'<{count}Q',raw)
            if ids[0]<=prev or ids[-1]>=row['positions'] or any(a>=b for a,b in zip(ids,ids[1:])): raise ValueError('reach IDs not sorted/unique/in range')
            prev=ids[-1]; yield ids,raw
        if f.read(1) or h.hexdigest()!=reach['sha256']: raise ValueError('reach SHA/size mismatch')

class SourceScan:
    """Monotone streaming access; no whole block in RAM. Finish verifies full source."""
    def __init__(self,src,row):
        self.row=row; p,z=source_file(src,row);self.it=iter(raw_chunks(p,z,row['bytes']));self.h=hashlib.sha256();self.wins=0;self.size=0;self.c=-1;self.b=b''
    def advance(self):
        b=next(self.it); self.c+=1; expected=min(RAW,self.row['bytes']-self.size)
        if expected<=0 or len(b)!=expected: raise ValueError('source length')
        self.size+=len(b); self.h.update(b); self.wins+=int.from_bytes(b,'little').bit_count();self.b=b
    def values(self,ids):
        bits=bytearray((len(ids)+7)//8)
        for j,i in enumerate(ids):
            c,k=divmod(i,CHUNK)
            while self.c<c:
                try:self.advance()
                except StopIteration:raise ValueError('short source') from None
            if c!=self.c:raise ValueError('non-monotonic source lookup')
            bits[j//8]|=((self.b[k//8]>>(k%8))&1)<<(j%8)
        return bytes(bits)
    def finish(self):
        try:
            while True:self.advance()
        except StopIteration:pass
        r=self.row
        if self.size!=r['bytes'] or self.h.hexdigest()!=r['sha256'] or self.wins!=r['wins'] or (r['positions']%8 and self.b[-1]>>(r['positions']%8)):raise ValueError('source SHA/wins/size/padding mismatch')

def verify_sparse(src,root,row,reach,entry):
    base=root/stem(row['A'],row['B']); count=reach['count']; pages=(count+PAGE-1)//PAGE
    if count==0:return
    ix=base.with_suffix('.idx').read_bytes()
    if len(ix)!=16*pages+8:raise ValueError('sparse index size')
    vals=struct.unpack(f'<{2*pages+1}Q',ix); offsets=vals[1::2]+(vals[-1],); firsts=vals[:-1:2]
    if offsets[0]!=0 or offsets[-1]!=entry['dat_bytes'] or any(a>=b for a,b in zip(offsets,offsets[1:])):raise ValueError('sparse offsets')
    scan=SourceScan(src,row);h=hashlib.sha256();wins=0
    with base.with_suffix('.dat').open('rb') as f:
        for c,(ids,raw) in enumerate(id_pages(src,row,reach)):
            size=len(raw)+(len(ids)+7)//8
            if firsts[c]!=ids[0] or offsets[c+1]-offsets[c]>2*size+64:raise ValueError('sparse page header')
            data=inflate(f.read(offsets[c+1]-offsets[c]),size); got=data[:len(raw)];bits=data[len(raw):];h.update(got)
            if got!=raw or bits!=scan.values(ids):raise ValueError('sparse IDs/values mismatch')
            wins+=int.from_bytes(bits,'little').bit_count()
        if f.read(1):raise ValueError('sparse trailing bytes')
    scan.finish()
    if h.hexdigest()!=reach['sha256'] or wins!=entry['published_wins']:raise ValueError('sparse SHA/wins mismatch')

def convert_sparse(src,root,row,reach,level):
    count=reach['count'];pages=(count+PAGE-1)//PAGE
    entry=dict(n=row['n'],A=row['A'],B=row['B'],positions=row['positions'],wins=row['wins'],kind='sparse',count=count,chunks=pages,dat_bytes=0,published_wins=0,reach_sha256=reach.get('sha256'))
    if not count:return entry
    base=root/stem(row['A'],row['B']);base.parent.mkdir(parents=True,exist_ok=True);scan=SourceScan(src,row);off=0;wins=0
    with base.with_suffix('.idx').open('wb') as ix,base.with_suffix('.dat').open('wb') as dat:
        for ids,raw in id_pages(src,row,reach):
            bits=scan.values(ids);wins+=int.from_bytes(bits,'little').bit_count();z=zlib.compressobj(level,zlib.DEFLATED,-15);enc=z.compress(raw+bits)+z.flush()
            ix.write(struct.pack('<QQ',ids[0],off));dat.write(enc);off+=len(enc)
        ix.write(struct.pack('<Q',off))
    # Source validated independently during verification, not only while producing pages.
    scan.it.close();entry.update(dat_bytes=off,published_wins=wins);verify_sparse(src,root,row,reach,entry);return entry
