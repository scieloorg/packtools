import os
import unittest

from lxml import etree as ET

from packtools.sps import i18n
from packtools.sps.formats.pubmed import MissingRequiredElementError, pipeline_pubmed

SAMPLE = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "samples", "0034-8910-rsp-48-2-0249.xml"
)
# filhos de <Article>, na ordem da DTD PubMed 3.0
ARTICLE_CHILDREN = (
    "Journal", "Replaces", "ArticleTitle", "VernacularTitle", "FirstPage", "LastPage",
    "ELocationID", "Language", "AuthorList", "GroupList", "PublicationType",
    "ArticleIdList", "History", "Abstract", "OtherAbstract", "CopyrightInformation",
    "CoiStatement", "ObjectList", "ReferenceList", "ArchiveCopySource",
)


class PipelinePubmedTest(unittest.TestCase):
    def setUp(self):
        self.output = pipeline_pubmed(ET.parse(SAMPLE))

    def test_returns_article_set_with_doctype(self):
        self.assertTrue(
            self.output.startswith(
                '<!DOCTYPE ArticleSet PUBLIC "-//NLM//DTD PubMed 3.0//EN" '
                '"https://dtd.nlm.nih.gov/ncbi/pubmed/in/PubMed.dtd">\n<ArticleSet>\n  <Article>\n'
            )
        )

    def test_article_children_follow_dtd_order(self):
        tags = [node.tag for node in ET.fromstring(self.output.encode("utf-8")).find("Article")]
        self.assertIn("Abstract", tags)
        self.assertIn("ReferenceList", tags)
        self.assertEqual(tags, sorted(tags, key=ARTICLE_CHILDREN.index))

    def test_without_pretty_print(self):
        output = pipeline_pubmed(ET.parse(SAMPLE), pretty_print=False)
        self.assertIn("<ArticleSet><Article><Journal>", output)


class VernacularTitleTest(unittest.TestCase):
    def article(self, lang):
        xml_tree = ET.fromstring(
            f'<article article-type="research-article" xml:lang="{lang}"><front>'
            "<journal-meta><journal-title-group>"
            '<abbrev-journal-title abbrev-type="publisher">Rev</abbrev-journal-title>'
            '</journal-title-group><issn pub-type="epub">1234-5678</issn>'
            "<publisher><publisher-name>Editora</publisher-name></publisher></journal-meta>"
            '<article-meta><pub-date date-type="pub"><year>2023</year></pub-date>'
            "<title-group><article-title>Título</article-title>"
            '<trans-title-group xml:lang="en"><trans-title>Title</trans-title></trans-title-group>'
            "</title-group></article-meta></front></article>"
        )
        return ET.fromstring(pipeline_pubmed(xml_tree).encode("utf-8")).find("Article")

    def test_main_language_is_not_english(self):
        article = self.article("pt")
        self.assertEqual("Title", article.findtext("ArticleTitle"))
        self.assertEqual("Título", article.findtext("VernacularTitle"))

    def test_main_language_is_english(self):
        self.assertIsNone(self.article("en").find("VernacularTitle"))


class RequiredJournalDataTest(unittest.TestCase):
    def tearDown(self):
        i18n.set_locale("en")

    def generate_without(self, *tags):
        xml_tree = ET.parse(SAMPLE)
        for tag in tags:
            for node in xml_tree.findall(f".//front//{tag}"):
                node.getparent().remove(node)
        return pipeline_pubmed(xml_tree)

    def test_each_missing_element(self):
        for tag in ("publisher-name", "abbrev-journal-title", "issn", "pub-date"):
            with self.subTest(tag=tag):
                with self.assertRaises(MissingRequiredElementError) as raised:
                    # journal-id: o título também pode vir do nlm-ta
                    self.generate_without(tag, "journal-id")
                self.assertEqual([f"<{tag}>"], raised.exception.missing)

    def test_all_missing_elements_are_reported_at_once(self):
        with self.assertRaises(MissingRequiredElementError) as raised:
            self.generate_without("publisher", "issn")
        self.assertEqual(["<publisher-name>", "<issn>"], raised.exception.missing)
        self.assertIn("<publisher-name>, <issn>", str(raised.exception))

    def test_message_is_translated(self):
        for lang, expected in (
            ("pt_BR", "O arquivo PubMed não foi gerado"),
            ("es", "El archivo PubMed no se generó"),
        ):
            with self.subTest(lang=lang):
                i18n.set_locale(lang)
                with self.assertRaisesRegex(MissingRequiredElementError, f"^{expected}.*<issn>"):
                    self.generate_without("issn")
