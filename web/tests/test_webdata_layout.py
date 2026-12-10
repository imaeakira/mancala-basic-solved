"""Python の道具の読み口（webdata.Reader）が、公開のデータセットの置き方（data/）でも読めることを確かめる。

12/10 の独立レビュー：データセットの説明が案内する make_viewer_tables.py などに、Hugging Face から取った
データセット（data/manifest.json）を渡すと、v1/manifest.json を探して止まった。変換の出力（v2/）は今までどおり読める事も確かめる。
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from webdata import Reader, stem  # noqa: E402

SRC = ROOT / 'site/data/v2'
A, B = 2, 2


def copy_block(dest):
    """目録と、試す区画（2石と2石）の .idx と .dat だけを dest に写す。"""
    dest.mkdir(parents=True)
    shutil.copyfile(SRC / 'manifest.json', dest / 'manifest.json')
    for suffix in ('.idx', '.dat'):
        path = (SRC / stem(A, B)).with_suffix(suffix)
        target = (dest / stem(A, B)).with_suffix(suffix)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)


class ReaderLayout(unittest.TestCase):
    def test_published_and_converter_layouts(self):
        expected = Reader(ROOT / 'site/data').chunk(A, B, 0)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            copy_block(t / 'hf' / 'data')       # Hugging Face のデータセットの置き方
            copy_block(t / 'converted' / 'v2')  # 変換の道具の出力の置き方
            cases = {
                'データセットのフォルダ（data/ を含む）': t / 'hf',
                'data/ そのもの': t / 'hf' / 'data',
                '変換の出力（v2/ を含む）': t / 'converted',
                'v2/ そのもの': t / 'converted' / 'v2',
            }
            for name, path in cases.items():
                with self.subTest(name):
                    self.assertEqual(Reader(path).chunk(A, B, 0), expected)

    def test_missing_manifest_still_fails(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(FileNotFoundError):
                Reader(Path(t))


if __name__ == '__main__':
    unittest.main()
