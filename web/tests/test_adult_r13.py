"""R13 data provenance and public numbering documentation."""
import csv
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from make_research_publication import build, encode

FIX = ROOT / 'tests/fixtures/research_publication'
LAYERS = FIX / 'reachable_layers.tsv'
MANIFEST = FIX / 'published_manifest.json'


class AdultR13(unittest.TestCase):
    def test_all_reachable_layers(self):
        rows = list(csv.DictReader(LAYERS.read_text(encoding='utf-8').splitlines(), delimiter='\t'))
        data = build(MANIFEST, LAYERS)
        self.assertEqual(encode(data), (ROOT / 'site/content/research-publication.json').read_bytes())
        full = data['reachable_all']
        self.assertEqual([r['stones'] for r in full['layers']], list(range(48, -1, -1)))
        for source, actual in zip(reversed(rows), full['layers']):
            n = int(source['n'])
            self.assertEqual(actual, dict(stones=n, arrangements=math.comb(n+11,11),
                                          positions=int(source['count']), wins=int(source['mover_wins']),
                                          terminal=int(source['terminal'])))
        self.assertEqual(full['total'], dict(arrangements=1399358844975, positions=130544865161,
                                            wins=83523938801, terminal=10408424))
        self.assertEqual(full['dense']['positions'], 130335884226)
        self.assertEqual(full['dense']['arrangements'], 343006888770)
        self.assertAlmostEqual(full['total']['positions']/full['total']['arrangements']*100, 9.33, places=2)
        self.assertAlmostEqual(full['dense']['positions']/full['dense']['arrangements']*100, 38.00, places=2)
        self.assertAlmostEqual(full['total']['wins']/full['total']['positions']*100, 63.98, places=2)
        self.assertEqual(data['reachable'], build(MANIFEST)['reachable'])

    def test_reject_inconsistent_or_missing_rows(self):
        original = LAYERS.read_text(encoding='utf-8').splitlines()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'layers.tsv'
            for rows in (original[:-1], original + [original[-1]],
                         original[:-1] + [original[-1].replace('48\t12\t', '48\t13\t', 1)]):
                path.write_text('\n'.join(rows)+'\n', encoding='utf-8')
                with self.assertRaises(ValueError):
                    build(MANIFEST, path)

    def test_numbering_in_documents(self):
        # public_README is in extra/ of the delivery, not necessarily installed in web/.
        paths = [ROOT / 'docs/dataset-card.md', ROOT / 'extra/public_README.md']
        for path in paths:
            if not path.exists() and path.name == 'public_README.md':
                installed = ROOT.parent / 'public/README.md'
                path = installed if installed.exists() else FIX / 'public_README_r13.md'
            text = path.read_text(encoding='utf-8')
            for old in ('①〜⑥', '①–⑥', '①～⑥'):
                self.assertNotIn(old, text)
            for term in ('1〜6番','7番','8〜13番','14番'):
                self.assertIn(term, text)
        if paths[1].exists():
            self.assertEqual(paths[1].read_bytes(), (FIX / 'public_README_r13.md').read_bytes())
        dataset = paths[0].read_text(encoding='utf-8')
        self.assertIn('`mover_pits`・`opponent_pits`＝手番の人と相手の穴の石（各自から見て左から）', dataset)


if __name__ == '__main__':
    unittest.main()
