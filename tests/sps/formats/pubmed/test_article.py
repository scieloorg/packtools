import unittest

from lxml import etree as ET

from packtools.sps.formats.pubmed import article
from packtools.sps.models.article_and_subarticles import ArticleAndSubArticles
from packtools.sps.models.article_ids import ArticleIds
from packtools.sps.models.front_articlemeta_issue import ArticleMetaIssue

TITLES = (
    "<front><article-meta><title-group>"
    "<article-title>Dissecção Espontânea da Artéria Coronária</article-title>"
    "</title-group></article-meta></front>"
    '<sub-article article-type="translation" id="TRen" xml:lang="en">'
    "<front-stub><title-group>"
    "<article-title>Spontaneous Coronary Artery Dissection</article-title>"
    "</title-group></front-stub></sub-article>"
)
IDS = (
    '<front><article-meta>'
    '<article-id specific-use="scielo-v3" pub-id-type="publisher-id">5HVjkrtdDn6BmBNP5fxP38p</article-id>'
    '<article-id specific-use="scielo-v2" pub-id-type="publisher-id">S0001-37652022000501309</article-id>'
    '<article-id pub-id-type="other">01309</article-id>'
    '<article-id pub-id-type="doi">10.1590/0001-3765202220201894</article-id>'
    "</article-meta></front>"
)


def add_article_title(xml_pubmed, xml_tree):
    article.add_article_title(xml_pubmed, article.get_title_nodes(xml_tree))


def add_vernacular_title(xml_pubmed, xml_tree):
    titles = article.get_title_nodes(xml_tree)
    article.add_vernacular_title(xml_pubmed, titles, ArticleAndSubArticles(xml_tree).main_lang)


def add_pages(xml_pubmed, xml_tree):
    article.add_pages(xml_pubmed, ArticleMetaIssue(xml_tree))


def add_elocation_ids(xml_pubmed, xml_tree):
    article.add_elocation_ids(xml_pubmed, ArticleIds(xml_tree).data)


def add_languages(xml_pubmed, xml_tree):
    article.add_languages(xml_pubmed, ArticleAndSubArticles(xml_tree).data)


def add_publication_type(xml_pubmed, xml_tree):
    article.add_publication_type(xml_pubmed, ArticleAndSubArticles(xml_tree).main_article_type)


def add_article_id_list(xml_pubmed, xml_tree):
    article.add_article_id_list(xml_pubmed, ArticleIds(xml_tree).data)


def run(add, content="", attribs='article-type="research-article" xml:lang="pt"'):
    xml_tree = ET.fromstring(f"<article {attribs}>{content}</article>")
    xml_pubmed = ET.Element("Article")
    add(xml_pubmed, xml_tree)
    return ET.tostring(xml_pubmed, encoding="unicode")


class TitleTest(unittest.TestCase):
    def test_article_title_is_the_english_title(self):
        self.assertEqual(
            "<Article><ArticleTitle>Spontaneous Coronary Artery Dissection</ArticleTitle></Article>",
            run(add_article_title, TITLES),
        )

    def test_without_english_title(self):
        self.assertEqual("<Article/>", run(add_article_title, TITLES.split("<sub-article")[0]))

    def test_vernacular_title_is_the_main_language_title(self):
        self.assertEqual(
            "<Article><VernacularTitle>Dissecção Espontânea da Artéria Coronária</VernacularTitle></Article>",
            run(add_vernacular_title, TITLES),
        )

    def test_without_vernacular_title(self):
        self.assertEqual("<Article/>", run(add_vernacular_title, ""))

    def test_title_keeps_formatting(self):
        content = TITLES.replace("Spontaneous Coronary", "<italic>Spontaneous</italic> Coronary")
        self.assertEqual(
            "<Article><ArticleTitle><i>Spontaneous</i> Coronary Artery Dissection</ArticleTitle></Article>",
            run(add_article_title, content),
        )


class GetTitleNodesTest(unittest.TestCase):
    def test_titles_by_language(self):
        xml_tree = ET.fromstring(
            '<article xml:lang="pt"><front><article-meta><title-group>'
            "<article-title>Título</article-title>"
            '<trans-title-group xml:lang="es"><trans-title>Título es</trans-title></trans-title-group>'
            "</title-group></article-meta></front>"
            '<sub-article article-type="translation" xml:lang="en"><front-stub><title-group>'
            "<article-title>Title</article-title></title-group></front-stub></sub-article>"
            "</article>"
        )
        nodes = article.get_title_nodes(xml_tree)
        self.assertEqual({"pt": "Título", "es": "Título es", "en": "Title"}, {k: v.text for k, v in nodes.items()})

    def test_title_without_language_is_skipped(self):
        xml_tree = ET.fromstring("<article><front><article-meta><title-group><article-title>T</article-title></title-group></article-meta></front></article>")
        self.assertEqual({}, article.get_title_nodes(xml_tree))


