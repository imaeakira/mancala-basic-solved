"""R13: deterministic real analysis excerpt; no synthetic winning labels."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from make_kids_tips import make


class KidsTips(unittest.TestCase):
    def test_fixture_and_reproduction(self):
        fixture = ROOT/'tests/fixtures/kids_tips_small'
        expected = (ROOT/'site/content/kids-tips.json').read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            for i in range(2):
                out = Path(tmp)/f'{i}.json'
                subprocess.run([sys.executable, str(ROOT/'tools/make_kids_tips.py'), str(fixture), str(out)], check=True)
                self.assertEqual(out.read_bytes(), expected)
        d = json.loads(expected)
        self.assertEqual(make(fixture), d)
        self.assertEqual(len(d['cards']), 5)
        self.assertEqual(sum(map(len,d['cards'].values())), 40)
        self.assertEqual(d['cards']['start4'][0]['wins'],[2])
        self.assertEqual(d['cards']['start4'][1]['wins'],[4,5])
        if (ROOT/'inputs/analysis_full48').exists():
            self.assertEqual(make(ROOT/'inputs/analysis_full48'),d)

    def test_rejects_false_losing_move(self):
        import csv
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp)/'sample'
            shutil.copytree(ROOT/'tests/fixtures/kids_tips_small', fixture)
            p = fixture/'mistakes.tsv'
            with p.open(encoding='utf-8', newline='') as f:
                reader = csv.DictReader(f, delimiter='\t')
                rows = list(reader)
                fields = reader.fieldnames
            target = next(r for r in rows if r['rule']=='extra_right')
            from make_kids_opening import holes
            target['chosen_losing_move'] = str(holes(target['winning_moves'])[0])
            with p.open('w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fields, delimiter='\t')
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaises(ValueError):
                make(fixture)
