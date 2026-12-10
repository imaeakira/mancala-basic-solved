"""解析済み TSV から、子ども用の通信不要の序盤教材を生成する。
勝敗を再計算する道具ではない。全枝・手番・盤・勝敗の伝播と他の原票を照合する。
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from model import validate, terminal, moves, action_value
from kids_display_numbers import opening_numbers

SOURCES = ('opening_root.tsv', 'first_turn.tsv', 'opening_tree.tsv', 'opening_strategy.tsv')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rows(directory, name):
    with (directory / name).open('r', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def holes(text):
    result = [] if text == '-' else [int(x) for x in text.split(',')]
    require(result == sorted(set(result)) and all(1 <= x <= 6 for x in result), f'bad holes: {text}')
    return result


def board_of(row):
    a, b = ([int(x) for x in row[key].split(',')] for key in ('A_row', 'B_row'))
    require(len(a) == len(b) == 6, 'bad row length')
    return validate(a+b)


def path_of(row):
    p = '' if row['path'] == 'root' else row['path']
    require(all(x in '123456' for x in p), f'bad path: {p}')
    return p


def convert(directory):
    directory = Path(directory)
    tree = {}
    canonical = {}
    for r in rows(directory, 'opening_tree.tsv'):
        p, b = path_of(r), board_of(r)
        seat, win, wins = int(r['seat']), int(r['seat_win']), holes(r['winning_moves'])
        legal = [h+1 for h, *_ in moves(b)]
        t = terminal(b)
        require(p not in tree and int(r['depth']) == len(p), f'duplicate/depth {p}')
        require(seat in (1, 2) and win in (0, 1) and sum(b) == int(r['n']), f'seat/value/n {p}')
        require(legal == holes(r['legal_moves']) and set(wins) <= set(legal) and int(r['winning_count']) == len(wins), f'legal/winning list {p}')
        require(win == (int(bool(wins)) if t is None else t), f'outcome {p}')
        sig = (win, tuple(wins))
        require(canonical.setdefault(b, sig) == sig, f'conflicting same board {p}')
        tree[p] = dict(board=list(b), seat=seat, win=win, wins=wins, boundary=r['boundary'])
    require('' in tree, 'missing root')
    depth = max(map(len, tree))
    root = tree['']
    initial = root['board'][0]
    require(1 <= initial <= 4 and root['board'] == [initial]*12 and root['seat'] == 1, 'bad root')
    require(1 <= depth <= 7, 'bad depth')
    for p, node in tree.items():
        b = tuple(node['board'])
        ms = list(moves(b))
        t = terminal(b)
        if p:
            require(p[:-1] in tree, f'orphan {p}')
        expected = 'terminal' if t is not None else 'depth_limit' if len(p) == depth else 'expanded'
        require(node['boundary'] == expected, f'boundary {p}: {node["boundary"]}')
        children = {q: tree[q] for h in range(1, 7) if (q := p+str(h)) in tree}
        require(set(children) == ({p+str(h+1) for h, *_ in ms} if expected == 'expanded' else set()), f'children {p}')
        for h, child, same, _, _ in ms:
            q = p+str(h+1)
            if q not in children:
                continue
            c = children[q]
            require(c['board'] == list(child) and c['seat'] == (node['seat'] if same else 3-node['seat']), f'transition {q}')
            require(action_value(c['win'], same) == int(h+1 in node['wins']), f'edge value {q}')
    first = {}
    for r in rows(directory, 'first_turn.tsv'):
        p = path_of(r)
        require(p and p in tree and p not in first, f'first turn path {p}')
        node = tree[p]
        require(all(tree[p[:i]]['seat'] == 1 and tree[p[:i]]['boundary'] == 'expanded' for i in range(len(p))), f'not first turn {p}')
        status = 'continued' if node['seat'] == 1 and terminal(node['board']) is None else 'completed'
        first_win = node['win'] if node['seat'] == 1 else 1-node['win']
        require(r['status'] == status and int(r['seat_after']) == node['seat'] and list(board_of(r)) == node['board'], f'first turn transition {p}')
        require(int(r['first_player_win_if_optimal_after']) == first_win and holes(r['winning_next_moves_for_seat_after']) == node['wins'], f'first turn values {p}')
        first[p] = dict(path=p, firstWin=first_win, status=status)
    expected = {p for p in tree if p and all(tree[p[:i]]['seat'] == 1 for i in range(len(p))) }
    require(set(first) == expected and all(tree[p]['boundary'] != 'depth_limit' or first[p]['status'] == 'completed' for p in expected), 'first turn incomplete')
    completed = [first[p] for p in sorted(first) if first[p]['status'] == 'completed']
    rr = rows(directory, 'opening_root.tsv')
    require(len(rr) == 1, 'root rows')
    r = rr[0]
    require(int(r['first_player_win']) == root['win'] and int(r['winner_seat']) == (1 if root['win'] else 2) and holes(r['legal_moves']) == [h+1 for h, *_ in moves(root['board'])] and holes(r['winning_moves']) == root['wins'] and int(r['first_turn_complete_paths']) == len(completed), 'root summary mismatch')
    strategy = {}
    for r in rows(directory, 'opening_strategy.tsv'):
        p = path_of(r)
        require(p in tree and p not in strategy and int(r['depth']) == len(p), f'strategy path {p}')
        node = tree[p]
        require(list(board_of(r)) == node['board'] and int(r['seat']) == node['seat'] and int(r['seat_win']) == node['win'] and holes(r['winning_moves']) == node['wins'] and int(r['winning_count']) == len(node['wins']) and int(r['n']) == sum(node['board']) and holes(r['legal_moves']) == [h+1 for h, *_ in moves(node['board'])] and r['boundary'] == node['boundary'], f'strategy mismatch {p}')
        m = None if r['strategy_move'] == '-' else int(r['strategy_move'])
        require(m == (max(node['wins']) if node['wins'] else None), f'strategy move {p}')
        strategy[p] = m
    require('' in strategy, 'strategy missing root')
    for p, m in strategy.items():
        require(not p or p[:-1] in strategy, f'strategy orphan {p}')
        actual = {p+str(h) for h in range(1, 7) if p+str(h) in strategy}
        want = set()
        if tree[p]['boundary'] == 'expanded':
            want = {p+str(m)} if m is not None else {p+str(h+1) for h, *_ in moves(tree[p]['board'])}
        require(actual == want, f'strategy children {p}')
    return dict(version=1, initial=initial, depth=depth, firstTurns=[dict(x, displayPath=[int(h) for h in x['path']]) for x in completed], nodes=opening_numbers({p:{k:v for k,v in tree[p].items() if k != 'boundary'} for p in sorted(tree)}), sourceSha256={name:hashlib.sha256((directory/name).read_bytes()).hexdigest() for name in SOURCES})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    data = convert(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes((json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n').encode('utf-8'))
    print(f"{len(data['nodes'])} nodes, {len(data['firstTurns'])} first turns, depth {data['depth']}, {args.output.stat().st_size} bytes")


if __name__ == '__main__':
    main()
