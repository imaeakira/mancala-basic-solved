"""Validate the exact reachable-choice census and retain integer numerators.

Rows follow reach_choice_r2/TSV.md. A missing or inconsistent layer is fatal.
"""
import csv
import re

RULES = ('rightmost', 'leftmost', 'extra_right', 'fewest_own', 'most_goals',
         'avoid_reply_extra', 'finish_extra_own', 'finish_safe_extra_own')
PAIRS = [(l, w) for l in range(1, 7) for w in range(l + 1)]
COLUMNS = ['n', 'positions', 'winning_n', 'choice_n', 'all_win_n', 'all_lose_n',
           'random_win_units60', 'random_choice_units60'] + [
    f'{r}_{suffix}' for r in RULES for suffix in ('correct_n', 'choice_correct_n')
] + [f'hole{i}_{suffix}_n' for i in range(1, 7) for suffix in ('legal', 'win')] + [
    'extra_any_n', 'extra_win_n', 'extra_all_lose_n', 'extra_all_win_n',
    'no_rule_correct_n', 'all_rules_correct_n'
] + [f'l{l}_w{w}' for l, w in PAIRS]


def validate_row(r):
    def check(ok, what):
        if not ok:
            raise ValueError(f'reach_choice layer {r["n"]}: {what}')
    p, c, a, b = (r[k] for k in ('positions', 'choice_n', 'all_win_n', 'all_lose_n'))
    hist = {(l,w): r[f'l{l}_w{w}'] for l,w in PAIRS}
    mixed = {(l,w): v for (l,w),v in hist.items() if 0 < w < l}
    check(p == a + b + c and r['winning_n'] == a + c, 'partition')
    check(p == sum(hist.values()) and a == sum(hist[l,l] for l in range(1,7))
          and b == sum(hist[l,0] for l in range(1,7)) and c == sum(mixed.values()), 'histogram partition')
    check(r['random_choice_units60'] == sum(v*w*(60//l) for (l,w),v in mixed.items())
          and r['random_win_units60'] == 60*a + r['random_choice_units60'], 'random units')
    hits = [r[k+'_choice_correct_n'] for k in RULES]
    for k,h in zip(RULES,hits):
        check(0 <= h <= c and r[k+'_correct_n'] == a+h, k+' correct counts')
    legal = [r[f'hole{i}_legal_n'] for i in range(1,7)]
    won = [r[f'hole{i}_win_n'] for i in range(1,7)]
    check(all(0 <= w <= l <= c for l,w in zip(legal,won)) and sum(legal)==sum(l*v for (l,w),v in mixed.items())
          and sum(won)==sum(w*v for (l,w),v in mixed.items()), 'hole totals')
    any_, win, lose, all_ = (r[k] for k in ('extra_any_n','extra_win_n','extra_all_lose_n','extra_all_win_n'))
    check(any_ <= c and win+lose==any_ and all_<=win, 'extra partition')
    none, both = r['no_rule_correct_n'], r['all_rules_correct_n']
    check(none+both<=c and all(both<=h<=c-none for h in hits)
          and c-none<=sum(hits)<=7*(c-none-both)+8*both, 'rule overlap')
    check(r['n']>=2 or p==0, 'terminal-only layer')


def read_reach_choice(path, maximum=48):
    with path.open('r', encoding='utf-8', newline='') as f:
        reader = csv.reader(f, delimiter='\t')
        if next(reader, None) != COLUMNS:
            raise ValueError('reach_choice header mismatch')
        rows = []
        for i, fields in enumerate(reader):
            if len(fields)!=len(COLUMNS) or any(not re.fullmatch(r'[0-9]+', x) for x in fields):
                raise ValueError(f'reach_choice invalid integer/width at row {i}')
            row = list(map(int, fields))
            if row[0]!=i:
                raise ValueError('reach_choice layers must be ordered without gaps')
            validate_row(dict(zip(COLUMNS,row)))
            rows.append(row)
    if len(rows)!=maximum+1:
        raise ValueError('reach_choice layers incomplete')
    totals = [sum(row[i] for row in rows) for i in range(1,len(COLUMNS))]
    if any(x>=2**53 for x in totals):
        raise ValueError('reach_choice exceeds exact JavaScript integer range')
    # n is not additive. All the other columns are integer counts or units60.
    return dict(columns=COLUMNS, rows=rows, total=[None, *totals])
