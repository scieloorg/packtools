import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.ids import xml_pmc_ids


class PmcIdsTest(unittest.TestCase):
    def test_missing_ids_are_created_without_repeating(self):
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML">'
            '<fn id="fn1"><p>a</p></fn><fn><p>b</p></fn>'
            '<inline-formula><mml:math><mml:mi>x</mml:mi></mml:math></inline-formula>'
            '<related-article related-article-type="corrected-article"/>'
            '<sub-article id="s1" article-type="translation"/>'
            '</article>'
        )
        xml_pmc_ids(xml_tree)
        self.assertEqual(
            [node.get("id") for node in xml_tree.iter("fn", "{*}math", "related-article", "sub-article")],
            ["fn1", "fn2", "math1", "ra1", "s1"],
        )
