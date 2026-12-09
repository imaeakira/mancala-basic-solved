"""Bounded opening tree, all moves at every expanded node, memoized by (board,depth)."""
import argparse
from pathlib import Path
from model import INITIAL,validate,moves,action_value
from webdata import Reader,json_write

def generate(reader,board=INITIAL,depth=3,budget=5000):
    nodes={}; keys={}
    def visit(p,d):
        key=(p,d)
        if key in keys: return keys[key]
        if len(nodes)>=budget: return None
        id=str(len(nodes)); keys[key]=id; node=dict(board=list(p),value=reader.value(p),moves=[],expanded=False); nodes[id]=node
        if d:
            for h,q,same,_,_ in moves(p):
                node['moves'].append(dict(hole=h+1,same=same,value=action_value(reader.value(q),same),child=visit(q,d-1)))
            node['expanded']=True
        return id
    root=visit(tuple(board),depth)
    return dict(version=1,rules='mancala-basic-48',depth=depth,budget=budget,root=root,nodes=nodes)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('data',type=Path); p.add_argument('output',type=Path); p.add_argument('--board',help='12 comma separated counts; default initial board'); p.add_argument('--depth',type=int,default=3); p.add_argument('--budget',type=int,default=5000);p.add_argument('--require-complete',action='store_true'); a=p.parse_args()
    if not 0<=a.depth<=20 or a.budget<1: p.error('depth 0..20, positive budget')
    board=validate(map(int,a.board.split(','))) if a.board else INITIAL
    tree=generate(Reader(a.data),board,a.depth,a.budget)
    if a.require_complete and any(n['value'] is None or any(m['value'] is None for m in n['moves']) for n in tree['nodes'].values()):raise ValueError('unavailable value in opening tree')
    json_write(a.output,tree); print(f'{len(tree["nodes"])} nodes')
if __name__=='__main__':main()
