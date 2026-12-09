"""Development only: exact reach closure from a small supplied seed (not 48-stone research)."""
import argparse,csv,hashlib,struct
from collections import defaultdict
from pathlib import Path
from model import validate,locate,moves
from webdata import stem
from sparse import REACH_HEADER

def write_reach(root,board,dense_max):
    seen={tuple(board)};todo=[tuple(board)];blocks=defaultdict(list)
    while todo:
        p=todo.pop();A,B,i=locate(p)
        if A+B<=dense_max:continue # stones never increase
        blocks[A,B].append(i)
        for _,q,_,_,_ in moves(p):
            if q not in seen:seen.add(q);todo.append(q)
    root=Path(root)/'reach';root.mkdir(parents=True,exist_ok=False)
    with (root/'manifest.tsv').open('w',encoding='utf-8',newline='') as f:
        wr=csv.writer(f,delimiter='\t',lineterminator='\n');wr.writerow(REACH_HEADER)
        for A,B in sorted(blocks,key=lambda k:(sum(k),k[0])):
            ids=sorted(blocks[A,B]);b=struct.pack(f'<{len(ids)}Q',*ids);p=root/(stem(A,B)+'.u64');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);wr.writerow([A+B,A,B,len(ids),hashlib.sha256(b).hexdigest()])
    return sum(map(len,blocks.values()))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--board',default='1,1,1,1,1,0,1,1,1,1,1,0');p.add_argument('--dense-max',type=int,default=6);a=p.parse_args();board=validate(map(int,a.board.split(',')))
    if sum(board)>14:p.error('development fixture only, <=14 stones')
    print(write_reach(a.source,board,a.dense_max),'reachable sparse positions')
if __name__=='__main__':main()
