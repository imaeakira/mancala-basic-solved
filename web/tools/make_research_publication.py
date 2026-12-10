"""Build adult display counts from the published v2 table manifest.

Only count/published_wins describe the published reachable subset. The older
positions/wins fields describe all arrangements, and must not replace them.
"""
import argparse
import csv
import math
import hashlib
import json
from pathlib import Path


def build(manifest_path, layers_path=None):
    path = Path(manifest_path)
    raw = path.read_bytes()
    manifest = json.loads(raw)
    if manifest.get('version') != 2 or manifest.get('rules') != 'mancala-basic-48':
        raise ValueError('A mancala-basic-48 v2 manifest is required')
    dense_max = manifest['dense_max']
    layers = {}
    seen = set()
    for block in manifest['blocks']:
        n, own, other = (block[k] for k in ('n', 'A', 'B'))
        if own + other != n or min(own, other) < 0 or (n, own) in seen:
            raise ValueError('Invalid or duplicate block')
        seen.add((n, own))
        if n <= dense_max:
            continue
        if block['kind'] != 'sparse':
            raise ValueError('Reachable layers must use sparse blocks')
        count, wins = (block[k] for k in ('count', 'published_wins'))
        if any(type(v) is not int for v in (count, wins)) or not 0 <= wins <= count <= block['positions']:
            raise ValueError('Invalid published counts')
        layer = layers.setdefault(n, {'stones': n, 'positions': 0, 'wins': 0, 'terminal': 0, 'splits': []})
        layer['positions'] += count
        layer['wins'] += wins
        if own == 0 or other == 0:
            layer['terminal'] += count
        if count:
            layer['splits'].append([own, other, count, wins])
    for layer in layers.values():
        layer['splits'].sort()
    data = {
        'version': 1,
        'rules': 'mancala-basic-48',
        'manifest_sha256': hashlib.sha256(raw).hexdigest(),
        'dense_max': dense_max,
        'reachable': [layers[n] for n in sorted(layers, reverse=True)],
    }

    if layers_path is not None:
        data['reachable_all'] = build_layers(layers_path, data)
    return data


def build_layers(layers_path, publication):
    """Attach exact full-layer counts; keep sparse manifest counts unchanged."""
    raw = Path(layers_path).read_bytes()
    rows = {}
    for row in csv.DictReader(raw.decode('utf-8-sig').splitlines(), delimiter='\t'):
        n, count, terminal, wins = (int(row[k]) for k in ('n', 'count', 'terminal', 'mover_wins'))
        if not 0 <= n <= 48 or n in rows:
            raise ValueError('Invalid or duplicate reachable layer')
        arrangements = math.comb(n + 11, 11)
        if not 0 <= wins <= count <= arrangements or not 0 <= terminal <= count:
            raise ValueError('Invalid reachable layer counts')
        rows[n] = dict(stones=n, arrangements=arrangements, positions=count, wins=wins, terminal=terminal)
    if set(rows) != set(range(49)):
        raise ValueError('All 49 reachable layers are required')
    for high in publication['reachable']:
        if any(rows[high['stones']][k] != high[k] for k in ('positions', 'wins', 'terminal')):
            raise ValueError('Reachable counts disagree with published manifest')
    def totals(ns):
        return {k: sum(rows[n][k] for n in ns) for k in ('arrangements', 'positions', 'wins', 'terminal')}
    return dict(layers_sha256=hashlib.sha256(raw).hexdigest(),
                layers=[rows[n] for n in range(48, -1, -1)],
                total=totals(range(49)), dense=totals(range(publication['dense_max'] + 1)))


def encode(data):
    return (json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--layers', type=Path, default=Path(__file__).resolve().parents[1] / 'tests/fixtures/research_publication/reachable_layers.tsv', help='0–48 reachable layer TSV (default: bundled source)')
    args = parser.parse_args()
    data = encode(build(args.manifest, args.layers))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    print(f'{args.output}: {len(data)} bytes')


if __name__ == '__main__':
    main()
