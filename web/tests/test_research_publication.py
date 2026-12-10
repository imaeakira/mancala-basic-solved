"""Published reachability counts must never use the all-arrangements counts."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from make_research_publication import build, encode

FIXTURE = ROOT / 'tests/fixtures/research_publication/manifest.json'


class ResearchPublication(unittest.TestCase):
    def test_reachable_counts_terminal_and_empty_splits(self):
        data = build(FIXTURE)
        self.assertEqual(data['dense_max'], 2)
        high, low = data['reachable']
        self.assertEqual(high, {'stones': 4, 'positions': 3, 'wins': 3, 'terminal': 0, 'splits': [[2, 2, 3, 3]]})
        self.assertEqual(low['positions'], 14)
        self.assertEqual(low['wins'], 8)
        self.assertEqual(low['terminal'], 2)
        self.assertEqual(low['splits'], [[0, 3, 2, 2], [1, 2, 7, 4], [2, 1, 5, 2]])

    def test_missing_published_wins_is_not_replaced_by_wins(self):
        data = json.loads(FIXTURE.read_text(encoding='utf-8'))
        del data['blocks'][1]['published_wins']
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'manifest.json'
            path.write_text(json.dumps(data), encoding='utf-8')
            with self.assertRaises(KeyError):
                build(path)

    def test_invalid_or_duplicate_counts_rejected(self):
        original = json.loads(FIXTURE.read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'manifest.json'
            for change in ('too_many_wins', 'duplicate'):
                data = copy.deepcopy(original)
                if change == 'too_many_wins':
                    data['blocks'][1]['published_wins'] = 3
                else:
                    data['blocks'].append(data['blocks'][1])
                path.write_text(json.dumps(data), encoding='utf-8')
                with self.assertRaises(ValueError):
                    build(path)

    def test_bundled_output_is_rebuilt_byte_for_byte(self):
        data = build(ROOT / 'tests/fixtures/research_publication/published_manifest.json', ROOT / 'tests/fixtures/research_publication/reachable_layers.tsv')  # 公開した表の目録の写し（Hugging Face の data/manifest.json と同じバイト）
        self.assertEqual(encode(data), (ROOT / 'site/content/research-publication.json').read_bytes())
        self.assertEqual([(x['stones'], x['positions'], x['wins']) for x in data['reachable']], [
            (48, 12, 12), (47, 343, 204), (46, 12635, 6641),
            (45, 548625, 275381), (44, 15524858, 8123403), (43, 192894462, 107306366),
        ])
        self.assertEqual([len(x['splits']) for x in data['reachable']], [1, 10, 21, 32, 43, 44])
        self.assertEqual([x['terminal'] for x in data['reachable']], [0, 0, 0, 0, 0, 262])


if __name__ == '__main__':
    unittest.main()
