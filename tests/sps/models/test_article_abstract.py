from unittest import TestCase

from lxml import etree as ET

from packtools.sps.models import article_abstract
from packtools.sps.models.article_abstract import ArticleAbstract


XML = """
<article article-type="research-article" xml:lang="en">
<front><article-meta>
<abstract>
    <title>Abstract</title>
    <sec><title>Objective</title> <p>To <bold>examine</bold> it.</p></sec>
    <sec><title>Design</title> <p>Systematic <italic>review</italic>.</p></sec>
</abstract>
<trans-abstract xml:lang="pt"><title>Resumo</title> <p>Texto <italic>pt</italic>.</p></trans-abstract>
<abstract abstract-type="key-points"><title>Highlights</title><p>H1</p></abstract>
</article-meta></front>
<sub-article article-type="translation" id="01" xml:lang="es">
    <front-stub><abstract><title>Resumen</title> <p>Texto es.</p></abstract></front-stub>
</sub-article>
<sub-article article-type="translation" id="02" xml:lang="fr">
    <front-stub><abstract><title>Résumé</title><p>Texte fr.</p></abstract></front-stub>
</sub-article>
</article>
"""

EN_PLAIN = "Abstract Objective To examine it. Design Systematic review ."


class ArticleAbstractTest(TestCase):
    """Contrato do core: ArticleAbstract(xmltree=), configure(tags_to_convert_to_html=), get_abstracts()."""

    def setUp(self):
        self.abstract = ArticleAbstract(xmltree=ET.fromstring(XML))
        self.abstract.configure(tags_to_convert_to_html={"bold": "b", "italic": "i"})

    def test_get_abstracts(self):
        items = list(self.abstract.get_abstracts())
        self.assertEqual(["en", "es", "fr", "pt"], [i["lang"] for i in items])
        self.assertEqual({"lang", "plain_text", "html_text"}, set(items[0]))
        self.assertEqual(
            "Abstract Objective To <b>examine</b> it. Design Systematic <i>review</i>.",
            items[0]["html_text"],
        )
        self.assertEqual("Resumo Texto pt.", items[3]["plain_text"])
        self.assertEqual("Resumo Texto <i>pt</i>.", items[3]["html_text"])

    def test_each_sub_article_gets_its_own_abstract(self):
        items = list(self.abstract.get_abstracts())
        self.assertEqual("Resumen Texto es.", items[1]["plain_text"])
        self.assertEqual(("fr", "RésuméTexte fr."), (items[2]["lang"], items[2]["plain_text"]))

    def test_sub_article_without_abstract_is_skipped(self):
        xml = (
            '<article xml:lang="en"><front><article-meta><abstract><p>A</p></abstract></article-meta></front>'
            '<sub-article article-type="translation" xml:lang="pt"><front-stub/></sub-article>'
            '<sub-article article-type="translation" xml:lang="es">'
            '<front-stub><abstract><p>R</p></abstract></front-stub></sub-article></article>'
        )
        items = list(ArticleAbstract(xmltree=ET.fromstring(xml)).get_abstracts())
        self.assertEqual([("en", "A"), ("es", "R")], [(i["lang"], i["plain_text"]) for i in items])

    def test_get_abstracts_by_lang(self):
        result = self.abstract.get_abstracts_by_lang()
        self.assertEqual(["en", "es", "fr", "pt"], list(result))
        self.assertEqual("pt", result["pt"]["lang"])

    def test_no_abstract(self):
        xmltree = ET.fromstring('<article xml:lang="en"><front><article-meta/></front></article>')
        self.assertEqual([], list(ArticleAbstract(xmltree=xmltree).get_abstracts()))


class FormatsAbstractTest(TestCase):
    """Funções usadas pelos formatos (crossref, pubmed, oai_dc, am)."""

    def setUp(self):
        self.xmltree = ET.fromstring(XML)

    def test_get_main_abstract_structured(self):
        self.assertEqual(
            {
                "lang": "en",
                "abstract": {
                    "title": "Abstract",
                    "lang": "en",
                    "sections": [
                        {"title": "Objective", "p": "To examine it."},
                        {"title": "Design", "p": "Systematic review."},
                    ],
                },
            },
            article_abstract.get_main_abstract(self.xmltree),
        )

    def test_get_main_abstract_inline(self):
        self.assertEqual(
            {"lang": "en", "abstract": EN_PLAIN},
            article_abstract.get_main_abstract(self.xmltree, style="inline"),
        )

    def test_get_main_abstract_none(self):
        xmltree = ET.fromstring('<article xml:lang="en"><front><article-meta/></front></article>')
        self.assertIsNone(article_abstract.get_main_abstract(xmltree))
        self.assertEqual([None], list(article_abstract.get_abstracts(xmltree)))
        self.assertEqual({}, article_abstract.get_abstracts_by_lang(xmltree))

    def test_get_abstracts_structured(self):
        items = list(article_abstract.get_abstracts(self.xmltree))
        self.assertEqual(["en", "pt", "es", "fr"], [i["lang"] for i in items])
        self.assertEqual(
            {"title": "Resumo", "lang": "pt", "p": "Texto pt."}, items[1]["abstract"]
        )
        self.assertEqual(
            {"title": "Résumé", "lang": "fr", "p": "Texte fr."}, items[3]["abstract"]
        )

    def test_get_abstracts_by_lang_inline(self):
        self.assertEqual(
            {
                "en": EN_PLAIN,
                "pt": "Resumo Texto pt .",
                "es": "Resumen Texto es.",
                "fr": "Résumé Texte fr.",
            },
            article_abstract.get_abstracts_by_lang(self.xmltree, style="inline"),
        )
