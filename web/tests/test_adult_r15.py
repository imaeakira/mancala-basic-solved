"""R15: independent small census, conditional formula and conversion validation."""
import csv
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from make_research import build, CHOICE_RULES, LIMIT
from test_python import independent_sow, independent_value, compositions

FIXTURE = ROOT / 'tests/fixtures/research_small'
VERIFICATION = FIXTURE / 'verification.json'


@lru_cache(None)
def can_finish(a):
    if not any(a):
        return True
    for h, k in enumerate(a):
        if not k:
            continue
        q, same, _, _ = independent_sow(a + (0,) * 6, h)
        own = q[:6] if same else q[6:]
        if not any(own) or (same and can_finish(own)):
            return True
    return False


def census(n):
    """Enumerate all nonterminal boards using the existing independent rule oracle.

    Count random probabilities directly, rather than using either TSV formula.
    """
    positions = winning_n = choice_n = 0
    overall = [0, 0, 0]
    hits = [0, 0, 0]
    random_all = random_choice = Fraction(0)
    for a_total in range(1, n):
        for a in compositions(a_total):
            for b in compositions(n - a_total):
                positions += 1
                p = a + b
                legal = [h for h, k in enumerate(a) if k]
                winning, extra, score = [], {}, {}
                for h in legal:
                    q, same, _, _ = independent_sow(p, h)
                    if independent_value(q) == int(same):
                        winning.append(h)
                    x, y = (q[:6], q[6:]) if same else (q[6:], q[:6])
                    now = not any(x)
                    finish = now or (same and can_finish(x))
                    unsafe = not now and not same and can_finish(y)
                    reply = (sum(independent_sow(y + (0,) * 6, i)[1]
                                 for i, k in enumerate(y) if k)
                             if not now and not same else 0)
                    extra[h] = (same, h)
                    score[h] = (finish, not unsafe, same, -sum(x), -reply, h)
                if not winning:
                    continue
                winning_n += 1
                mixed = len(winning) < len(legal)
                choice_n += mixed
                probability = Fraction(len(winning), len(legal))
                random_all += probability
                if mixed:
                    random_choice += probability
                picks = (max(legal), max(legal, key=extra.get), max(legal, key=score.get))
                for i, pick in enumerate(picks):
                    overall[i] += pick in winning
                    hits[i] += mixed and pick in winning
    return positions, winning_n, choice_n, overall, hits, random_all, random_choice


def alter(path, column, value, row_filter=lambda r: True):
    with path.open('r', encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f, delimiter='\t')
        rows, fields = list(reader), reader.fieldnames
    for row in rows:
        if row_filter(row):
            row[column] = str(value)
            break
    else:
        raise AssertionError('missing test row')
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


class AdultChoice(unittest.TestCase):
    def test_small_fixture_matches_exhaustive_independent_census(self):
        data = build(FIXTURE, VERIFICATION)
        choice = data['endgame_choice']
        self.assertEqual(choice['source'], 'endgame_all')
        self.assertEqual(tuple(choice['rules']), CHOICE_RULES)
        row, = choice['rows']
        n = row['n']
        positions, W, C, overall, hits, total, mixed_total = census(n)
        self.assertEqual((row['positions'], row['winning_n'], row['choice_n']), (positions, W, C))
        self.assertEqual(row['correct_n'], hits)
        self.assertEqual(row['rates'], [h / C for h in hits])
        self.assertEqual([h - (W - C) for h in overall], hits)
        self.assertEqual(total - (W - C), mixed_total)
        self.assertAlmostEqual(row['random_expected'], float(mixed_total / C), delta=1e-9)
        prior, = data['accuracy']['endgame_all']
        self.assertAlmostEqual(prior[-1][0], float(total / W), delta=1e-10)

    def test_mismatched_inputs_fail_closed(self):
        changes = [
            ('endgame_choice', 'positions', 11451, lambda r: True, 'denominator'),
            ('endgame_choice', 'winning_n', 6830, lambda r: True, 'denominator'),
            ('endgame_choice', 'choice_n', 6832, lambda r: True, 'denominator'),
            ('endgame_choice', 'rightmost_correct_n', 5074, lambda r: True, 'hits mismatch'),
            ('endgame_choice', 'extra_right_choice_correct_n', 343, lambda r: True, 'hits mismatch'),
            ('endgame_choice', 'finish_safe_extra_own_choice_correct_n', 344, lambda r: True, 'hits mismatch'),
            ('heuristics', 'correct_n', 5074, lambda r: r['rule'] == 'rightmost', 'hits mismatch'),
            ('random_baseline', 'winning_n', 6830, lambda r: True, 'denominator'),
            ('random_baseline', 'expected_accuracy_given_win', '0.1', lambda r: True, 'random'),
            ('endgame_choice', 'n', 5, lambda r: True, 'layers mismatch'),
        ]
        for name, column, value, choose, error in changes:
            with self.subTest(name=name, column=column), tempfile.TemporaryDirectory() as td:
                folder = Path(td) / 'inputs'
                shutil.copytree(FIXTURE, folder)
                alter(folder / 'analysis_full48' / (name + '.tsv'), column, value, choose)
                with self.assertRaisesRegex(ValueError, error):
                    build(folder, VERIFICATION)
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td) / 'inputs'
            shutil.copytree(FIXTURE, folder)
            (folder / 'analysis_full48/endgame_choice.tsv').unlink()
            with self.assertRaises(FileNotFoundError):
                build(folder, VERIFICATION)

    def test_published_payload_is_additive_and_matches_supplied_counts(self):
        path = ROOT / 'site/content/research.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        data.pop('reach_choice')
        for key in ('reach_rules','endgame','patterns'):
            self.assertNotIn(key,data)  # R22 removes the rules section's payload.
        choice = data.pop('endgame_choice')
        # Hash of the R14 keys retained in R22 (same canonical JSON as make_research).
        prior = (json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n').encode('utf-8')
        self.assertEqual(hashlib.sha256(prior).hexdigest(), '52693e4549edf83f4195fc4896d0988ee2f29b51b1e302bc41ee66f8029e0790')
        self.assertLessEqual(path.stat().st_size, LIMIT)
        expected = [(2, 21, 0, [0,0,0]), (3, 147, 12, [0,0,0]),
                    (4, 655, 105, [7,7,7]), (5, 2308, 568, [63,64,64]),
                    (6, 6831, 2094, [338,344,345]), (7, 17896, 6294, [1251,1252,1260]),
                    (8, 42788, 16865, [4138,4202,4216])]
        self.assertEqual([(r['n'], r['winning_n'], r['choice_n'], r['correct_n']) for r in choice['rows']], expected)
        by_n = {r[0]: r for r in data['accuracy']['endgame_all']}
        for r in choice['rows']:
            a = by_n[r['n']]
            C, W = r['choice_n'], r['winning_n']
            self.assertEqual((r['positions'], W), (a[2], a[3]))
            for i, rule in enumerate(choice['rules']):
                self.assertEqual(r['correct_n'][i], a[4 + data['heuristic_rules'].index(rule)][0] - (W - C))
            if not C:
                self.assertEqual(r['rates'], [None, None, None])
                self.assertIsNone(r['random_expected'])
            else:
                self.assertEqual(r['rates'], [h / C for h in r['correct_n']])
                self.assertAlmostEqual(r['random_expected'], (a[-1][0] * W - (W - C)) / C, delta=1e-12)
                self.assertTrue(all(v < r['random_expected'] for v in r['rates']))


if __name__ == '__main__':
    unittest.main()
