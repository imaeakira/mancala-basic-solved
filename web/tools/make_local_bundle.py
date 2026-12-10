"""Copy selected complete v2 layers into a bounded optional Pages bundle.

The source is an existing local directory containing the published manifest,
idx and dat files. No network requests, decoding, recompression or value changes
are performed. --plan reads only the manifest and reports the required size.
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

from model import N6

FORMAT = dict(version=2, rules='mancala-basic-48', chunk_positions=524288,
              sparse_page_positions=4096, compression='deflate-raw')
DEFAULT_BUDGET = 950_000_000  # Leave at least 50 MB for the rest of a 1 GB site.
FILE_LIMIT = 100_000_000


def manifest_directory(source):
    source = Path(source)
    if (source / 'manifest.json').is_file():
        return source
    if (source / 'v2' / 'manifest.json').is_file():
        return source / 'v2'
    raise FileNotFoundError('source must contain manifest.json or v2/manifest.json')


def file_sha256(path):
    hash_ = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b''):
            hash_.update(part)
    return hash_.hexdigest()


def bundle_plan(source, dense_max=30, sparse_min=43, max_stones=48,
                max_bytes=DEFAULT_BUDGET, max_file_bytes=FILE_LIMIT):
    root = manifest_directory(source)
    raw_manifest = (root / 'manifest.json').read_bytes()
    manifest = json.loads(raw_manifest.decode('utf-8'))
    if any(manifest.get(k) != v for k, v in FORMAT.items()):
        raise ValueError('published v2 manifest format required')
    if not (0 <= dense_max <= manifest['dense_max'] <= 48 and
            manifest['dense_max'] < sparse_min <= 49 and
            dense_max <= max_stones <= 48):
        raise ValueError('invalid dense/sparse layer selection')
    wanted = set(range(dense_max + 1)) | set(range(sparse_min, max_stones + 1))
    selected = [b for b in manifest['blocks'] if b['n'] in wanted]
    expected = [(n, A) for n in sorted(wanted) for A in range(n + 1)]
    if [(b['n'], b['A']) for b in selected] != expected:
        raise ValueError('each selected layer must contain every A/B block')
    files = []
    for b in selected:
        fields = ('n', 'A', 'B', 'positions', 'chunks', 'dat_bytes', 'wins',
                  'count', 'published_wins')
        if any(type(b.get(k)) is not int or b[k] < 0 for k in fields):
            raise ValueError('invalid manifest block number')
        dense = b['n'] <= manifest['dense_max']
        unit = manifest['chunk_positions'] if dense else manifest['sparse_page_positions']
        if (b['A'] + b['B'] != b['n'] or
                b['positions'] != N6[b['A']] * N6[b['B']] or
                b['kind'] != ('dense' if dense else 'sparse') or
                b['count'] > b['positions'] or
                b['published_wins'] > min(b['count'], b['wins']) or
                b['wins'] > b['positions'] or
                b['chunks'] != (b['count'] + unit - 1) // unit or
                (dense and (b['count'] != b['positions'] or
                            b['published_wins'] != b['wins'])) or
                (b['count'] == 0 and b['dat_bytes'] != 0) or
                (b['count'] > 0 and b['dat_bytes'] < b['chunks'])):
            raise ValueError('invalid manifest block shape')
        if not b['count']:
            continue
        stem = f"n{b['n']:02d}/A{b['A']:02d}_B{b['B']:02d}"
        index_bytes = 8 * (b['chunks'] + 1) if dense else 16 * b['chunks'] + 8
        for suffix, size in (('.idx', index_bytes), ('.dat', b['dat_bytes'])):
            if size >= max_file_bytes:
                raise ValueError(f'{stem}{suffix} reaches the per-file size limit')
            files.append(dict(path=stem + suffix, bytes=size))
    local_manifest = {**manifest, 'blocks': selected}
    manifest_bytes = (json.dumps(local_manifest, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    total = sum(row['bytes'] for row in files) + len(manifest_bytes)
    if max_bytes <= 0 or max_bytes > 1_000_000_000 or total > max_bytes:
        raise ValueError(f'bundle requires {total:,} bytes; budget is {max_bytes:,}')
    return dict(source_root=root, manifest=local_manifest, manifest_bytes=manifest_bytes,
                source_manifest_sha256=hashlib.sha256(raw_manifest).hexdigest(),
                dense_max=dense_max, sparse_min=sparse_min, max_stones=max_stones,
                files=files, table_bytes=total, max_file_bytes=max_file_bytes,
                max_bytes=max_bytes)


def build_bundle(source, output, **options):
    plan = bundle_plan(source, **options)
    output = Path(output)
    if output.exists():
        raise FileExistsError('use a new bundle output directory')
    # Check every input before creating an output; a missing file cannot yield a
    # misleading manifest that claims complete local coverage.
    for row in plan['files']:
        path = plan['source_root'] / row['path']
        if not path.is_file() or path.stat().st_size != row['bytes']:
            raise ValueError(f"source file missing or wrong size: {row['path']}")
    output.mkdir(parents=True)
    try:
        records = []
        root = output / 'v2'
        root.mkdir()
        for row in plan['files']:
            src = plan['source_root'] / row['path']
            dst = root / row['path']
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            expected = file_sha256(src)
            if file_sha256(dst) != expected or dst.stat().st_size != row['bytes']:
                raise ValueError(f"copy verification failed: {row['path']}")
            records.append({**row, 'sha256': expected})
        # Manifest is the final publication marker, after every byte was copied
        # and compared. The original publication version remains 2.
        (root / 'manifest.json').write_bytes(plan['manifest_bytes'])
        receipt = dict(version=1, rules='mancala-basic-48',
                       source_manifest_sha256=plan['source_manifest_sha256'],
                       dense_max=plan['dense_max'], sparse_min=plan['sparse_min'],
                       max_stones=plan['max_stones'], table_bytes=plan['table_bytes'],
                       manifest_sha256=hashlib.sha256(plan['manifest_bytes']).hexdigest(),
                       files=records)
        (output / 'bundle.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        return receipt
    except Exception:
        shutil.rmtree(output)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='local published data/ or v2/ directory')
    parser.add_argument('output', type=Path, nargs='?', help='new directory containing v2/ and bundle.json')
    parser.add_argument('--dense-max', type=int, default=30)
    parser.add_argument('--sparse-min', type=int, default=43, help='49 disables sparse layers')
    parser.add_argument('--max-stones', type=int, default=48)
    parser.add_argument('--max-bytes', type=int, default=DEFAULT_BUDGET)
    parser.add_argument('--plan', action='store_true', help='read only the manifest; do not copy')
    args = parser.parse_args()
    options = dict(dense_max=args.dense_max, sparse_min=args.sparse_min,
                   max_stones=args.max_stones, max_bytes=args.max_bytes)
    if args.plan:
        plan = bundle_plan(args.source, **options)
        summary = {k: plan[k] for k in ('dense_max', 'sparse_min', 'max_stones', 'table_bytes', 'max_bytes')}
        summary.update(file_count=len(plan['files']), largest_file=max((x['bytes'] for x in plan['files']), default=0))
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    elif args.output is None:
        parser.error('output is required unless --plan is used')
    else:
        receipt = build_bundle(args.source, args.output, **options)
        print(f"Bundle ready: {args.output} ({receipt['table_bytes']:,} table bytes)")


if __name__ == '__main__':
    main()
