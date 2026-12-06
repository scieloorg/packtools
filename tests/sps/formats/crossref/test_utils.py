from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.utils import add


class AddTest(TestCase):
    def test_add_with_text_and_attributes(self):
        parent = ET.Element("parent")
        child = add(parent, "issn", "1234-5678", media_type="print")
        self.assertIs(child, parent[0])
        self.assertEqual(
            '<parent><issn media_type="print">1234-5678</issn></parent>',
            ET.tostring(parent, encoding="unicode"),
        )

    def test_add_without_text(self):
        parent = ET.Element("parent")
        add(parent, "doi")
        self.assertEqual("<parent><doi/></parent>", ET.tostring(parent, encoding="unicode"))

    def test_add_keeps_attribute_order(self):
        parent = ET.Element("parent")
        add(parent, "rel", **{"relationship-type": "isTranslationOf", "identifier-type": "doi"})
        self.assertEqual(
            '<parent><rel relationship-type="isTranslationOf" identifier-type="doi"/></parent>',
            ET.tostring(parent, encoding="unicode"),
        )
