#!/usr/bin/env python3
"""Build the small, rule-specific supplemental census (2..8 stones).

Read only small solver blocks; never read or change the full48 analysis TSVs.
Usage: python3 endgame_choice.py /path/to/small_table > endgame_choice.tsv
"""
import csv
import hashlib
import sys
import zlib
from functools import lru_cache
from itertools import combinations
from pathlib import Path

MAX_STONES = 8
RULES = ('rightmost', 'extra_right', 'finish_safe_extra_own')
FIELDS = ('n', 'positions', 'winning_n', *(r + '_correct_n' for r in RULES),
          'choice_n', *(r + '_choice_correct_n' for r in RULES))


@lru_cache(None)
def rows_of(total):
    # Stars and bars in the lexicographic order of docs/format.md.
    return tuple(tuple(y - x - 1 for x, y in zip((-1, *bars), (*bars, total + 5)))
                 for bars in combinations(range(total + 5), 5))


class SmallTable:
    def __init__(self, root):
        self.ranks = [{row: i for i, row in enumerate(rows_of(n))}
                      for n in range(MAX_STONES + 1)]
        self.blocks = {}
        with (root / 'manifest.tsv').open() as f:
            for r in csv.DictReader(f, delimiter='\t'):
                n, A, B = map(int, (r['n'], r['A'], r['B']))
                if n > MAX_STONES:
                    continue
                file = root / 'blocks' / f'n{n:02d}' / f'A{A:02d}_B{B:02d}.bits'
                zipped = file.with_suffix('.bits.z')
                data = zlib.decompress(zipped.read_bytes()) if zipped.is_file() else file.read_bytes()
                if (len(data) != int(r['bytes']) or
                        hashlib.sha256(data).hexdigest() != r['sha256']):
                    raise ValueError(f'小表の長さまたはSHA-256が不一致: {file}')
                self.blocks[A, B] = data
        if set(self.blocks) != {(A, n-A) for n in range(MAX_STONES+1) for A in range(n+1)}:
            raise ValueError('0〜8石の全区画が必要')

    def value(self, a, b):
        A, B = sum(a), sum(b)
        idx = self.ranks[A][a] * len(self.ranks[B]) + self.ranks[B][b]
        return bool(self.blocks[A, B][idx // 8] & (1 << (idx % 8)))


def sow(a, b, i):
    # Bulk distribution, independently of the one-stone-at-a-time test oracle.
    ring = list(a) + [0] + list(b) + [0]
    q, r = divmod(ring[i], 14)
    ring[i] = 0
    ring = [v + q + ((j - i - 1) % 14 < r) for j, v in enumerate(ring)]
    return tuple(ring[:6]), tuple(ring[7:13]), (i + a[i]) % 14 in (6, 13)


@lru_cache(None)
def can_finish(a):
    if not any(a):
        return True
    for i, k in enumerate(a):
        if k:
            x, _, same = sow(a, (0,) * 6, i)
            if not any(x) or (same and can_finish(x)):
                return True
    return False


def goal_holes(a):
    # Includes a move ending the game (the analysis_r1 convention).
    return sum(k > 0 and (i + k) % 7 == 6 for i, k in enumerate(a))


def evaluate(table, a, b):
    legal = tuple(i for i, k in enumerate(a) if k)
    winning, score, extra = [], {}, {}
    for i in legal:
        x, y, same = sow(a, b, i)
        if (table.value(x, y) if same else not table.value(y, x)):
            winning.append(i)
        now = not any(x)
        finish = now or (same and can_finish(x))
        unsafe = not now and not same and can_finish(y)
        reply = goal_holes(y) if not now and not same else 0
        score[i] = (finish, not unsafe, same, -sum(x), -reply, i)
        extra[i] = (same, i)
    picks = (max(legal), max(legal, key=extra.get), max(legal, key=score.get))
    return legal, tuple(winning), picks


def census(table):
    for n in range(2, MAX_STONES + 1):
        positions = wins = choice = 0
        hits, choice_hits = [0]*len(RULES), [0]*len(RULES)
        for A in range(1, n):
            for a in rows_of(A):
                for b in rows_of(n-A):
                    legal, winning, picks = evaluate(table, a, b)
                    positions += 1
                    if not winning:
                        continue
                    wins += 1
                    needed = len(winning) < len(legal)
                    choice += needed
                    for j, pick in enumerate(picks):
                        hit = pick in winning
                        hits[j] += hit
                        choice_hits[j] += needed and hit
        yield dict(zip(FIELDS, (n, positions, wins, *hits, choice, *choice_hits)))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, delimiter='\t', lineterminator='\n')
    writer.writeheader()
    writer.writerows(census(SmallTable(Path(sys.argv[1]))))
