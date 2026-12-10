"""Hugging Face の Dataset Viewer 用の小さな表（CSV）を、公開用の表から作る。

summary.csv … 盤上の石の数と両陣の石の分かれ方ごとの、収録した局面の数と手番の人の勝ちの数（目録から）。
              収録した局面が無い分かれ方（初期盤面から到達できない 43〜48石の分かれ方）は載せない。
opening.csv … 初期盤面から、すべての指し方で --depth 回の種まきまで進めた各局面（指し方の列ごとに1行）と、
              勝敗・勝てる手（公開用の表を引く）。各局面で「勝てる手が1つ以上ある ⇔ 手番の人の勝ち」を確かめる。

使い方: python -E -s make_viewer_tables.py <公開用の表のフォルダ（v2/ か v1/ を含む）> <出力のフォルダ> [--depth 5]
"""
import argparse
import csv
from pathlib import Path

from model import INITIAL, moves, action_value, terminal
from webdata import Reader

SUMMARY_COLUMNS = ['stones_on_board', 'mover_side_stones', 'opponent_side_stones', 'positions', 'mover_wins',
                   'mover_win_rate', 'coverage']
OPENING_COLUMNS = ['moves', 'ply', 'player_to_move', 'mover_pits', 'opponent_pits', 'stones_on_board',
                   'result', 'winning_moves']


def summary_rows(reader):
    rows = []
    for (A, B), b in sorted(reader.blocks.items(), key=lambda x: (x[0][0] + x[0][1], x[0][0])):
        n, count = A + B, b.get('count', b['positions'])
        wins = b.get('published_wins', b['wins'])
        if not count:
            continue
        rows.append(dict(stones_on_board=n, mover_side_stones=A, opponent_side_stones=B, positions=count, mover_wins=wins,
                         mover_win_rate=f'{wins / count:.4f}',
                         coverage='reachable from the initial position' if b.get('kind') == 'sparse' else 'all arrangements'))
    return rows


def opening_rows(reader, depth):
    rows = []

    def visit(p, path, mover):
        v = reader.value(p)
        if v is None:
            raise ValueError(f'value missing for {path}')
        wins, children = [], []
        for h, q, same, _, _ in moves(p):
            a = action_value(reader.value(q), same)
            if a is None:
                raise ValueError(f'child value missing for {path} {h + 1}')
            if a == 1:
                wins.append(h + 1)
            children.append((h, q, same))
        if terminal(p) is None and bool(wins) != (v == 1):
            raise ValueError(f'inconsistent value at {path}')
        winner = mover if v == 1 else ('second' if mover == 'first' else 'first')
        rows.append(dict(moves=' '.join(map(str, path)) or 'start', ply=len(path), player_to_move=mover,
                         mover_pits=' '.join(map(str, p[:6])), opponent_pits=' '.join(map(str, p[6:])),
                         stones_on_board=sum(p), result=f'{winner} player wins', winning_moves=' '.join(map(str, wins))))
        if len(path) < depth:
            for h, q, same in children:
                visit(q, path + [h + 1], mover if same else ('second' if mover == 'first' else 'first'))

    visit(tuple(INITIAL), [], 'first')
    return rows


def write_csv(path, columns, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=columns, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('data', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--depth', type=int, default=5)
    a = ap.parse_args()
    if not 0 <= a.depth <= 8:
        ap.error('depth 0..8')
    reader = Reader(a.data)
    a.out.mkdir(parents=True, exist_ok=True)
    s = summary_rows(reader)
    o = opening_rows(reader, a.depth)
    write_csv(a.out / 'summary.csv', SUMMARY_COLUMNS, s)
    write_csv(a.out / 'opening.csv', OPENING_COLUMNS, o)
    print(f'summary {len(s)} rows, opening {len(o)} rows (depth {a.depth}), root {o[0]["result"]}, '
          f'root winning moves {o[0]["winning_moves"]!r}')


if __name__ == '__main__':
    main()
