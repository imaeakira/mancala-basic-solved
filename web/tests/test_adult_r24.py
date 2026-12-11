"""R24: adult home icon, separate install identity and unchanged sharing metadata."""
import json
import re
import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'
sys.path.insert(0, str(ROOT / 'tools'))
from prepare_pages import prepare

REPO = 'imaeakira/mancala-basic-solved'
COMMIT = '5723b7b3607be81d3e86b05ab5107b27afd23059'
ARTICLE = 'https://note.com/imaeakira/n/nf817f04faa73'
GITHUB = 'https://github.com/' + REPO
DATASET = 'https://huggingface.co/datasets/' + REPO
PINNED = DATASET + '/resolve/' + COMMIT + '/'


def publish(destination, github=GITHUB, article=ARTICLE):
    """Exercise the real publication builder with a synthetic opening packaging fixture."""
    prepare(destination, REPO, COMMIT, SITE/'content/puzzles.json',
            ROOT/'tests/fixtures/r24_opening_packaging.json', github=github, article=article)


class AdultR24(unittest.TestCase):
    def test_icon_metadata_and_dimensions(self):
        html = (SITE/'adult.html').read_text(encoding='utf-8')
        head = html.split('</head>', 1)[0]
        self.assertIn('<link rel="apple-touch-icon" sizes="180x180" href="icons/adult-180.png">', head)
        self.assertIn('<link rel="icon" type="image/svg+xml" sizes="any" href="icons/adult.svg">', head)
        self.assertIn('<link rel="icon" type="image/png" sizes="192x192" href="icons/adult-192.png">', head)
        self.assertIn('<link rel="manifest" href="adult.webmanifest">', head)
        self.assertIn('og:image" content="https://imaeakira.github.io/mancala-basic-solved/share/adult.png"', head)
        self.assertIn('twitter:card" content="summary_large_image"', head)
        m = json.loads((SITE/'adult.webmanifest').read_text(encoding='utf-8'))
        kid = json.loads((SITE/'manifest.webmanifest').read_text(encoding='utf-8'))
        self.assertEqual(m['name'], 'マンカラ研究室')
        self.assertEqual(m['start_url'], './adult.html')
        self.assertEqual(m['scope'], './')
        self.assertEqual(m['display'], 'standalone')
        self.assertNotEqual(m['id'], kid['id'])
        self.assertEqual({i['sizes']:i['src'] for i in m['icons']},
                         {'192x192':'icons/adult-192.png','512x512':'icons/adult-512.png'})
        for size in (180,192,512):
            png = (SITE/f'icons/adult-{size}.png').read_bytes()
            self.assertEqual(png[:8], b'\x89PNG\r\n\x1a\n')
            self.assertEqual(struct.unpack('>II', png[16:24]), (size,size))
        svg = (SITE/'icons/adult.svg').read_text(encoding='utf-8')
        self.assertIn('viewBox="0 0 512 512"', svg)
        self.assertNotRegex(svg, r'(?:href|src)\s*=')
        self.assertEqual(len(re.findall(r'<circle [^>]+fill="url\(#(?:gold|jade)\)"', svg)),
                         html.split('class="brand-mark"', 1)[1].split('</span>', 1)[0].count('<i>'))

    def test_publication_copies_new_assets(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/'pages'
            publish(out)
            config = (out/'config.mjs').read_text(encoding='utf-8')
            for value in (PINNED, ARTICLE, GITHUB):
                self.assertIn(json.dumps(value), config)
            for filename in ('adult.webmanifest','icons/adult.svg',
                             'icons/adult-180.png','icons/adult-192.png','icons/adult-512.png'):
                self.assertEqual((out/filename).read_bytes(), (SITE/filename).read_bytes())

    def test_parent_copy_only(self):
        source = (SITE/'kids.mjs').read_text(encoding='utf-8')
        section = source.split("section('保存と通信'", 1)[1].split("section('大人向け・研究室'", 1)[0]
        self.assertNotIn('名前', section)
        self.assertNotIn('年齢', section)
        for text in ('この端末の中だけに保存','どこにも送りません','広告やアクセス解析はなく','外部の画像やフォントも読み込みません'):
            self.assertIn(text, section)

if __name__ == '__main__':
    unittest.main()
