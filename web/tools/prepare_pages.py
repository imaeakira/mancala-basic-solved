"""Build the Pages directory (no upload); a pinned HF commit is mandatory."""
import argparse
import json
import re
import shutil
from pathlib import Path

from model import INITIAL
from make_local_bundle import bundle_plan, file_sha256
from make_index_bundle import source_url, validate_bundle as validate_indexes

ROOT = Path(__file__).resolve().parents[1]
SITE_LIMIT = 1_000_000_000
FILE_LIMIT = 100_000_000


def _bundle(source):
    source = Path(source)
    receipt = json.loads((source / 'bundle.json').read_text(encoding='utf-8'))
    if receipt.get('version') != 1 or receipt.get('rules') != 'mancala-basic-48':
        raise ValueError('local bundle receipt format')
    if receipt.get('max_stones') != 48:
        raise ValueError('Pages bundles must cover sparse layers through 48 stones')
    plan = bundle_plan(source, dense_max=receipt['dense_max'],
                       sparse_min=receipt['sparse_min'], max_stones=48,
                       max_bytes=SITE_LIMIT)
    if (receipt.get('table_bytes') != plan['table_bytes'] or
            receipt.get('manifest_sha256') != file_sha256(source / 'v2/manifest.json') or
            [(x.get('path'), x.get('bytes')) for x in receipt.get('files', [])] !=
            [(x['path'], x['bytes']) for x in plan['files']]):
        raise ValueError('local bundle receipt does not match its manifest')
    for item in receipt['files']:
        path = source / 'v2' / item['path']
        if (not path.is_file() or path.stat().st_size != item['bytes'] or
                file_sha256(path) != item.get('sha256')):
            raise ValueError(f"local bundle bytes changed: {item['path']}")
    return receipt


def shipped_sparse_min(site=None, table_folder='data'):
    """Only advertise a contiguous, complete sparse suffix of shipped layers."""
    site = Path(site) if site is not None else ROOT / 'site'
    root = site / table_folder / 'v2'
    if not (root / 'manifest.json').is_file() and table_folder != 'data':
        return 49
    manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('version') != 2 or manifest.get('rules') != 'mancala-basic-48':
        raise ValueError('shipped local manifest format')
    blocks = manifest['blocks']
    result = 49
    for n in range(48, manifest['dense_max'], -1):
        layer = [b for b in blocks if b['n'] == n]
        if ([b['A'] for b in layer] != list(range(n + 1)) or
                any(b['B'] != n - b['A'] or b.get('kind') != 'sparse' for b in layer)):
            break
        complete = True
        for block in layer:
            if not block['count']:
                if block['chunks'] or block['dat_bytes']:
                    complete = False
                    break
                continue
            stem = f"n{n:02d}/A{block['A']:02d}_B{block['B']:02d}"
            for suffix, length in (('.idx', block['chunks'] * 16 + 8), ('.dat', block['dat_bytes'])):
                path = root / (stem + suffix)
                if not path.is_file() or path.stat().st_size != length:
                    complete = False
                    break
            if not complete:
                break
        if not complete:
            break
        result = n
    return result


def _check_size(root):
    files = [p for p in root.rglob('*') if p.is_file()]
    if any(p.stat().st_size >= FILE_LIMIT for p in files):
        raise ValueError('Pages file must be smaller than 100,000,000 bytes')
    size = sum(p.stat().st_size for p in files)
    if size >= SITE_LIMIT:
        raise ValueError(f'Pages site must be smaller than 1,000,000,000 bytes: {size}')
    return size


def prepare(output, repo, commit, puzzles, opening, github='', article='',
            data_folder='data', bundle=None, indexes=None):
    output = Path(output)
    puzzles = Path(puzzles)
    opening = Path(opening)
    if (not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo) or
            not re.fullmatch(r'[0-9a-fA-F]{40}', commit)):
        raise ValueError('dataset OWNER/REPO and 40-digit commit hash required')
    # One relative folder name; no query, slash, traversal or URL reinterpretation.
    if not re.fullmatch(r'[A-Za-z0-9_-]+', data_folder):
        raise ValueError('data folder must be one relative folder name')
    pu = json.loads(puzzles.read_text(encoding='utf-8'))
    op = json.loads(opening.read_text(encoding='utf-8'))
    if any(x.get('version') != 1 or x.get('rules') != 'mancala-basic-48' for x in (pu, op)):
        raise ValueError('study content format')
    if not all(pu.get('counts', {}).get(str(k), 0) > 0 for k in (1, 2, 3)):
        raise ValueError('all puzzle levels required')
    if (op['nodes'][op['root']]['board'] != list(INITIAL) or
            sorted(m['hole'] for m in op['nodes'][op['root']]['moves']) != list(range(1, 7)) or
            any(n['value'] not in (0, 1) or any(m['value'] not in (0, 1) for m in n['moves'])
                for n in op['nodes'].values())):
        raise ValueError('complete initial opening tree required')
    local = _bundle(bundle) if bundle is not None else None
    index_receipt = validate_indexes(indexes, source_url(repo, commit, data_folder)) if indexes is not None else None
    if output.exists():
        raise FileExistsError('use new Pages directory')
    try:
        shutil.copytree(ROOT / 'site', output, ignore=shutil.ignore_patterns('v1'))
        shutil.copyfile(puzzles, output / 'content/puzzles.json')
        shutil.copyfile(opening, output / 'content/opening.json')
        if local:
            shutil.rmtree(output / 'data/v2')
            shutil.copytree(Path(bundle) / 'v2', output / 'data/v2')
        if index_receipt:
            shutil.copytree(Path(indexes), output / 'indexes')
        early_min = shipped_sparse_min(table_folder='early')
        vals = dict(DATA_BASE=f'https://huggingface.co/datasets/{repo}/resolve/{commit.lower()}/',
                    DATA_FOLDER=data_folder,
                    INDEX_BASE='./indexes/' if index_receipt else '',
                    INDEX_SOURCE=index_receipt['source'] if index_receipt else '',
                    EARLY_BASE='./early/' if early_min <= 48 else '',
                    EARLY_MIN=early_min if early_min <= 48 else 45,
                    FALLBACK_BASE='./data/',
                    FALLBACK_MAX=local['dense_max'] if local else 20,
                    FALLBACK_SPARSE_MIN=local['sparse_min'] if local else shipped_sparse_min(),
                    GITHUB_URL=github, ARTICLE_URL=article)
        (output / 'config.mjs').write_text(
            '// Generated by prepare_pages.py; no token.\n' +
            ''.join(f'export const {k}={json.dumps(v, ensure_ascii=False)};\n' for k, v in vals.items()),
            encoding='utf-8')
        size = _check_size(output)
    except Exception:
        if output.exists():
            shutil.rmtree(output)
        raise
    print(f'Pages ready: {output} (pinned {commit.lower()}, folder {data_folder}, {size:,} bytes)')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--dataset', required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--puzzles', type=Path, required=True)
    parser.add_argument('--opening', type=Path, required=True)
    parser.add_argument('--github', default='')
    parser.add_argument('--article', default='')
    parser.add_argument('--data-folder', default='data', help='published folder name; use v2 for the old commit')
    parser.add_argument('--bundle', type=Path, help='verified output of make_local_bundle.py')
    parser.add_argument('--indexes', type=Path, help='verified output of make_index_bundle.py for the same commit')
    args = parser.parse_args()
    prepare(args.output, args.dataset, args.commit, args.puzzles, args.opening,
            args.github, args.article, args.data_folder, args.bundle, args.indexes)


if __name__ == '__main__':
    main()
