"""Converter regression with a small, genuine two-ply excerpt of the supplied TSVs."""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from make_kids_opening import convert

FIXTURE = ROOT / 'tests/fixtures/kids_opening_small'


class KidsOpening(unittest.TestCase):
    def test_small_excerpt_and_deterministic_cli(self):
        d = convert(FIXTURE)
        self.assertEqual(d['depth'], 2)
        self.assertEqual(len(d['nodes']), 42)
        self.assertEqual(d['nodes']['']['wins'], [3])
        self.assertEqual(d['nodes']['3']['wins'], [5, 6])
        self.assertEqual([x['path'] for x in d['firstTurns'] if x['firstWin']], ['35', '36'])
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp)/'a.json', Path(tmp)/'b.json'
            for out in (a, b):
                subprocess.run([sys.executable, str(ROOT/'tools/make_kids_opening.py'), str(FIXTURE), str(out)], check=True, capture_output=True)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            self.assertEqual(json.loads(a.read_bytes()), d)

    def test_reject_bad_material(self):
        # Each independently corrupts one required part of the source contract.
        for name, path, column, value in [
            ('opening_tree.tsv', '1', 'seat', '1'),
            ('opening_tree.tsv', '3', 'winning_moves', '5'),
            ('opening_tree.tsv', '35', 'A_row', '4,5,5,4,4,4'),
            ('opening_tree.tsv', '36', 'seat_win', '1'),
            ('first_turn.tsv', '35', 'first_player_win_if_optimal_after', '0'),
            ('opening_strategy.tsv', '3', 'strategy_move', '5'),
            ('opening_root.tsv', None, 'first_turn_complete_paths', '9'),
            ('opening_tree.tsv', '35', None, None),
            ('opening_strategy.tsv', '36', None, None),
        ]:
            with self.subTest(name=name, path=path, column=column), tempfile.TemporaryDirectory() as tmp:
                d = Path(tmp)
                shutil.copytree(FIXTURE, d, dirs_exist_ok=True)
                f = d/name
                with f.open('r', encoding='utf-8', newline='') as stream:
                    reader = csv.DictReader(stream, delimiter='\t')
                    data, fields = list(reader), reader.fieldnames
                for row in data[:]:
                    if path is None or row.get('path') == path:
                        if column is None:
                            data.remove(row)
                        else:
                            row[column] = value
                with f.open('w', encoding='utf-8', newline='') as stream:
                    w = csv.DictWriter(stream, fieldnames=fields, delimiter='\t', lineterminator='\n')
                    w.writeheader()
                    w.writerows(data)
                with self.assertRaises(ValueError):
                    convert(d)

    def test_bundled_data_matches_small_excerpt(self):
        data = json.loads((ROOT/'site/content/kids-opening.json').read_bytes())
        fixture = convert(FIXTURE)
        self.assertEqual(data['depth'], 5)
        self.assertEqual(len(data['nodes']), 5958)
        self.assertEqual(data['firstTurns'], fixture['firstTurns'])
        self.assertEqual({p:n for p,n in data['nodes'].items() if len(p)<=2}, fixture['nodes'])
        self.assertTrue(all(len(v)==64 for v in data['sourceSha256'].values()))


if __name__ == '__main__':
    unittest.main()
