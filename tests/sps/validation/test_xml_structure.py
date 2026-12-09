import unittest
from pathlib import Path

from lxml import etree

from packtools.sps.pid_provider.xml_sps_lib import XMLWithPre
from packtools.sps.validation.xml_structure import StructureValidator


class TestStructureValidator(unittest.TestCase):
    def setUp(self):
        fixture = Path(__file__).resolve().parents[1] / "fixtures" / "document2.xml"
        self.document = next(XMLWithPre.create(xml_content=fixture.read_text(encoding="utf-8")))

    def test_accepts_article_valid_against_jats_1_1(self):
        result = StructureValidator(self.document).validate_dtd()
        self.assertEqual(result, {"dtd_is_valid": True, "dtd_errors": []})

    def test_reports_undeclared_element(self):
        etree.SubElement(self.document.xmltree, "invalid-element")
        result = StructureValidator(self.document).validate_dtd()

        self.assertFalse(result["dtd_is_valid"])
        self.assertTrue(any("invalid-element" in error.message for error in result["dtd_errors"]))
