"""道具と試験の Python が、文字のファイルを文字コードの指定なしで読み書きしていないことを確かめる。

日本語の Windows の Python は既定の文字コードが cp932 なので、指定が無いと UTF-8 のファイル（日本語を含む）で落ちる
（2026-12-09 の独立レビューの指摘。手元でも試験を流す時に2回落ちた）。新しく足す道具と試験もこの試験で見つかる。
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_IO = re.compile(r'\.(read_text|write_text)\(([^()]*(?:\([^()]*\))?[^()]*)\)')
OPEN = re.compile(r'(?<![\w.])open\(([^()]*(?:\([^()]*\))?[^()]*)\)')
MODE = re.compile(r"""['"]([rwaxbt+]+)['"]""")


def findings(root=ROOT):
    out = []
    for f in sorted([*root.glob('tools/**/*.py'), *root.glob('tests/**/*.py')]):
        for i, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
            for m in TEXT_IO.finditer(line):
                if 'encoding' not in m.group(2):
                    out.append(f'{f.relative_to(root).as_posix()}:{i}: {m.group(0)[:80]}')
            for m in OPEN.finditer(line):
                mode = MODE.search(m.group(1))
                if 'encoding' not in m.group(1) and not (mode and 'b' in mode.group(1)):
                    out.append(f'{f.relative_to(root).as_posix()}:{i}: {m.group(0)[:80]}')
    return out


class SourceEncoding(unittest.TestCase):
    def test_text_files_are_read_and_written_as_utf8(self):
        self.assertEqual(findings(), [], '文字のファイルの読み書きに encoding="utf-8" を付ける')


if __name__ == '__main__':
    unittest.main()
