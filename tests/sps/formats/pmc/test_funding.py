import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.funding import xml_pmc_funding


def convert(xml):
    xml_tree = ET.fromstring(xml)
    xml_pmc_funding(xml_tree)
    return ET.tostring(xml_tree, encoding="unicode")


class PmcFundingTest(unittest.TestCase):
    def test_one_funding_source_per_award_group(self):
        self.assertEqual(
            convert(
                '<funding-group><award-group id="a1"><funding-source>CAPES</funding-source>'
                '<funding-source>CNPq</funding-source><award-id>123</award-id></award-group></funding-group>'
            ),
            '<funding-group>'
            '<award-group id="a1"><funding-source>CAPES</funding-source><award-id>123</award-id></award-group>'
            '<award-group><funding-source>CNPq</funding-source><award-id>123</award-id></award-group>'
            '</funding-group>',
        )

    def test_single_funding_source_is_kept(self):
        xml = '<funding-group><award-group><funding-source>CAPES</funding-source></award-group></funding-group>'
        self.assertEqual(convert(xml), xml)
