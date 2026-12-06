from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.abstract import abstracts

XML = (
    '<article article-type="research-article" xml:lang="pt">'
    "<front><article-meta>"
    "<abstract><title>Resumo</title>"
    "<sec><title>Objetivo</title><p>Analisar.</p></sec>"
    "<sec><title>Métodos</title><p>Ensaio.</p></sec>"
    "</abstract>"
    '<trans-abstract xml:lang="en"><title>Abstract</title><p>Simple abstract.</p></trans-abstract>'
    "</article-meta></front>"
    "</article>"
)


JATS = "{http://www.ncbi.nlm.nih.gov/JATS1}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def summary(node):
    return node.tag, node.get(XML_LANG), [(p.tag, p.text) for p in node]


class AbstractsTest(TestCase):
    def test_abstracts(self):
        self.assertEqual(
            [
                (f"{JATS}abstract", "pt", [(f"{JATS}p", "Resumo Objetivo Analisar. Métodos Ensaio.")]),
                (f"{JATS}abstract", "en", [(f"{JATS}p", "Abstract Simple abstract.")]),
            ],
            [summary(node) for node in abstracts(ET.fromstring(XML))],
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
