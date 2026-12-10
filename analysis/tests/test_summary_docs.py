#!/usr/bin/env python3
"""Regression for the documentation-only update and the small choice census."""
import csv
import itertools
import os
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

# Windows では標準の文字コードが cp932 なので、要約（日本語）の読み書きと子の処理の出力が UTF-8 にならない。
# UTF-8 の形で自分を開き直す（環境変数で子の処理にも渡る）。Linux では何もしない（12/10・受け取りの時に足した）。
if not sys.flags.utf8_mode:
    os.environ['PYTHONUTF8'] = '1'
    raise SystemExit(subprocess.call([sys.executable, '-X', 'utf8', *sys.argv]))

import test_analysis as oracle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import endgame_choice as ec
import summarize as sm


def run(*args):
    p = subprocess.run([str(x) for x in args], cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0, (args, p.stdout, p.stderr)
    return p.stdout


def tables(text):
    groups = []
    for line in text.splitlines():
        if line.startswith('|'):
            cells = tuple(v.strip() for v in line.strip('|').split('|'))
            if not groups or not active:
                groups.append([])
            groups[-1].append(cells)
            active = True
        else:
            active = False
    return groups


def check_summary(name):
    out = ROOT / 'evidence' / name
    old = (ROOT / 'tests/fixtures/summary_docs' / f'{name}.md').read_text()
    new = run(sys.executable, ROOT / 'summarize.py', out)
    assert new == (out / 'summary.md').read_text()
    before, after = tables(old), tables(new)
    assert len(before) == len(after)
    cells = rows = 0
    for old_table, new_table in zip(before, after):
        assert len(old_table) == len(new_table)
        cols = len(old_table[0])
        header = tuple('安全複合が選んだ負け手' if h == '目安の誤答' else h for h in old_table[0])
        assert new_table[0][:cols] == header
        assert len(new_table[0]) == cols + int(old_table[0][0] == '石数' and '右端' in old_table[0])
        for old_row, new_row in zip(old_table[2:], new_table[2:]):
            assert new_row[:cols] == old_row, (name, old_row, new_row)
            assert len(new_row) == len(new_table[0])
            rows += 1
            cells += cols
    for line in old.splitlines():
        if line.startswith(('乱数種 ', '表目録 SHA-256:', '表による最善手同士の勝者:', '- walk_')):
            assert line in new.splitlines(), line
    assert '連続優先（`extra_right`）' in new
    assert '勝って終わる手も含む' in new and '`extra_moves`' in new
    assert '合法手が1つ' in new and '全8種類' in new and '安全複合が選んだ負け手' in new
    assert '両陣の合計8石以下・自陣1〜3石・相手陣1石以上' in new
    assert '0/12・0/12・0/12' in new and '0/0・0/0・0/0' in new
    assert '未集計' in new
    for source, description in sm.POPULATIONS.items():
        assert f'### {source}\n\n{description}\n\n|' in new
    print(f'PASS {name}: {len(before)} tables, {rows} original rows, {cells} original data cells unchanged; regenerated summary byte-identical', flush=True)


def check_endgame_scope(limit):
    # Reproduce the shape of a real R1 result with the requested endgame limit.
    # Other populations are copied verbatim; the analysis executable is not rerun.
    source = ROOT / 'evidence/small_result'
    with tempfile.TemporaryDirectory(prefix='summary_scope_') as d:
        d = Path(d)
        (d/'COMPLETE').write_bytes((source/'COMPLETE').read_bytes())
        for name in ('run', 'opening_root', 'first_turn', 'sample_stats', 'heuristics',
                     'random_baseline', 'trap_stats', 'seat_stats', 'endgame_rules',
                     'endgame_patterns', 'mistakes'):
            with (source/f'{name}.tsv').open() as f:
                reader = csv.DictReader(f, delimiter='\t')
                rows = list(reader)
                fields = reader.fieldnames
            if name == 'run':
                for r in rows:
                    if r['key'] == 'endgame':
                        r['value'] = str(limit)
            elif name in ('endgame_rules', 'endgame_patterns'):
                rows = [r for r in rows if int(r['n']) <= limit]
            elif name in ('sample_stats', 'heuristics', 'random_baseline', 'trap_stats', 'mistakes'):
                rows = [r for r in rows if r['source'] != 'endgame_all' or int(r['n']) <= limit]
            with (d/f'{name}.tsv').open('w') as f:
                writer = csv.DictWriter(f, fields, delimiter='\t', lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
        text = run(sys.executable, ROOT/'summarize.py', d)
        assert f'両陣の合計{limit}石以下・自陣1〜3石・相手陣1石以上' in text
        if not limit:
            assert '`endgame_patterns.tsv`：該当なし' in text
            assert '### endgame_all' not in text
            assert '`endgame_patterns.tsv` には' not in text
        else:
            assert '`endgame_patterns.tsv` には' in text
            assert '### endgame_all' in text
            assert '`endgame_patterns.tsv`：該当なし' not in text
        print(f'PASS endgame={limit}: saved-TSV-shaped fixture, correct scope and empty/nonempty wording', flush=True)


def check_bounds():
    # Enumerate all possible small joint tables and safe-combo hit/miss flags.
    # A miss is only possible on a mixed (W<L) position.
    choices = [(w, l, hit) for l in range(1, 4) for w in range(1, l+1)
               for hit in ((True,) if w == l else (False, True))]
    outcomes = defaultdict(set)
    for size in range(5):
        for sample in itertools.combinations_with_replacement(choices, size):
            w = tuple(sum(x[0] == i for x in sample) for i in range(1, 4))
            l = tuple(sum(x[1] == i for x in sample) for i in range(1, 4))
            wc = tuple(sum(x[0] == i and x[2] for x in sample) for i in range(1, 4))
            lc = tuple(sum(x[1] == i and x[2] for x in sample) for i in range(1, 4))
            equal = sum(x[0] == x[1] for x in sample)
            outcomes[w,l,wc,lc].add(equal)
    for (w,l,wc,lc), actual in outcomes.items():
        a,b = sm.all_win_bounds(w,l)
        c,d = sm.all_win_bounds(wc,lc)
        lo,hi = max(a,c),min(b,d)
        assert all(lo <= x <= hi for x in actual)
        if lo == hi:
            assert actual == {lo}
    print(f'PASS {len(outcomes)} marginal-histogram cases: only uniquely bounded all-winning counts used', flush=True)


def check_review_tsv():
    p = ROOT/'evidence/full48'
    h = {(r['source'], int(r['n']), r['rule']):r for r in oracle.rows(p/'heuristics.tsv')}
    ss = {(r['source'], int(r['n'])):r for r in oracle.rows(p/'sample_stats.tsv')}
    rb = {(r['source'], int(r['n'])):r for r in oracle.rows(p/'random_baseline.tsv')}
    ts = {(r['source'], int(r['n']), r['feature'], int(r['feature_value'])):r for r in oracle.rows(p/'trap_stats.tsv')}
    def hit(s,n,rule):
        r = h[s,n,rule]
        return int(r['correct_n']), int(r['winning_n'])
    for n, expected in [(4,(557,655)),(8,(30092,42788))]:
        assert hit('endgame_all',n,'avoid_reply_extra') == expected
    for rule in ec.RULES:
        assert hit('endgame_all',3,rule) == (135,147)
        assert hit('endgame_all',2,rule) == (21,21)
    assert ts['endgame_all',2,'legal_moves',1]['winning_n'] == '21'
    assert ts['endgame_all',3,'legal_moves',1]['winning_n'] == '106'
    assert ts['endgame_all',3,'legal_moves',2]['winning_n'] == '41'
    assert ts['endgame_all',3,'winning_moves',2]['winning_n'] == '29'
    assert ts['endgame_all',3,'legal_moves',2]['combo_errors'] == '12'
    assert hit('reach_uniform',48,ec.RULES[-1]) == (5,12)
    assert ss['reach_uniform',48]['mode'] == 'census'
    assert ss['reach_uniform',48]['sample_n'] == ss['reach_uniform',48]['population_nonterminal'] == '12'
    assert hit('walk_mixed',48,ec.RULES[-1]) == (4994,5000)
    assert ss['walk_mixed',48]['sample_n'] == '5000'
    assert ss['reach_uniform',43]['winning_n'] == '5501'
    assert ss['reach_uniform',43]['sample_n'] == '10000'
    assert ss['reach_uniform',43]['population_nonterminal'] == '192894200'
    for rule, expected in [('rightmost',(29,204)),('extra_right',(69,204)),
                           ('finish_safe_extra_own',(76,204)),('leftmost',(133,204))]:
        assert hit('reach_uniform',47,rule) == expected
    assert sm.pct(rb['reach_uniform',47]['expected_accuracy_given_win']) == '57.8%'
    print('PASS review examples: original 4/8-stone avoid counts, 2/3-stone counts, 43/47/48-stone statistics verified from saved TSVs', flush=True)


def actual_reply_pick(a,b):
    # Counterfactual only for checking the review; NOT used by the summary.
    def score(i):
        x,y,same,_ = oracle.sow(a,b,i)
        replies = 0
        if any(x) and not same:
            for j in oracle.legal(y,x):
                y2,_,again,_ = oracle.sow(y,x,j)
                replies += again and any(y2)
        return -replies, i
    return max(oracle.legal(a,b),key=score)


def check_small_table():
    run('make','-C','test_solver','all')
    with tempfile.TemporaryDirectory(prefix='summary_small8_') as d:
        table_path = Path(d)/'table'
        run(ROOT/'test_solver/mancala','solve','--out',table_path,'--max-stones',8,'--threads',4,'--zlib-level',6)
        output = run(sys.executable, ROOT/'endgame_choice.py', table_path)
        assert output == (ROOT/'endgame_choice.tsv').read_text()
        table = ec.SmallTable(table_path)
        total = 0
        for n in range(9):
            for A in range(n+1):
                assert ec.rows_of(A) == tuple(oracle.comps(A))
                for a in oracle.comps(A):
                    for b in oracle.comps(n-A):
                        assert table.value(a,b) == oracle.brute(a,b), (a,b)
                        total += 1
        census = defaultdict(Counter)
        review = defaultdict(Counter)
        for n in range(2,9):
            for A in range(1,n):
                for a in oracle.comps(A):
                    for b in oracle.comps(n-A):
                        legal = oracle.legal(a,b)
                        wins = tuple(i for i in legal if (lambda x,y,s: oracle.brute(x,y)==s)(*oracle.nxt(a,b,i)))
                        picks = oracle.features(a,b)[0]
                        chosen = (picks[0],picks[2],picks[7])
                        assert ec.evaluate(table,a,b) == (legal,wins,chosen), (a,b)
                        r = census[n]; r['positions'] += 1
                        if not wins:
                            continue
                        r['winning_n'] += 1
                        needed = len(wins)<len(legal)
                        r['choice_n'] += needed
                        for rule, pick in zip(ec.RULES,chosen):
                            r[rule+'_correct_n'] += pick in wins
                            r[rule+'_choice_correct_n'] += needed and pick in wins
                        if n in (4,8):
                            review[n]['old'] += picks[5] in wins
                            review[n]['actual_only'] += actual_reply_pick(a,b) in wins
        for r in oracle.rows(ROOT/'endgame_choice.tsv'):
            n = int(r['n'])
            assert all(int(r[k]) == census[n][k] for k in ec.FIELDS if k != 'n'),r
        assert review[4] == {'old':557,'actual_only':553}
        assert review[8] == {'old':30092,'actual_only':29829}
        a,b = (0,0,0,0,1,2),(0,0,0,0,0,1)
        assert ec.evaluate(table,a,b)[1] == (5,)
        assert oracle.features(a,b)[0][5] == 5
        assert actual_reply_pick(a,b) == 4
        # Check that the entire set of current small-block manifest entries
        # matches the saved R1 small-table manifest (0..8 only).
        original = [r for r in oracle.rows(ROOT/'evidence/small_table_manifest.tsv') if int(r['n'])<=8]
        assert original == oracle.rows(table_path/'manifest.tsv')
        print(f'PASS independently generated 0..8-stone table: {total} values vs one-stone-at-a-time minimax; {sum(r["positions"] for r in census.values())} nonterminal positions, all winning moves and 3 rule choices; supplemental census exact', flush=True)
        print('PASS review counterfactual (local oracle only, not stored TSV): board winner 6, avoid picks 6 -> 5; 4 stones 557 -> 553 / 655; 8 stones 30092 -> 29829 / 42788', flush=True)


if __name__ == '__main__':
    for name in ('full48','small_result'):
        check_summary(name)
    check_endgame_scope(0)
    check_endgame_scope(4)
    check_bounds()
    check_review_tsv()
    check_small_table()
    print('ALL DOCS R1 TESTS PASS', flush=True)
