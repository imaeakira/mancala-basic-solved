"""Read-only pre-publication check of documented opening results against the actual v2 table."""
import argparse
from pathlib import Path
from webdata import Reader

def check(reader):
    expected={1:1,2:1,3:0};unknown=False;conflict=False
    for n in range(1,5):
        p=(n,)*12;v=reader.value(p);a=reader.actions(p);values=[m['value'] for m in a]
        print(f'{n*12} stones: first={v}; actions={values}; child={"first" if v==1 else "second" if v==0 else "unknown"}')
        if v not in (0,1) or any(x not in (0,1) for x in values):unknown=True
        if n in expected and v is not None and v!=expected[n]:conflict=True
        if n==2 and any(v is not None and v!=e for v,e in zip(values,[0,0,0,0,0,1])):conflict=True
        if v in (0,1) and all(x in (0,1) for x in values) and v!=max(values):conflict=True
    if conflict:print('CONFLICT: stop publication');return 1
    if unknown:print('INCOMPLETE: full opening evidence not available');return 2
    print('VERIFIED: all four initial positions and all 24 actions');return 0

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('web',type=Path);a=p.parse_args();return check(Reader(a.web))
if __name__=='__main__':raise SystemExit(main())
