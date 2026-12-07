import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.article_type import xml_pmc_article_type


class PmcArticleTypeTest(unittest.TestCase):
    def test_sps_values_become_pmc_values(self):
        for sps, pmc in (
            ("rapid-communication", "brief-report"),
            ("data-article", "data-paper"),
            ("partial-retraction", "retraction"),
            ("clinical-instruction", "other"),
            ("research-article", "research-article"),
        ):
            with self.subTest(sps=sps):
                root = ET.fromstring(f'<article article-type="{sps}"><sub-article article-type="translation"/></article>')
                xml_pmc_article_type(root)
                self.assertEqual(root.get("article-type"), pmc)
                self.assertEqual(root[0].get("article-type"), "translation")
