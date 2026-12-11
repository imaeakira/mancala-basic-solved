"""R21: census arithmetic, source integrity and independently checked example masks."""
import csv
import json
import shutil
import sys
import tempfile
import unittest
from functools import lru_cache
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from model import terminal, moves, action_value
from webdata import Reader
from reach_choice import read_reach_choice
from reach_rules import read_reach_rules, COLUMNS

FIX=ROOT/'tests/fixtures/r21'
DATA=ROOT/'site/content/research.json'

class RulesCensus(unittest.TestCase):
    def test_census(self):
        choice=read_reach_choice(FIX/'r2_layers.tsv')
        d=read_reach_rules(FIX,ROOT/'tests/fixtures/r19/layers.tsv',choice)
        raw=json.loads(DATA.read_text(encoding='utf-8'))
        self.assertNotIn('reach_rules',raw);self.assertLess(DATA.stat().st_size,300000)
        self.assertEqual(raw['reach_choice'],choice)
        t=dict(zip(COLUMNS,d['total']))
        expected={'all_positions':130534456737,'choice_positions':63614428964,'choice_finish_any_n':93866137,'all_finish_any_n':160608996,'choice_no_finish_unsafe_any_n':117570623,'all_no_finish_unsafe_any_n':196698485,'choice_neither_n':63402992204,'all_neither_n':130177149256,'choice_rule2_resolves_n':32592109,'all_all_unsafe_n':469002,'choice_safety_changed_n':4216182,'choice_safety_gain_n':3451721,'all_safety_changed_n':8504391,'all_safety_gain_n':3451721}
        for k,v in expected.items():self.assertEqual(t[k],v,k)
        self.assertEqual(t['choice_immediate_any_n'],0)
        for k,vals,scale in [('random_units60',['47.74%','47.82%','47.87%'],60),('rightmost_correct_n',['47.29%','47.39%','47.40%'],1)]:
            self.assertEqual([f"{t['choice_'+p+k]/(scale*t['choice_positions']):.2%}" for p in ('','rule1_','rules_')],vals)
        self.assertEqual(f"{t['choice_rule2_resolves_n']/t['choice_no_finish_unsafe_any_n']:.2%}",'27.72%')
        self.assertNotIn('population',raw);self.assertNotIn('layers',raw)
        publication=json.loads((ROOT/'site/content/research-publication.json').read_text(encoding='utf-8'))
        self.assertEqual(publication['reachable_all']['total']['positions'],130544865161)

    def test_reject_inconsistent_sources(self):
        choice=read_reach_choice(FIX/'r2_layers.tsv')
        for name,col in [('layers.tsv','choice_finish_any_n'),('blocks.tsv','all_positions'),('examples.tsv','legal_mask'),('r2_layers.tsv','choice_n')]:
            with self.subTest(name=name),tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)
                for f in FIX.iterdir():shutil.copyfile(f,path/f.name)
                f=path/name
                with f.open(encoding='utf-8',newline='') as io: rows=list(csv.reader(io,delimiter='\t'))
                j=rows[0].index(col);rows[4][j]=str(int(rows[4][j])+1)
                with f.open('w',encoding='utf-8',newline='') as io:csv.writer(io,delimiter='\t',lineterminator='\n').writerows(rows)
                with self.assertRaises(ValueError):read_reach_rules(path,FIX/'r2_layers.tsv',choice)

    def test_examples_from_real_table_and_rules(self):
        # Retain independent checks of the historical analysis fixture, not the public payload.
        choice=read_reach_choice(FIX/'r2_layers.tsv')
        raw=read_reach_rules(FIX,ROOT/'tests/fixtures/r19/layers.tsv',choice); reader=Reader(ROOT/'site/data')
        @lru_cache(None)
        def can_finish(p):
            if terminal(p) is not None:return terminal(p)==1
            return any(action_value(terminal(q),same)==1 or (same and terminal(q) is None and can_finish(q)) for _,q,same,_,_ in moves(p))
        for n,category,board,L,W,F,U,I in raw['examples']:
            with self.subTest(n=n,category=category):
                p=tuple(board);f=u=i=0
                for h,q,same,_,_ in moves(p):
                    win=action_value(terminal(q),same)==1
                    if win:i|=1<<h
                    if win or (same and terminal(q) is None and can_finish(q)):f|=1<<h
                    if not same and terminal(q) is None and can_finish(q):u|=1<<h
                self.assertEqual((f,u,i),(F,U,I))
                self.assertEqual(sum(1<<(a['hole']-1) for a in reader.actions(p) if a['value']==1),W)
                self.assertEqual(sum(1<<h for h,*_ in moves(p)),L)
        self.assertEqual(len(raw['examples']),40)

if __name__=='__main__':unittest.main()
