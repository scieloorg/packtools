from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.utils import add, add_date, add_text
from packtools.sps.models.dates import Date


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


class AddTextTest(TestCase):
    def test_add_text_with_value(self):
        parent = ET.Element("parent")
        child = add_text(parent, "issue", "4")
        self.assertIs(child, parent[0])
        self.assertEqual("<parent><issue>4</issue></parent>", ET.tostring(parent, encoding="unicode"))

    def test_add_text_without_value(self):
        parent = ET.Element("parent")
        self.assertIsNone(add_text(parent, "issue", None))
        self.assertIsNone(add_text(parent, "issue", ""))
        self.assertEqual(0, len(parent))


class AddDateTest(TestCase):
    def date(self, xml):
        return Date(ET.fromstring(f"<pub-date>{xml}</pub-date>"))

    def test_add_date_complete(self):
        parent = ET.Element("parent")
        date = self.date("<day>3</day><month>5</month><year>2022</year>")
        add_date(parent, "publication_date", date, media_type="online")
        self.assertEqual(
            '<parent><publication_date media_type="online">'
            "<month>05</month><day>03</day><year>2022</year>"
            "</publication_date></parent>",
            ET.tostring(parent, encoding="unicode"),
        )

    def test_add_date_only_year(self):
        parent = ET.Element("parent")
        add_date(parent, "publication_date", self.date("<year>2022</year>"))
        self.assertEqual(
            "<parent><publication_date><year>2022</year></publication_date></parent>",
            ET.tostring(parent, encoding="unicode"),
        )

    def test_add_date_without_year(self):
        parent = ET.Element("parent")
        self.assertIsNone(add_date(parent, "publication_date", None))
        self.assertIsNone(add_date(parent, "publication_date", self.date("<month>5</month>")))
        self.assertEqual(0, len(parent))
