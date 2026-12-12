"""R31 (12/12): home-screen names match the site names; both sites show the reuse terms."""
import json
import re
import unittest
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / 'site'


def page_title(page):
    m = re.search(r'<title>([^<]*)</title>', (SITE / page).read_text(encoding='utf-8'))
    return m.group(1) if m else None


class NamesAndLicense(unittest.TestCase):
    def test_home_screen_name_matches_site_name(self):
        # The children's site was added to home screens as a shortened name (short_name differed from name).
        for manifest, page in (('manifest.webmanifest', 'index.html'), ('adult.webmanifest', 'adult.html')):
            m = json.loads((SITE / manifest).read_text(encoding='utf-8'))
            self.assertEqual(m['short_name'], m['name'], manifest)
            self.assertEqual(m['name'], page_title(page), manifest)

    def test_reuse_terms_are_shown_on_both_sites(self):
        adult = (SITE / 'adult.html').read_text(encoding='utf-8')
        footer = re.search(r'<footer[^>]*>(.*?)</footer>', adult, re.S).group(1)
        for text in ('\u904a\u3076\u306e\u306f\u81ea\u7531', '\u4f5c\u8005\u306e\u8a31\u8afe\u306a\u304f'):
            self.assertIn(text, footer)
        self.assertIn('\u4f5c\u8005\u306e\u8a31\u8afe\u306a\u304f', (SITE / 'kids.mjs').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
