"""Rebuild actual quiz, verify every bundled block, and check old puzzle identity."""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from make_kids_puzzles import make
from webdata import verify_block, Reader

class R17(unittest.TestCase):
    def test_quiz_reproduction(self):
        f=ROOT/'tests/fixtures'
        old=json.loads((f/'kids_puzzles_r16.json').read_text(encoding='utf-8'))['puzzles']
        result=make(f/'kids_puzzles_source.json',f/'kids_puzzles_r16.json',ROOT/'site/data')
        expected=(ROOT/'site/content/kids-puzzles.json').read_bytes()
        self.assertEqual((json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8'),expected)
        self.assertEqual([sum(q['level']==i for q in result['puzzles']) for i in [1,2,3]],[40]*3)
        self.assertEqual({q['id']:q['board'] for q in result['puzzles'][:len(old)]},{q['id']:q['board'] for q in old})
    def test_complete_layers_and_source_hashes(self):
        root=ROOT/'site/data/v2';m=json.loads((root/'manifest.json').read_text(encoding='utf-8'));stats=json.loads((root/'stats.json').read_text(encoding='utf-8'))
        self.assertEqual(len(m['blocks']),231)
        for b in m['blocks']:
            verify_block(root,dict(b,sha256=b['source_sha256'],bytes=(b['positions']+7)//8),b)
        self.assertEqual(stats['positions'],math.comb(32,12));self.assertEqual(stats['positions'],sum(b['positions'] for b in m['blocks']))
        self.assertEqual(stats['published_wins'],sum(b['wins'] for b in m['blocks']));self.assertEqual(stats['published_bytes'],sum(b['dat_bytes']+8*(b['chunks']+1) for b in m['blocks']))
        self.assertFalse(stats['complete']);self.assertTrue(all(x['complete'] for x in stats['layers']))
        r=Reader(ROOT/'site/data');self.assertEqual([a['hole'] for a in r.actions((1,)*12) if a['value']==1],[1,5])
