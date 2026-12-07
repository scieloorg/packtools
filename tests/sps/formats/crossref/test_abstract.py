from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.abstract import abstracts

XML = (
    '<article article-type="research-article" xml:lang="pt">'
    "<front><article-meta>"
    "<abstract><title>Resumo</title>"
    "<sec><title>Objetivo</title><p>Analisar <italic>dados</italic>.</p><p>Comparar.</p></sec>"
    "<sec><title>Métodos</title><p>Ensaio.</p></sec>"
    "</abstract>"
    '<abstract abstract-type="key-points"><title>Destaques</title><p>Destaque.</p></abstract>'
    '<trans-abstract xml:lang="en"><title>Abstract</title><p>Simple abstract.</p></trans-abstract>'
    "</article-meta></front>"
    '<sub-article article-type="translation" id="s1" xml:lang="es">'
    "<front-stub><abstract><p>Resumen.</p></abstract></front-stub>"
    "</sub-article>"
    '<sub-article article-type="reviewer-report" id="s2" xml:lang="pt">'
    "<front-stub><abstract><p>Parecer.</p></abstract></front-stub>"
    "</sub-article>"
    "</article>"
)

JATS = "{http://www.ncbi.nlm.nih.gov/JATS1}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def tostring(node):
    return ET.tostring(node, encoding="unicode").replace(
        ' xmlns:ns0="http://www.ncbi.nlm.nih.gov/JATS1"', ""
    ).replace("ns0:", "jats:")


class AbstractsTest(TestCase):
    def setUp(self):
        self.items = abstracts(ET.fromstring(XML))

    def test_abstracts_of_article_trans_abstract_and_translations(self):
        self.assertEqual(["pt", "en", "es"], [node.get(XML_LANG) for node in self.items])

    def test_structured_abstract(self):
        self.assertEqual(
            '<jats:abstract xml:lang="pt"><jats:title>Resumo</jats:title>'
            "<jats:sec><jats:title>Objetivo</jats:title><jats:p>Analisar dados.</jats:p><jats:p>Comparar.</jats:p></jats:sec>"
            "<jats:sec><jats:title>Métodos</jats:title><jats:p>Ensaio.</jats:p></jats:sec>"
            "</jats:abstract>",
            tostring(self.items[0]),
        )

    def test_simple_abstract(self):
        self.assertEqual(
            '<jats:abstract xml:lang="en"><jats:title>Abstract</jats:title><jats:p>Simple abstract.</jats:p></jats:abstract>',
            tostring(self.items[1]),
        )
        self.assertEqual('<jats:abstract xml:lang="es"><jats:p>Resumen.</jats:p></jats:abstract>', tostring(self.items[2]))

    def test_sec_without_title_is_flattened(self):
        xml_tree = ET.fromstring(
            '<article xml:lang="en"><front><article-meta>'
            "<abstract><sec><p>Objective.</p></sec><sec><p>Methods.</p></sec></abstract>"
            "</article-meta></front></article>"
        )
        self.assertEqual(
            '<jats:abstract xml:lang="en"><jats:p>Objective.</jats:p><jats:p>Methods.</jats:p></jats:abstract>',
            tostring(abstracts(xml_tree)[0]),
        )

    def test_without_main_abstract(self):
        xml_tree = ET.fromstring(
            '<article xml:lang="pt"><front><article-meta>'
            '<trans-abstract xml:lang="en"><p>Only translation.</p></trans-abstract>'
            "</article-meta></front></article>"
        )
        self.assertEqual(["en"], [node.get(XML_LANG) for node in abstracts(xml_tree)])

    def test_without_abstracts(self):
        self.assertEqual([], abstracts(ET.fromstring('<article xml:lang="pt"><front><article-meta/></front></article>')))
