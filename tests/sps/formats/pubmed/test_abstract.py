import unittest

from lxml import etree as ET

from packtools.sps.formats.pubmed.abstract import add_abstracts

ABSTRACT = (
    "<abstract><title>ABSTRACT</title>"
    "<sec><title>BACKGROUND:</title><p>Hydatid disease is endemic.</p></sec>"
    "<sec><title>AIM:</title><p>To highlight the <italic>role</italic> of ERCP.</p></sec>"
    "</abstract>"
)
ABSTRACT_XML = (
    "<Abstract>"
    '<AbstractText Label="BACKGROUND">Hydatid disease is endemic.</AbstractText>'
    '<AbstractText Label="AIM">To highlight the role of ERCP.</AbstractText>'
    "</Abstract>"
)
TRANS_ABSTRACT = (
    '<trans-abstract xml:lang="pt"><title>RESUMO</title>'
    "<sec><title>RACIONAL:</title><p>A doença hidática é endêmica.</p></sec>"
    "<sec><title>MÉTODOS:</title><p>Drenagem biliar.</p></sec>"
    "</trans-abstract>"
)
SIMPLE_TRANS_ABSTRACT = '<trans-abstract xml:lang="es"><title>RESUMEN</title><p>Texto. </p></trans-abstract>'


def run(article_meta):
    xml_tree = ET.fromstring(
        '<article article-type="research-article" xml:lang="en">'
        f"<front><article-meta>{article_meta}</article-meta></front></article>"
    )
    xml_pubmed = ET.Element("Article")
    add_abstracts(xml_pubmed, xml_tree)
    return ET.tostring(xml_pubmed, encoding="unicode")


class AddAbstractsTest(unittest.TestCase):
    maxDiff = None

    def test_without_sections(self):
        self.assertEqual(
            "<Article><Abstract>Patterns of beta diversity.</Abstract></Article>",
            run("<abstract><title>Abstract</title><p>Patterns of beta diversity. </p> </abstract>"),
        )

    def test_with_sections(self):
        self.assertEqual(f"<Article>{ABSTRACT_XML}</Article>", run(ABSTRACT))

    def test_trans_abstracts(self):
        self.assertEqual(
            f"<Article>{ABSTRACT_XML}"
            '<OtherAbstract Language="pt">'
            '<AbstractText Label="RACIONAL">A doença hidática é endêmica.</AbstractText>'
            '<AbstractText Label="MÉTODOS">Drenagem biliar.</AbstractText>'
            "</OtherAbstract>"
            '<OtherAbstract Language="es">Texto.</OtherAbstract>'
            "</Article>",
            run(ABSTRACT + TRANS_ABSTRACT + SIMPLE_TRANS_ABSTRACT),
        )

    def test_without_abstract(self):
        self.assertEqual("<Article/>", run(""))

    def test_without_main_abstract(self):
        self.assertEqual("<Article/>", run(TRANS_ABSTRACT))

    def test_label_without_colon_keeps_last_letter(self):
        self.assertEqual(
            '<Article><Abstract><AbstractText Label="OBJECTIVE">To evaluate.</AbstractText>'
            '<AbstractText Label="MÉTODOS">Estudo.</AbstractText></Abstract></Article>',
            run(
                "<abstract><sec><title>Objective</title><p>To evaluate.</p></sec>"
                "<sec><title>Métodos: </title><p>Estudo.</p></sec></abstract>"
            ),
        )

    def test_sections_without_title(self):
        self.assertEqual(
            "<Article><Abstract>To analyze. A study.</Abstract></Article>",
            run("<abstract><sec><p>To analyze.</p></sec><sec><p>A study.</p></sec></abstract>"),
        )

    def test_trans_abstract_without_lang_is_skipped(self):
        self.assertEqual(
            f'<Article>{ABSTRACT_XML}<OtherAbstract Language="es">Texto.</OtherAbstract></Article>',
            run(ABSTRACT + "<trans-abstract><p>Sem idioma.</p></trans-abstract>" + SIMPLE_TRANS_ABSTRACT),
        )

    def test_typed_trans_abstract_is_skipped(self):
        self.assertEqual(
            f'<Article>{ABSTRACT_XML}<OtherAbstract Language="es">Texto.</OtherAbstract></Article>',
            run(
                ABSTRACT
                + '<trans-abstract xml:lang="es" abstract-type="key-points"><p>Destaques.</p></trans-abstract>'
                + '<trans-abstract xml:lang="es" abstract-type="graphical"><p>Gráfico.</p></trans-abstract>'
                + SIMPLE_TRANS_ABSTRACT
            ),
        )
