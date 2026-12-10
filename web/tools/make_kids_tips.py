"""48石分析の原票から、勝ち手を収録した短い練習を再現する。"""
import argparse
import json
from pathlib import Path
from make_kids_opening import convert, rows, holes, board_of, require
from model import moves, sow, terminal
from kids_display_numbers import tip_numbers

# Fixed selection, not an arbitrary statistical rule. Each walk example is
# from a simulated game starting at the real 48-stone initial position.
WALK = {
    'trap': [('extra_right', 4, 82), ('extra_right', 7, 1737), ('extra_right', 5, 481), ('extra_right', 9, 1459), ('extra_right', 11, 297), ('extra_right', 13, 4979), ('extra_right', 14, 561), ('extra_right', 16, 186)],
    'guard': [('leftmost', 6, 148), ('leftmost', 11, 4027), ('leftmost', 8, 411), ('leftmost', 8, 1919), ('leftmost', 9, 446), ('leftmost', 9, 3456), ('leftmost', 10, 2398), ('leftmost', 12, 54)],
    'goals': [('most_goals', 8, 1321), ('most_goals', 15, 2159), ('most_goals', 3, 33), ('most_goals', 4, 303), ('most_goals', 5, 92), ('most_goals', 6, 372), ('most_goals', 10, 381), ('most_goals', 12, 276)],
}


def finish(board):
    return any(terminal(child) is not None or same and finish(child)
               for _, child, same, _, _ in moves(board))


def make(directory):
    directory = Path(directory)
    opening = convert(directory)
    require(opening['initial'] == 4, 'not 48 stones')
    nodes = opening['nodes']
    result = {}
    for key, paths in [('start4', ['', '3', '353', '354', '355', '363', '364', '365']), ('reply4', ['34', '6', '1', '2', '31', '32', '4', '5'])]:
        items = []
        for path in paths:
            node = nodes[path]
            require(node['win'] == 1 and node['wins'], 'opening not winning')
            b, seat, g = (4,)*12, 1, [0, 0]
            for c in path:
                b, same, _, delta = sow(b, int(c)-1)
                g[seat-1] += delta[0]
                g[2-seat] += delta[1]
                if not same:
                    seat = 3-seat
            require(list(b) == node['board'] and seat == node['seat'], 'opening path mismatch')
            items.append(dict(board=list(b), goals=[g[seat-1], g[2-seat]], wins=[h-1 for h in node['wins']], source='opening_tree.tsv', path=path))
        result[key] = items
    raw = rows(directory, 'mistakes.tsv')
    for key, specs in WALK.items():
        items = []
        for rule, n, game in specs:
            found = [r for r in raw if (r['source'], r['rule'], int(r['n']), r['game']) == ('walk_mixed', rule, n, str(game))]
            require(len(found) == 1, f'missing or duplicate walk sample: {rule}/{n}/{game}')
            r = found[0]
            b, wins, bad = board_of(r), holes(r['winning_moves']), int(r['chosen_losing_move'])
            legal = [h+1 for h, *_ in moves(b)]
            require(sum(b) == n and legal == holes(r['legal_moves']) and bool(wins) and set(wins) <= set(legal) and bad in legal and bad not in wins, 'invalid sample')
            m = sow(b, bad-1)
            if key == 'trap':
                require(m[1] and terminal(m[0]) is None and bad in holes(r['extra_moves']), 'not a bonus trap')
            if key == 'guard':
                require(not m[1] and terminal(m[0]) is None and finish(m[0]) and bad in holes(r['unsafe_pass_moves']), 'not an unsafe pass')
            if key == 'goals':
                require(sum(m[3]) == max(sum(x[4]) for x in moves(b)), 'not max goals')
            items.append(dict(board=list(b), goals=[0,0], wins=[h-1 for h in wins], bad=bad-1, source='mistakes.tsv', sample='walk_mixed', rule=rule, n=n, game=game))
        result[key] = items
    for key, items in result.items():
        require(len(items) == 8 and len({tuple(q['board']) for q in items}) == 8, f'duplicate or incomplete card: {key}')
    return {'version': 1, 'initial': 4, 'cards': {key: [tip_numbers(q, nodes) for q in items] for key, items in result.items()}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    data = make(args.source)
    args.output.write_bytes((json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':'))+'\n').encode('utf-8'))


if __name__ == '__main__':
    main()
