import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.fn import xml_pmc_fn


class PmcFnTest(unittest.TestCase):
    def test_conflict_becomes_coi_statement(self):
        xml_tree = ET.fromstring(
            '<article><back><fn-group>'
            '<fn fn-type="conflict" id="fn1"><p>Nenhum.</p></fn>'
            '<fn fn-type="other" id="fn2"><p>Outra.</p></fn>'
            '</fn-group></back></article>'
        )
        xml_pmc_fn(xml_tree)
        self.assertEqual(
            [fn.get("fn-type") for fn in xml_tree.iter("fn")], ["coi-statement", "other"]
        )
