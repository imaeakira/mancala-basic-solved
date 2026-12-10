"""Performance R1 packaging: folder settings and byte-preserving local bundles."""
import hashlib
import json
import shutil
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from make_local_bundle import bundle_plan, build_bundle
from make_index_bundle import build_indexes, source_url, validate_bundle
from model import INITIAL, N6, locate, moves, unrank
from prepare_pages import prepare, shipped_sparse_min
from webdata import Reader


def json_write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def fixture(root):
    """Real complete low layers plus tiny synthetic sparse transfer fixtures."""
    source = root / 'published_data'
    source.mkdir()
    original = json.loads((ROOT / 'site/data/v2/manifest.json').read_text(encoding='utf-8'))
    blocks = [b for b in original['blocks'] if b['n'] <= 4]
    for block in blocks:
        for ext in ('.idx', '.dat'):
            rel = f"n{block['n']:02d}/A{block['A']:02d}_B{block['B']:02d}{ext}"
            dst = source / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / 'site/data/v2' / rel, dst)
    q = next(board for _, board, _, _, _ in moves(INITIAL) if sum(board) == 47)
    samples = {locate(q): 0, locate(INITIAL): 1}
    for n in (47, 48):
        for A in range(n + 1):
            B = n - A
            found = [(i, value) for (a, b, i), value in samples.items() if (a, b) == (A, B)]
            count = len(found)
            block = dict(n=n, A=A, B=B, positions=N6[A] * N6[B], kind='sparse',
                         count=count, chunks=1 if count else 0, dat_bytes=0,
                         wins=sum(value for _, value in found), published_wins=sum(value for _, value in found))
            if count:
                i, value = found[0]
                compressor = zlib.compressobj(wbits=-15)
                compressed = compressor.compress(struct.pack('<Q', i) + bytes([value])) + compressor.flush()
                path = source / f'n{n:02d}' / f'A{A:02d}_B{B:02d}'
                path.parent.mkdir(parents=True, exist_ok=True)
                path.with_suffix('.dat').write_bytes(compressed)
                path.with_suffix('.idx').write_bytes(struct.pack('<QQQ', i, 0, len(compressed)))
                block['dat_bytes'] = len(compressed)
            blocks.append(block)
    json_write(source / 'manifest.json', {**original, 'blocks': blocks})
    return source, q


def opening(root):
    # Packaging fixture only; this does not claim a solved opening value.
    path = root / 'opening.json'
    json_write(path, dict(version=1, rules='mancala-basic-48', root='0',
                         nodes={'0': dict(board=list(INITIAL), value=1,
                                          moves=[dict(hole=h, value=1) for h in range(1, 7)])}))
    return path


