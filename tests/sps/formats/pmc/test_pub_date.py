import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.pub_date import xml_pmc_pub_date


class PmcPubDateTest(unittest.TestCase):
    def test_pub_type_becomes_date_type(self):
        xml_tree = ET.fromstring(
            '<article-meta>'
            '<pub-date pub-type="epub"><year>2020</year></pub-date>'
            '<pub-date pub-type="epub-ppub"><year>2020</year></pub-date>'
            '<pub-date pub-type="collection"><year>2020</year></pub-date>'
            '<pub-date date-type="pub" publication-format="electronic"><year>2021</year></pub-date>'
            '</article-meta>'
        )
        xml_pmc_pub_date(xml_tree)
        self.assertEqual(
            [dict(node.attrib) for node in xml_tree],
            [
                {"date-type": "pub", "publication-format": "electronic"},
                {"date-type": "collection", "publication-format": "electronic"},
                {"date-type": "collection", "publication-format": "electronic"},
                {"date-type": "pub", "publication-format": "electronic"},
            ],
        )

    def test_unknown_pub_type_is_kept(self):
        xml_tree = ET.fromstring('<article-meta><pub-date pub-type="ppub"><year>2020</year></pub-date></article-meta>')
        xml_pmc_pub_date(xml_tree)
        self.assertEqual(dict(xml_tree[0].attrib), {"pub-type": "ppub"})
