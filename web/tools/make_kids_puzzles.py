"""Select 40 questions per level from supplied solved examples; verify each using the bundled table.
Preserve existing IDs so previous quiz badges never refer to a different question.
"""
import argparse
import json
from pathlib import Path
from webdata import Reader
from model import validate


def difficulty(board):
    n = sum(board)
    if n <= 6:
        return 1
    if n <= 12:
        return 2
    if n <= 20:
        return 3
    raise ValueError('outside bundled table')


def make(source, legacy, data):
    reader = Reader(data)
    old = json.loads(Path(legacy).read_text(encoding='utf-8'))['puzzles']
    supplied = json.loads(Path(source).read_text(encoding='utf-8'))['puzzles']
    result, seen, ids = [], set(), set()
    counts = {1: 0, 2: 0, 3: 0}

    def add(q, id_, original=False):
        board = validate(q['board'])
        if sum(board) > 20:
            return
        level = difficulty(board)
        if tuple(board) in seen or counts[level] >= 40:
            if original:
                raise ValueError('duplicate legacy puzzle')
            return
        actions = reader.actions(board)
        wins = [a['hole'] for a in actions if a['value'] == 1]
        if not wins or not any(a['value'] == 0 for a in actions) or any(a['value'] is None for a in actions):
            raise ValueError(f'not a fully verified winning-choice puzzle: {id_}')
        if not original and (q.get('winning') != wins or q.get('actions') != actions):
            raise ValueError(f'analysis mismatch: {id_}')
        if id_ in ids:
            raise ValueError('duplicate id')
        result.append(dict(id=id_, board=list(board), level=level, winning=wins, displayWins=wins))
        seen.add(tuple(board)); ids.add(id_); counts[level] += 1

    for q in old:
        add(q, q['id'], True)
    for q in supplied:
        add(q, 'R17-'+q['id'])
    if counts != {1: 40, 2: 40, 3: 40}:
        raise ValueError(f'insufficient puzzles: {counts}')
    return dict(version=1, puzzles=result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('legacy', type=Path)
    p.add_argument('data', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    obj = make(args.source, args.legacy, args.data)
    args.output.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'))+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
