import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.related_article import xml_pmc_related_article


class PmcRelatedArticleTest(unittest.TestCase):
    def test_sps_values_become_pmc_values(self):
        values = ["correction-forward", "retraction-forward", "partial-retraction", "commentary",
                  "peer-reviewed-material", "peer-review", "corrected-article", "preprint"]
        xml_tree = ET.fromstring(
            "<article>" + "".join(f'<related-article related-article-type="{v}"/>' for v in values) + "</article>"
        )
        xml_pmc_related_article(xml_tree)
        self.assertEqual(
            [node.get("related-article-type") for node in xml_tree],
            ["correction", "retraction", "retraction", "commentary-article",
             "reviewed-article", "reviewer-report", "corrected-article", "preprint"],
        )