class PagesTest(unittest.TestCase):
    def test_first_page_is_the_elocation_id(self):
        self.assertEqual(
            '<Article><FirstPage LZero="save">e20220291</FirstPage></Article>',
            run(add_pages, "<front><article-meta><elocation-id>e20220291</elocation-id></article-meta></front>"),
        )

    def test_without_elocation_id(self):
        self.assertEqual("<Article/>", run(add_pages, "<front><article-meta/></front>"))

    def test_fpage_and_lpage(self):
        self.assertEqual(
            '<Article><FirstPage LZero="save">206</FirstPage><LastPage>215</LastPage></Article>',
            run(
                add_pages,
                "<front><article-meta><fpage>206</fpage><lpage>215</lpage>"
                "<elocation-id>e1</elocation-id></article-meta></front>",
            ),
        )


class ELocationIdTest(unittest.TestCase):
    def test_pii_and_doi(self):
        self.assertEqual(
            "<Article>"
            '<ELocationID EIdType="pii">S0001-37652022000501309</ELocationID>'
            '<ELocationID EIdType="doi">10.1590/0001-3765202220201894</ELocationID>'
            "</Article>",
            run(add_elocation_ids, IDS),
        )


class LanguagesTest(unittest.TestCase):
    def test_article_and_translation(self):
        self.assertEqual(
            "<Article><Language>PT</Language><Language>EN</Language></Article>",
            run(add_languages, '<sub-article article-type="translation" id="TRen" xml:lang="en"/>'),
        )

    def test_one_language(self):
        self.assertEqual("<Article><Language>PT</Language></Article>", run(add_languages))

    def test_without_language(self):
        self.assertEqual("<Article/>", run(add_languages, attribs='article-type="letter"'))


class PublicationTypeTest(unittest.TestCase):
    def test_publication_type(self):
        self.assertEqual(
            "<Article><PublicationType>Journal Article</PublicationType></Article>",
            run(add_publication_type),
        )

    def test_mapped_publication_types(self):
        for article_type, expected in (
            ("review-article", "Review"),
            ("article-commentary", "Comment"),
            ("correction", "Published Erratum"),
            ("rapid-communication", "Journal Article"),
            ("brief-report", "Journal Article"),
        ):
            with self.subTest(article_type=article_type):
                self.assertEqual(
                    f"<Article><PublicationType>{expected}</PublicationType></Article>",
                    run(add_publication_type, attribs=f'article-type="{article_type}" xml:lang="pt"'),
                )

    def test_article_type_without_equivalent_is_omitted(self):
        for article_type in ("other", "book-review", "obituary"):
            with self.subTest(article_type=article_type):
                self.assertEqual(
                    "<Article/>",
                    run(add_publication_type, attribs=f'article-type="{article_type}" xml:lang="pt"'),
                )

    def test_without_article_type(self):
        self.assertEqual("<Article/>", run(add_publication_type, attribs='xml:lang="pt"'))


class ArticleIdListTest(unittest.TestCase):
    def test_pii_and_doi(self):
        self.assertEqual(
            "<Article><ArticleIdList>"
            '<ArticleId IdType="pii">S0001-37652022000501309</ArticleId>'
            '<ArticleId IdType="doi">10.1590/0001-3765202220201894</ArticleId>'
            "</ArticleIdList></Article>",
            run(add_article_id_list, IDS),
        )

    def test_without_pii(self):
        self.assertEqual(
            '<Article><ArticleIdList><ArticleId IdType="doi">10.1590/x</ArticleId></ArticleIdList></Article>',
            run(add_article_id_list, '<front><article-meta><article-id pub-id-type="doi">10.1590/x</article-id></article-meta></front>'),
        )

    def test_without_doi(self):
        self.assertEqual(
            '<Article><ArticleIdList><ArticleId IdType="pii">S0001</ArticleId></ArticleIdList></Article>',
            run(add_article_id_list, '<front><article-meta><article-id specific-use="scielo-v2">S0001</article-id></article-meta></front>'),
        )

    def test_without_ids(self):
        self.assertEqual("<Article/>", run(add_article_id_list, "<front><article-meta/></front>"))
