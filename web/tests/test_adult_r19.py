"""R19: exact census source, invariant rejection and published data regression."""
import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from make_research import LIMIT
from reach_choice import COLUMNS, RULES, read_reach_choice

FIXTURE = ROOT/'tests/fixtures/r19/layers.tsv'
PAYLOAD = ROOT/'site/content/research.json'

class TestReachChoice(unittest.TestCase):
    def test_full_census(self):
        data = read_reach_choice(FIXTURE)
        total = dict(zip(COLUMNS, data['total']))
        self.assertEqual((total['positions'], total['choice_n'], total['all_win_n'], total['all_lose_n']),
                         (130534456737, 63614428964, 19904285063, 47015742710))
        self.assertEqual([total[r+'_choice_correct_n'] for r in RULES],
                         [30080775138,25134984975,42572247660,27347651309,28290393000,40867452021,44019593000,44023044721])
        self.assertEqual(total['random_choice_units60'], 1822042461845)
        self.assertEqual(total['no_rule_correct_n'], 6543646947)
        self.assertEqual(total['all_rules_correct_n'], 5991085711)
        self.assertEqual(total['extra_all_lose_n'], 3062060951)
        self.assertEqual(total['extra_any_n'], 37152618847)
        self.assertEqual(f"{total['choice_n']/total['positions']:.2%}", '48.73%')
        self.assertEqual(f"{total['random_choice_units60']/(60*total['choice_n']):.2%}", '47.74%')
        self.assertEqual([r[0] for r in data['rows']],list(range(49)))
        published = json.loads(PAYLOAD.read_text(encoding='utf-8'))
        self.assertEqual(published.pop('reach_choice'),data)
        self.assertLessEqual(PAYLOAD.stat().st_size,LIMIT)
        for key in ('reach_rules','endgame','patterns'):
            self.assertNotIn(key,published)
        self.assertNotIn('population',published)
        self.assertNotIn('layers',published)
        raw = (json.dumps(published,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode('utf-8')
        self.assertEqual(hashlib.sha256(raw).hexdigest(), '4b0bd76a0d2513439093b3e019fd2415904c99f6f61d0aaf13013d206976b503')

    def test_invalid_input(self):
        with FIXTURE.open('r',encoding='utf-8',newline='') as f:
            source = list(csv.reader(f,delimiter='\t'))
        for column in ('positions','winning_n','choice_n','all_win_n','all_lose_n','rightmost_correct_n',
                       'extra_right_choice_correct_n','random_choice_units60','random_win_units60',
                       'l2_w1','hole1_win_n','hole2_legal_n','extra_all_lose_n','no_rule_correct_n'):
            with self.subTest(column=column), tempfile.TemporaryDirectory() as td:
                rows = [r[:] for r in source]
                col = COLUMNS.index(column)
                # Set impossible values for the overlap count; otherwise break an identity by 1.
                rows[9][col] = str(int(rows[9][col])+1 if column!='no_rule_correct_n' else 10**15)
                path=Path(td)/'layers.tsv'
                with path.open('w',encoding='utf-8',newline='') as f:
                    csv.writer(f,delimiter='\t',lineterminator='\n').writerows(rows)
                with self.assertRaises(ValueError): read_reach_choice(path)
        for rows in (source[:-1], source[:4]+source[5:], [source[0][:-1],*source[1:]], source[:4]+[source[3]]+source[4:]):
            with tempfile.TemporaryDirectory() as td:
                path=Path(td)/'layers.tsv'
                with path.open('w',encoding='utf-8',newline='') as f:
                    csv.writer(f,delimiter='\t',lineterminator='\n').writerows(rows)
                with self.assertRaises(ValueError): read_reach_choice(path)

    def test_weighted_rate_and_histogram(self):
        data=read_reach_choice(FIXTURE)
        rows=[dict(zip(COLUMNS,row)) for row in data['rows']]
        # Different-sized layers must not be given the same weight.
        a,b=rows[3],rows[4]
        weighted=(a['random_choice_units60']+b['random_choice_units60'])/(60*(a['choice_n']+b['choice_n']))
        direct=sum(r[f'l{l}_w{w}']*w/l for r in (a,b) for l in range(2,7) for w in range(1,l))/(a['choice_n']+b['choice_n'])
        self.assertAlmostEqual(weighted,direct)
        self.assertNotAlmostEqual(weighted,(a['random_choice_units60']/60/a['choice_n']+b['random_choice_units60']/60/b['choice_n'])/2)
        self.assertTrue(all(r['choice_n']==0 for r in rows[:3]))

if __name__=='__main__': unittest.main()
