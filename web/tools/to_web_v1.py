"""Convert format.md into web-format.md; verify every decompressed block."""
import argparse,shutil,tempfile,os
from pathlib import Path
from math import comb
from webdata import *

def convert(source,output,level=6):
    source,output=Path(source),Path(output); output.mkdir(parents=True,exist_ok=True); dest=output/'v1'
    if dest.exists(): raise FileExistsError(f'{dest} already exists; use new output directory')
    rows=list(manifest_rows(source))
    if not rows: raise ValueError('empty manifest')
    tmp=Path(tempfile.mkdtemp(prefix='.v1-',dir=output))
    try:
        entries=[]
        for i,row in enumerate(rows):
            entries.append(convert_block(source,tmp,row,level))
            if i==len(rows)-1 or rows[i+1]['n']!=row['n']: print(f"Verified through layer {row['n']}: {i+1}/{len(rows)} blocks",flush=True)
        json_write(tmp/'manifest.json',dict(version=1,rules='mancala-basic-48',chunk_positions=CHUNK,compression='deflate-raw',blocks=entries))
        r=Reader.__new__(Reader); r.root=tmp; r.blocks={(b['A'],b['B']):b for b in entries}
        layers=[]
        for n in sorted({b['n'] for b in entries}):
            es=[b for b in entries if b['n']==n]; positions=sum(b['positions'] for b in es); wins=sum(b['wins'] for b in es)
            layers.append(dict(n=n,positions=positions,wins=wins,expected_positions=comb(n+11,11),complete=len(es)==n+1))
        stats=dict(version=1,positions=sum(b['positions'] for b in entries),wins=sum(b['wins'] for b in entries),complete=len(entries)==1225,layers=layers,initial=dict(board=list(INITIAL),value=r.value(INITIAL),moves=r.actions(INITIAL)),verification='全塊を再展開し、元目録の区画SHA-256・勝ち数・バイト数と照合（変換検証）')
        json_write(tmp/'stats.json',stats); os.rename(tmp,dest)
    except BaseException:
        shutil.rmtree(tmp,ignore_errors=True); raise
    print(f'VERIFIED {len(entries)} blocks, {stats["positions"]:,} positions; {sum(b["chunks"] for b in entries):,} chunks')
    return stats

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('source',type=Path); p.add_argument('output',type=Path); p.add_argument('--level',type=int,choices=range(0,10),default=6); a=p.parse_args(); convert(a.source,a.output,a.level)
if __name__=='__main__':main()