class PerfBundle(unittest.TestCase):
    def test_copy_preserves_every_selected_file_and_lookup(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, q = fixture(root)
            output = root / 'bundle'
            receipt = build_bundle(source, output, dense_max=4, sparse_min=47)
            src = Reader.from_manifest(source, json.loads((source / 'manifest.json').read_text(encoding='utf-8')))
            dst = Reader(output)
            for row in receipt['files']:
                data = (source / row['path']).read_bytes()
                self.assertEqual((output / 'v2' / row['path']).read_bytes(), data)
                self.assertEqual(row['sha256'], hashlib.sha256(data).hexdigest())
            for n in range(5):
                for A in range(n + 1):
                    B = n - A
                    for i in range(N6[A] * N6[B]):
                        a, b = divmod(i, N6[B])
                        board = unrank(A, a) + unrank(B, b)
                        self.assertEqual(dst.value(board), src.value(board))
            for board in (q, INITIAL):
                self.assertEqual(dst.value(board), src.value(board))
            missing = list(INITIAL)
            missing[0] += 1
            missing[1] -= 1
            self.assertIsNone(src.value(tuple(missing)))
            self.assertIsNone(dst.value(tuple(missing)))
            self.assertEqual(set(b['n'] for b in dst.blocks.values()), {0, 1, 2, 3, 4, 47, 48})
            self.assertTrue(any(b['kind'] == 'sparse' and b['count'] == 0 for b in dst.blocks.values()))
            self.assertEqual(json.loads((output / 'v2/manifest.json').read_text(encoding='utf-8'))['version'], 2)

    def test_plan_only_needs_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, _ = fixture(root)
            plan = bundle_plan(source, dense_max=4, sparse_min=47)
            for path in source.rglob('*.dat'):
                path.unlink()
            self.assertEqual(bundle_plan(source, dense_max=4, sparse_min=47)['table_bytes'], plan['table_bytes'])
            output = root / 'missing'
            with self.assertRaisesRegex(ValueError, 'source file missing'):
                build_bundle(source, output, dense_max=4, sparse_min=47)
            self.assertFalse(output.exists())

    def test_complete_layers_and_budgets_required(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, _ = fixture(root)
            with self.assertRaisesRegex(ValueError, 'budget'):
                bundle_plan(source, dense_max=4, sparse_min=47, max_bytes=100)
            with self.assertRaisesRegex(ValueError, 'per-file'):
                bundle_plan(source, dense_max=4, sparse_min=47, max_file_bytes=4)
            manifest = json.loads((source / 'manifest.json').read_text(encoding='utf-8'))
            manifest['blocks'] = manifest['blocks'][:-1]
            json_write(source / 'manifest.json', manifest)
            with self.assertRaisesRegex(ValueError, 'every A/B block'):
                bundle_plan(source, dense_max=4, sparse_min=47)

    def test_new_public_folder_and_old_folder_override(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            op = opening(root)
            for folder in ('data', 'v2'):
                output = root / folder
                kwargs = {} if folder == 'data' else dict(data_folder=folder)
                prepare(output, 'owner/table', 'a' * 40, ROOT / 'site/content/puzzles.json', op, **kwargs)
                config = (output / 'config.mjs').read_text(encoding='utf-8')
                self.assertIn(f'export const DATA_FOLDER="{folder}";', config)
                self.assertIn('FALLBACK_MAX=20;', config)
                self.assertIn(f'FALLBACK_SPARSE_MIN={shipped_sparse_min()};', config)
                self.assertEqual((output / 'data/v2/manifest.json').read_bytes(),
                                 (ROOT / 'site/data/v2/manifest.json').read_bytes())
                self.assertEqual((output / 'index.html').read_bytes(), (ROOT / 'site/index.html').read_bytes())

    def test_folder_input_cannot_escape_commit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            op = opening(root)
            for name in ('../v2', '/data', 'data/x', 'data?x', '.', '..', 'https://a', '', 'data.v2'):
                with self.assertRaisesRegex(ValueError, 'relative folder'):
                    prepare(root / 'bad', 'owner/table', 'a' * 40, ROOT / 'site/content/puzzles.json', op,
                            data_folder=name)
                self.assertFalse((root / 'bad').exists())

    def test_prepare_bundle_receipt_config_and_mutation_detection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, _ = fixture(root)
            bundle = root / 'bundle'
            receipt = build_bundle(source, bundle, dense_max=4, sparse_min=47)
            op = opening(root)
            prepare(root / 'pages', 'owner/table', 'a' * 40, ROOT / 'site/content/puzzles.json', op, bundle=bundle)
            config = (root / 'pages/config.mjs').read_text(encoding='utf-8')
            self.assertIn('FALLBACK_MAX=4;', config)
            self.assertIn('FALLBACK_SPARSE_MIN=47;', config)
            self.assertEqual((root / 'pages/data/v2/manifest.json').read_bytes(),
                             (bundle / 'v2/manifest.json').read_bytes())
            for name in ('index.html', 'adult.html', 'kids.mjs', 'app.mjs', 'model.mjs'):
                self.assertEqual((root / 'pages' / name).read_bytes(), (ROOT / 'site' / name).read_bytes())
            victim = bundle / 'v2' / receipt['files'][0]['path']
            raw = victim.read_bytes()
            victim.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
            with self.assertRaisesRegex(ValueError, 'bytes changed'):
                prepare(root / 'bad', 'owner/table', 'a' * 40, ROOT / 'site/content/puzzles.json', op, bundle=bundle)
            self.assertFalse((root / 'bad').exists())


    def test_indexes_copy_exact_bytes_and_bind_exact_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, _ = fixture(root)
            indexes = root / 'indexes'
            receipt = build_indexes(source, indexes, 'owner/table', 'b' * 40, 'data')
            identity = source_url('owner/table', 'b' * 40, 'data')
            self.assertEqual(validate_bundle(indexes, identity), receipt)
            self.assertEqual((indexes / 'manifest.json').read_bytes(), (source / 'manifest.json').read_bytes())
            self.assertFalse(list(indexes.rglob('*.dat')))
            for item in receipt['files']:
                self.assertEqual((indexes / item['path']).read_bytes(), (source / item['path']).read_bytes())
            op = opening(root)
            prepare(root / 'pages', 'owner/table', 'b' * 40, ROOT / 'site/content/puzzles.json', op, indexes=indexes)
            config = (root / 'pages/config.mjs').read_text(encoding='utf-8')
            self.assertIn('INDEX_BASE="./indexes/";', config)
            self.assertIn(f'INDEX_SOURCE="{identity}";', config)
            self.assertEqual((root / 'pages/data/v2/manifest.json').read_bytes(),
                             (ROOT / 'site/data/v2/manifest.json').read_bytes())
            for commit, folder in (('a' * 40, 'data'), ('b' * 40, 'v2')):
                with self.assertRaisesRegex(ValueError, 'exact dataset/commit'):
                    prepare(root / 'bad', 'owner/table', commit, ROOT / 'site/content/puzzles.json', op,
                            data_folder=folder, indexes=indexes)
                self.assertFalse((root / 'bad').exists())

    def test_indexes_reject_wrong_offsets_and_changed_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, _ = fixture(root)
            indexes = root / 'indexes'
            receipt = build_indexes(source, indexes, 'owner/table', 'b' * 40, 'data')
            victim = indexes / receipt['files'][0]['path']
            data = victim.read_bytes()
            victim.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
            with self.assertRaisesRegex(ValueError, 'index bytes changed'):
                validate_bundle(indexes, receipt['source'])
            original = source / receipt['files'][0]['path']
            raw = bytearray(original.read_bytes())
            raw[-1] ^= 1
            original.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, 'offsets'):
                build_indexes(source, root / 'bad', 'owner/table', 'b' * 40, 'data')
            self.assertFalse((root / 'bad').exists())


    def test_shipped_sparse_suffix_requires_all_blocks_and_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, _ = fixture(root)
            site = root / 'site'
            shutil.copytree(source, site / 'data/v2')
            self.assertEqual(shipped_sparse_min(site), 47)
            manifest = site / 'data/v2/manifest.json'
            original = json.loads(manifest.read_text(encoding='utf-8'))
            # A missing all-empty block still makes the layer incomplete.
            changed = {**original, 'blocks': [b for b in original['blocks'] if (b['n'], b['A']) != (47, 0)]}
            json_write(manifest, changed)
            self.assertEqual(shipped_sparse_min(site), 48)
            json_write(manifest, original)
            (site / 'data/v2/n48/A24_B24.dat').unlink()
            self.assertEqual(shipped_sparse_min(site), 49)


    def test_separate_early_table_enabled_only_in_prepared_site(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, _ = fixture(root)
            project = root / 'project'
            shutil.copytree(ROOT / 'site', project / 'site')
            if (project / 'site/early').exists():
                shutil.rmtree(project / 'site/early')
            self.assertEqual(shipped_sparse_min(project / 'site', 'early'), 49)
            shutil.copytree(source, project / 'site/early/v2')
            self.assertEqual(shipped_sparse_min(project / 'site', 'early'), 47)
            original = (project / 'site/data/v2/manifest.json').read_bytes()
            with patch('prepare_pages.ROOT', project):
                prepare(root / 'pages', 'owner/table', 'a' * 40, ROOT / 'site/content/puzzles.json', opening(root))
            config = (root / 'pages/config.mjs').read_text(encoding='utf-8')
            self.assertIn('EARLY_BASE="./early/";', config)
            self.assertIn('EARLY_MIN=47;', config)
            self.assertEqual((root / 'pages/data/v2/manifest.json').read_bytes(), original)
            self.assertEqual((project / 'site/config.mjs').read_bytes(), (ROOT / 'site/config.mjs').read_bytes())


if __name__ == '__main__':
    unittest.main(verbosity=2)
