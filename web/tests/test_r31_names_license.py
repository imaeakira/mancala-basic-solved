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
        # 12/12: the ad/tracking note and the reuse terms live on the records screen (adult) and the parent screen (kids), not in the footer.
        adult = (SITE / 'adult.html').read_text(encoding='utf-8')
        footer = re.search(r'<footer[^>]*>(.*?)</footer>', adult, re.S).group(1)
        for text in ('外部追跡', '作者の許諾なく'):
            self.assertNotIn(text, footer)
        app = (SITE / 'app.mjs').read_text(encoding='utf-8')
        records = app[app.index('function renderRecords'):]
        records = records[:records.index('\n}')]
        for text in ('外部追跡はありません', '遊ぶのは自由', '作者の許諾なく'):
            self.assertIn(text, records)
        self.assertIn('作者の許諾なく', (SITE / 'kids.mjs').read_text(encoding='utf-8'))

    def test_parent_teacher_sentence_uses_current_name(self):
        # 12/12: the parent screen kept saying the hidden opponent after the teacher was unlocked.
        kids = (SITE / 'kids.mjs').read_text(encoding='utf-8')
        self.assertNotIn('隠れた相手が勝敗表', kids)
        self.assertIn('${secretName()}は勝敗表を使って手を選ぶ', kids)


if __name__ == '__main__':
    unittest.main()
