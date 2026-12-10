"""Copy published v2 indexes to a small local sidecar bound to one HF commit.

The input must be an exact local copy of the specified published data folder.
Only .idx files and the manifest are copied; no table values are transformed.
"""
import argparse
import hashlib
import json
import re
import shutil
import struct
from pathlib import Path

from make_local_bundle import FORMAT, FILE_LIMIT, file_sha256, manifest_directory


def source_url(dataset, commit, data_folder='data'):
    if (not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', dataset) or
            not re.fullmatch(r'[0-9a-fA-F]{40}', commit) or
            not re.fullmatch(r'[A-Za-z0-9_-]+', data_folder)):
        raise ValueError('dataset, 40-digit commit, and one relative data folder required')
    return f'https://huggingface.co/datasets/{dataset}/resolve/{commit.lower()}/{data_folder}/'


def index_plan(source):
    root = manifest_directory(source)
    raw_manifest = (root / 'manifest.json').read_bytes()
    manifest = json.loads(raw_manifest.decode('utf-8'))
    if any(manifest.get(k) != v for k, v in FORMAT.items()):
        raise ValueError('published v2 manifest format required')
    records = []
    for block in manifest['blocks']:
        count, chunks = block['count'], block['chunks']
        if not count:
            if chunks or block['dat_bytes']:
                raise ValueError('empty block has nonempty index/data')
            continue
        dense = block['kind'] == 'dense'
        if not dense and block['kind'] != 'sparse':
            raise ValueError('unknown index kind')
        stem = f"n{block['n']:02d}/A{block['A']:02d}_B{block['B']:02d}.idx"
        size = (chunks + 1) * 8 if dense else chunks * 16 + 8
        if size >= FILE_LIMIT:
            raise ValueError('index exceeds the per-file size limit')
        records.append(dict(path=stem, bytes=size, block=block))
    return root, raw_manifest, records


def validate_index(raw, block):
    chunks = block['chunks']
    dense = block['kind'] == 'dense'
    expected = (chunks + 1) * 8 if dense else chunks * 16 + 8
    if len(raw) != expected:
        raise ValueError('index length differs from manifest')
    numbers = struct.unpack(f'<{len(raw) // 8}Q', raw)
    offsets = numbers if dense else (*numbers[1:-1:2], numbers[-1])
    if (not offsets or offsets[0] != 0 or offsets[-1] != block['dat_bytes'] or
            any(a >= b for a, b in zip(offsets, offsets[1:]))):
        raise ValueError('index offsets do not match data length')
    if not dense:
        ids = numbers[:-1:2]
        if (any(i >= block['positions'] for i in ids) or
                any(a >= b for a, b in zip(ids, ids[1:]))):
            raise ValueError('sparse index IDs are not ordered or in range')


def build_indexes(source, output, dataset, commit, data_folder='data'):
    identity = source_url(dataset, commit, data_folder)
    root, raw_manifest, plan = index_plan(source)
    output = Path(output)
    if output.exists():
        raise FileExistsError('use a new index output directory')
    # Preflight all source indexes; publication happens only after all copies.
    for record in plan:
        raw = (root / record['path']).read_bytes()
        validate_index(raw, record['block'])
    output.mkdir(parents=True)
    try:
        files = []
        for record in plan:
            src = root / record['path']
            dst = output / record['path']
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            digest = file_sha256(src)
            if dst.stat().st_size != record['bytes'] or file_sha256(dst) != digest:
                raise ValueError(f"index copy mismatch: {record['path']}")
            files.append(dict(path=record['path'], bytes=record['bytes'], sha256=digest))
        (output / 'manifest.json').write_bytes(raw_manifest)
        receipt = dict(version=1, rules='mancala-basic-48', source=identity,
                       manifest_sha256=hashlib.sha256(raw_manifest).hexdigest(), files=files,
                       index_bytes=sum(record['bytes'] for record in files))
        (output / 'index-bundle.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        return receipt
    except Exception:
        shutil.rmtree(output)
        raise


def validate_bundle(source, expected_source):
    source = Path(source)
    receipt = json.loads((source / 'index-bundle.json').read_text(encoding='utf-8'))
    if (receipt.get('version') != 1 or receipt.get('rules') != 'mancala-basic-48' or
            receipt.get('source') != expected_source):
        raise ValueError('indexes must be bound to this exact dataset/commit/data folder')
    root, raw_manifest, plan = index_plan(source)
    if (receipt.get('manifest_sha256') != hashlib.sha256(raw_manifest).hexdigest() or
            [(x.get('path'), x.get('bytes')) for x in receipt.get('files', [])] !=
            [(x['path'], x['bytes']) for x in plan]):
        raise ValueError('index bundle manifest/receipt mismatch')
    for record in receipt['files']:
        path = root / record['path']
        if (not path.is_file() or path.stat().st_size != record['bytes'] or
                file_sha256(path) != record.get('sha256')):
            raise ValueError(f"index bytes changed: {record['path']}")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--dataset', required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--data-folder', default='data')
    args = parser.parse_args()
    receipt = build_indexes(args.source, args.output, args.dataset, args.commit, args.data_folder)
    print(f"Indexes ready: {args.output} ({receipt['index_bytes']:,} index bytes; {receipt['source']})")


if __name__ == '__main__':
    main()
