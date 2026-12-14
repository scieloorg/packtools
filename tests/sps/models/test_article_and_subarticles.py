from unittest import TestCase

from lxml import etree

from packtools.sps.models.article_and_subarticles import (
    ArticleAndSubArticles,
    Fulltext,
    iter_fulltexts,
)

XML = """
<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article"
    xml:lang="pt" dtd-version="1.1" specific-use="sps-1.9">
  <front>
    <article-meta>
      <article-id pub-id-type="doi">10.1/main</article-id>
      <subj-group><subject>Ciências</subject></subj-group>
    </article-meta>
  </front>
  <body><p><graphic id="g1"/></p></body>
  <back><p><graphic id="g2"/></p></back>
  <sub-article article-type="translation" id="s1" xml:lang="en">
    <front-stub>
      <article-id pub-id-type="doi">10.1/en</article-id>
      <graphic id="g3"/>
    </front-stub>
    <body><p>text</p></body>
    <sub-article article-type="reviewer-report" id="s1-1" xml:lang="en">
      <body><graphic id="g4"/></body>
    </sub-article>
  </sub-article>
  <sub-article article-type="reviewer-report" id="s2" xml:lang="pt">
    <front-stub/>
  </sub-article>
</article>
"""


def xmltree(xml=XML):
    return etree.fromstring(xml.strip()).getroottree()


class ArticleAndSubArticlesTest(TestCase):
    """Membros usados por core, scms-upload e pelos formatos."""

    def setUp(self):
        self.model = ArticleAndSubArticles(xmltree())

    def test_constructor_accepts_keyword(self):
        self.assertEqual("pt", ArticleAndSubArticles(xmltree=xmltree()).main_lang)

    def test_main_attributes(self):
        self.assertEqual("pt", self.model.main_lang)
        self.assertEqual("research-article", self.model.main_article_type)
        self.assertEqual("sps-1.9", self.model.specific_use)
        self.assertEqual("1.1", self.model.dtd_version)

    def test_data(self):
        self.assertEqual(
            [
                {
                    "parent_name": "article",
                    "article_id": None,
                    "article_type": "research-article",
                    "lang": "pt",
                    "doi": "10.1/main",
                },
                {
                    "parent_name": "sub-article",
                    "article_id": "s1",
                    "article_type": "translation",
                    "lang": "en",
                    "doi": "10.1/en",
                },
                {
                    "parent_name": "sub-article",
                    "article_id": "s1-1",
                    "article_type": "reviewer-report",
                    "lang": "en",
                    "doi": None,
                },
                {
                    "parent_name": "sub-article",
                    "article_id": "s2",
                    "article_type": "reviewer-report",
                    "lang": "pt",
                    "doi": None,
                },
            ],
            self.model.data,
        )

    def test_data_without_main_article_type(self):
        model = ArticleAndSubArticles(xmltree('<article xml:lang="pt"/>'))
        self.assertEqual([], model.data)
        self.assertIsNone(model.main_article_type)


class FulltextTest(TestCase):
    def setUp(self):
        self.root = xmltree().getroot()
        self.article = Fulltext(self.root)
        self.translation = Fulltext(self.root.find("sub-article"))

    def test_attributes(self):
        self.assertEqual("article", self.article.tag)
        self.assertIsNone(self.article.id)
        self.assertEqual("pt", self.article.lang)
        self.assertEqual("research-article", self.article.article_type)
        self.assertEqual("research-article", self.article.original_article_type)

    def test_original_article_type_of_translation(self):
        self.assertEqual("translation", self.translation.article_type)
        self.assertEqual("research-article", self.translation.original_article_type)
        given = Fulltext(self.root.find("sub-article"), original_article_type="x")
        self.assertEqual("x", given.original_article_type)

    def test_parts(self):
        self.assertEqual("front", self.article.front.tag)
        self.assertEqual("front-stub", self.translation.front.tag)
        self.assertEqual("body", self.article.body.tag)
        self.assertEqual("back", self.article.back.tag)
        self.assertIsNone(self.translation.back)

    def test_sub_articles(self):
        self.assertEqual(["s1", "s2"], [n.get("id") for n in self.article.sub_articles])
        self.assertEqual(["s1"], [n.get("id") for n in self.article.translations])
        self.assertEqual(["s2"], [n.get("id") for n in self.article.not_translations])
        self.assertEqual([], self.article.responses)

    def test_content_nodes_exclude_sub_articles(self):
        ids = [n.get("id") for n in self.article.content_nodes("graphic")]
        self.assertEqual(["g1", "g2"], ids)
        ids = [n.get("id") for n in self.translation.content_nodes("graphic")]
        self.assertEqual(["g3"], ids)

    def test_attribs(self):
        self.assertEqual(
            {"tag": "sub-article", "id": "s1", "lang": "en", "article_type": "translation"},
            self.translation.attribs,
        )

    def test_attribs_parent_prefixed(self):
        self.assertEqual(
            {
                "parent": "sub-article",
                "parent_id": "s1",
                "parent_lang": "en",
                "parent_article_type": "translation",
                "original_article_type": "research-article",
            },
            self.translation.attribs_parent_prefixed,
        )


class IterFulltextsTest(TestCase):
    def test_all(self):
        ids = [f.id or f.tag for f in iter_fulltexts(xmltree())]
        self.assertEqual(["article", "s1", "s1-1", "s2"], ids)

    def test_translations_only(self):
        ids = [f.id or f.tag for f in iter_fulltexts(xmltree(), translations_only=True)]
        self.assertEqual(["article", "s1"], ids)
