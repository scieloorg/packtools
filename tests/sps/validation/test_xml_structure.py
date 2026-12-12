import unittest
from pathlib import Path

from lxml import etree

from packtools.sps.pid_provider.xml_sps_lib import XMLWithPre
from packtools.sps.validation.xml_structure import StructureValidator


JATS_1_1_DOCTYPE = (
    '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) Journal Publishing DTD v1.1 20151215//EN" '
    '"http://jats.nlm.nih.gov/publishing/1.1/JATS-journalpublishing1.dtd">'
)
JATS_1_3_DOCTYPE = (
    '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) Journal Publishing DTD v1.3 20210610//EN" '
    '"https://jats.nlm.nih.gov/publishing/1.3/JATS-journalpublishing1-3.dtd">'
)


def read_fixture():
    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "document2.xml"
    return fixture.read_text(encoding="utf-8")


def as_sps_1_10(xml_content):
    return (
        xml_content
        .replace(JATS_1_1_DOCTYPE, JATS_1_3_DOCTYPE)
        .replace('dtd-version="1.1" specific-use="sps-1.8"', 'dtd-version="1.3" specific-use="sps-1.10"')
    )


class TestStructureValidator(unittest.TestCase):
    def setUp(self):
        self.document = next(XMLWithPre.create(xml_content=read_fixture()))

    def test_accepts_article_valid_against_jats_1_1(self):
        result = StructureValidator(self.document).validate_dtd()
        self.assertEqual(result, {"dtd_is_valid": True, "dtd_errors": []})

    def test_reports_undeclared_element(self):
        etree.SubElement(self.document.xmltree, "invalid-element")
        result = StructureValidator(self.document).validate_dtd()

        self.assertFalse(result["dtd_is_valid"])
        self.assertTrue(any("invalid-element" in error.message for error in result["dtd_errors"]))


class TestStructureValidatorSPS110(unittest.TestCase):
    def setUp(self):
        xml_content = as_sps_1_10(read_fixture())
        self.assertIn('specific-use="sps-1.10"', xml_content)
        self.assertIn("v1.3 20210610", xml_content)
        self.document = next(XMLWithPre.create(xml_content=xml_content))

    def test_accepts_article_valid_against_jats_1_3(self):
        result = StructureValidator(self.document).validate_dtd()
        self.assertEqual(result, {"dtd_is_valid": True, "dtd_errors": []})

    def test_reports_undeclared_element(self):
        etree.SubElement(self.document.xmltree, "invalid-element")
        result = StructureValidator(self.document).validate_dtd()

        self.assertFalse(result["dtd_is_valid"])
        self.assertTrue(any("invalid-element" in error.message for error in result["dtd_errors"]))
