import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.contrib import xml_pmc_contrib


class PmcContribTest(unittest.TestCase):
    def test_orcid_gets_full_uri(self):
        xml_tree = ET.fromstring(
            '<article><contrib-group>'
            '<contrib><contrib-id contrib-id-type="orcid">0000-0003-0843-6485</contrib-id></contrib>'
            '<contrib><contrib-id contrib-id-type="orcid">https://orcid.org/0000-0002-7361-560X</contrib-id></contrib>'
            '<contrib><contrib-id contrib-id-type="lattes">123</contrib-id></contrib>'
            '</contrib-group></article>'
        )
        xml_pmc_contrib(xml_tree)
        self.assertEqual(
            [node.text for node in xml_tree.iter("contrib-id")],
            ["http://orcid.org/0000-0003-0843-6485", "https://orcid.org/0000-0002-7361-560X", "123"],
        )
