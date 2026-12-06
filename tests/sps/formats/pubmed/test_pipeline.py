import os
import unittest

from lxml import etree as ET

from packtools.sps.formats.pubmed import pipeline_pubmed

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
                '<!DOCTYPE ArticleSet PUBLIC "-//NLM//DTD PubMed 2.8//EN" '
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
            f'<article article-type="research-article" xml:lang="{lang}"><front><article-meta>'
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
