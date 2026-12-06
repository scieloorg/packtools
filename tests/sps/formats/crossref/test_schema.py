"""Valida a saída de pipeline_crossref com o XSD 5.5.0 da Crossref (em xsd/)."""
import os
import warnings
from unittest import TestCase, skipUnless

from lxml import etree as ET

from packtools.sps.formats.crossref import pipeline_crossref
from packtools.sps.utils import xml_utils

try:
    import xmlschema
except ImportError:
    xmlschema = None

XSD = os.path.join(os.path.dirname(__file__), "xsd")
DATA = {
    "depositor_name": "depositor",
    "depositor_email_address": "depositor@example.org",
    "registrant": "registrant",
    "crossmark_policy": "10.1590/crossmark-policy",
}
XML_FILES = (
    "tests/samples/0034-8910-rsp-48-2-0206.xml",
    "tests/samples/0034-8910-rsp-48-2-0366.xml",
    "tests/samples/article-abstract-en-sub-articles-pt-es.xml",
    "tests/samples/artigo-com-traducao-e-pareceres-traduzidos.xml",
    "tests/samples/example.xml",
    "tests/fixtures/htmlgenerator/related-article/varias_erratas.xml",
)


@skipUnless(xmlschema, "xmlschema não está instalado")
class CrossrefSchemaTest(TestCase):
    @classmethod
    def setUpClass(cls):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            cls.schema = xmlschema.XMLSchema11(
                os.path.join(XSD, "crossref5.5.0.xsd"),
                locations=[("http://www.ncbi.nlm.nih.gov/JATS1", os.path.join(XSD, "JATS-journalpublishing1.xsd"))],
                allow="local",
                validation="lax",  # MathML e xlink (remotos) não são baixados
            )

    def test_output_is_valid(self):
        for path in XML_FILES:
            with self.subTest(path):
                output = pipeline_crossref(xml_utils.get_xml_tree(path), dict(DATA))
                errors = [f"{e.path}: {e.reason}" for e in self.schema.iter_errors(ET.fromstring(output.encode("utf-8")))]
                self.assertEqual([], errors)
