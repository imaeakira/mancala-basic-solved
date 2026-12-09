import unittest,sys,contextlib,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from check_kid_openings import check
class Fake:
    def __init__(self,values):self.v=values
    def value(self,p):return self.v[p[0]][0]
    def actions(self,p):return [{'hole':i+1,'value':x} for i,x in enumerate(self.v[p[0]][1])]
class OpeningCheck(unittest.TestCase):
    def test_complete_and_unknown_and_conflict(self):
        a={1:(1,[1,0,0,0,0,0]),2:(1,[0,0,0,0,0,1]),3:(0,[0]*6),4:(0,[0]*6)}
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(check(Fake(a)),0);a[4]=(1,[1,0,0,0,0,0]);self.assertEqual(check(Fake(a)),0)
            a[4]=(None,[None]*6);self.assertEqual(check(Fake(a)),2)
            a[2]=(1,[0,0,0,0,1,0]);self.assertEqual(check(Fake(a)),1)
