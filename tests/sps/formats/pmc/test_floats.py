import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.floats import xml_pmc_floats


def convert(xml):
    xml_tree = ET.fromstring(f"<body>{xml}</body>")
    xml_pmc_floats(xml_tree)
    return ET.tostring(xml_tree, encoding="unicode")[len("<body>"):-len("</body>")]


class PmcFloatsTest(unittest.TestCase):
    def test_attrib_goes_to_the_end(self):
        self.assertEqual(
            convert('<fig id="f1"><label>1</label><caption/><attrib>Fonte</attrib><alternatives/></fig>'),
            '<fig id="f1"><label>1</label><caption/><alternatives/><attrib>Fonte</attrib></fig>',
        )

    def test_valid_order_is_kept(self):
        xml = '<table-wrap id="t1"><label>1</label><table/><attrib>Fonte</attrib><permissions/></table-wrap>'
        self.assertEqual(convert(xml), xml)
