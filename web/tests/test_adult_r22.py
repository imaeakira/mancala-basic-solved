"""R22: deleted section data is no longer a build dependency."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from make_research import build, LIMIT

class R22(unittest.TestCase):
    def test_removed_sources_are_not_required(self):
        fixture = ROOT / 'tests/fixtures/research_small'
        with tempfile.TemporaryDirectory() as td:
            inputs = Path(td) / 'inputs'
            shutil.copytree(fixture, inputs)
            expected = build(inputs, fixture / 'verification.json')
            for name in ('endgame_rules.tsv', 'endgame_patterns.tsv'):
                (inputs / 'analysis_full48' / name).unlink()
            actual = build(inputs, fixture / 'verification.json')
            self.assertEqual(actual, expected)
            for key in ('reach_rules', 'endgame', 'patterns'):
                self.assertNotIn(key, actual)

    def test_published_contract(self):
        path = ROOT / 'site/content/research.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        self.assertLess(path.stat().st_size, LIMIT)
        for key in ('reach_rules', 'endgame', 'patterns'):
            self.assertNotIn(key, data)
        for key in ('first', 'tree', 'strategy', 'reach_choice', 'examples', 'seats'):
            self.assertIn(key, data)
        self.assertEqual(len(data['reach_choice']['rows']), 49)
        self.assertEqual(len(data['examples']), 16)

if __name__ == '__main__':
    unittest.main()
