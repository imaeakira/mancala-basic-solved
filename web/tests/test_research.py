"""Conversion regression: small fixture plus published compact payload contract."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from make_research import build, LIMIT, read_tsv

FIXTURE=ROOT/'tests/fixtures/research_small'
VERIFICATION=FIXTURE/'verification.json'

class TestResearch(unittest.TestCase):
    def test_small_fixture(self):
        data=build(FIXTURE,VERIFICATION)
        self.assertEqual(data['initial'],1)
        self.assertEqual(data['depth'],2)
        self.assertEqual(len(data['first']),11)
        self.assertEqual(sum(r[1] for r in data['first']),10)
        self.assertEqual(data['verification']['status'],'pending')
        self.assertEqual(len(data['accuracy']['endgame_all'][0]),13)
        self.assertEqual(len(data['examples']),2)
        self.assertTrue(all(x[3] not in x[4] for x in data['examples']))

    def test_complete_marker_and_fingerprint_required(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'input';shutil.copytree(FIXTURE,p)
            marker=p/'analysis_full48/COMPLETE';marker.unlink()
            with self.assertRaises(FileNotFoundError):build(p,VERIFICATION)
            marker.write_text('analysis_r1 complete\n',encoding='utf-8')
            f=p/'solver_full48/full48_manifest.tsv';f.write_bytes(f.read_bytes()+b'\n')
            with self.assertRaisesRegex(ValueError,'manifest mismatch'):build(p,VERIFICATION)

    def test_verification_update_is_bound_to_table(self):
        d=build(FIXTURE,VERIFICATION)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'status.json';v=dict(status='complete',manifest_sha256=d['manifest'],positions=d['positions'],evidence='fixture evidence')
            path.write_text(json.dumps(v),encoding='utf-8')
            self.assertEqual(build(FIXTURE,path)['verification'],v)
            v['positions']-=1;path.write_text(json.dumps(v),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'verification evidence'):build(FIXTURE,path)

    def test_published_payload(self):
        p=ROOT/'site/content/research.json';d=json.loads(p.read_text(encoding='utf-8'))
        self.assertLessEqual(p.stat().st_size,LIMIT)
        self.assertEqual(d['positions'],1399358844975)
        self.assertEqual(d['blocks'],1225)
        self.assertEqual(d['tree'][''],[1,1,'3'])
        self.assertEqual([x[0] for x in d['first'] if x[1] and x[2]],['35','36'])
        self.assertEqual(len(d['tree']),5958)
        self.assertEqual(len(d['strategy']),51)
        self.assertEqual(sum(len(v) for v in d['accuracy'].values()),113)
        self.assertNotIn('population',d)
        self.assertNotIn('layers',d)
        self.assertEqual(len(d['reach_rules']['rows']),49)
        self.assertEqual(len(d['patterns']),448)
        publication=json.loads((ROOT/'site/content/research-publication.json').read_text(encoding='utf-8'))
        self.assertEqual(sum(r['arrangements'] for r in publication['reachable_all']['layers']),d['positions'])
        self.assertEqual(d['wins'],851799101266)

if __name__=='__main__':unittest.main()
