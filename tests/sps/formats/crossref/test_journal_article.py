from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.journal_article import access_indicators, add_journal_articles, texts
from packtools.sps.models.dates import ArticleDates

AI = "{http://www.crossref.org/AccessIndicators.xsd}"
REL = "{http://www.crossref.org/relations.xsd}"
FR = "{http://www.crossref.org/fundref.xsd}"

XML = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">'
    "<front><article-meta>"
    '<article-id specific-use="scielo-v2" pub-id-type="publisher-id">S0103-21002017000400333</article-id>'
    '<article-id specific-use="scielo-v3" pub-id-type="publisher-id">ZDnTXy9ZRKhSDdtF6BXvVxR</article-id>'
    '<article-id pub-id-type="doi">10.1590/1982-0194201700050</article-id>'
    "<title-group><article-title>Título em <italic>português</italic></article-title></title-group>"
    "<contrib-group>"
    '<contrib contrib-type="author"><name><surname>Silva</surname><given-names>Ana</given-names></name></contrib>'
    "</contrib-group>"
    '<pub-date date-type="pub" publication-format="electronic"><day>13</day><month>05</month><year>2018</year></pub-date>'
    '<pub-date date-type="collection" publication-format="electronic"><year>2017</year></pub-date>'
    "<fpage>333</fpage><lpage>342</lpage><page-range>333-338, 340-342</page-range>"
    "<history>"
    '<date date-type="received"><day>02</day><month>01</month><year>2017</year></date>'
    '<date date-type="accepted"><day>20</day><month>3</month><year>2017</year></date>'
    "</history>"
    "<permissions>"
    '<license license-type="open-access" xlink:href="https://creativecommons.org/licenses/by/4.0/" xml:lang="pt">'
    "<license-p>CC BY</license-p></license>"
    "</permissions>"
    "<abstract><p>Resumo.</p></abstract>"
    "</article-meta></front>"
    '<sub-article article-type="translation" id="s1" xml:lang="en">'
    "<front-stub>"
    '<article-id pub-id-type="doi">10.1590/1982-0194201700050.en</article-id>'
    "<title-group><article-title>Title in English</article-title></title-group>"
    "</front-stub>"
    "</sub-article>"
    '<sub-article article-type="translation" id="s2" xml:lang="es">'
    "<front-stub><title-group><article-title>Título en español</article-title></title-group></front-stub>"
    "</sub-article>"
    '<sub-article article-type="reviewer-report" id="s3" xml:lang="pt"><front-stub/></sub-article>'
    "</article>"
)


def tostring(node):
    return ET.tostring(node, encoding="unicode")


class TextsTest(TestCase):
    def test_article_and_translations_with_doi(self):
        self.assertEqual(
            [("pt", "10.1590/1982-0194201700050"), ("en", "10.1590/1982-0194201700050.en")],
            [(item["lang"], item["doi"]) for item in texts(ET.fromstring(XML))],
        )


class AccessIndicatorsTest(TestCase):
    def test_access_indicators(self):
        program = access_indicators(ET.fromstring(XML))
        self.assertEqual("AccessIndicators", program.get("name"))
        self.assertEqual(
            [
                (f"{AI}free_to_read", None, None),
                (f"{AI}license_ref", "vor", "https://creativecommons.org/licenses/by/4.0/"),
                (f"{AI}license_ref", "am", "https://creativecommons.org/licenses/by/4.0/"),
                (f"{AI}license_ref", "tdm", "https://creativecommons.org/licenses/by/4.0/"),
            ],
            [(e.tag, e.get("applies_to"), e.text) for e in program],
        )

    def test_without_license(self):
        program = access_indicators(ET.fromstring('<article><front><article-meta/></front></article>'))
        self.assertEqual([f"{AI}free_to_read"], [e.tag for e in program])


class AddJournalArticlesTest(TestCase):
    def setUp(self):
        xml_tree = ET.fromstring(XML)
        self.journal = ET.Element("journal")
        add_journal_articles(self.journal, xml_tree, ArticleDates(xml_tree), {})
        self.pt, self.en = self.journal.findall("journal_article")

    def test_one_journal_article_per_text_with_doi(self):
        self.assertEqual(
            [{"language": "pt", "publication_type": "full_text"}, {"language": "en", "publication_type": "full_text"}],
            [dict(item.attrib) for item in self.journal],
        )

    def test_children_in_schema_order(self):
        self.assertEqual(
            [
                "titles", "titles", "titles", "contributors", "{http://www.ncbi.nlm.nih.gov/JATS1}abstract",
                "publication_date", "acceptance_date", "pages", "publisher_item", f"{AI}program", f"{REL}program", "doi_data",
            ],
            [child.tag for child in self.pt],
        )

    def test_titles(self):
        self.assertEqual("<titles><title>Título em português</title></titles>", tostring(self.pt.find("titles")))
        self.assertEqual(
            "<titles><title>Title in English</title>"
            '<original_language_title language="pt">Título em português</original_language_title>'
            "</titles>",
            tostring(self.en.find("titles")),
        )

    def test_titles_in_other_languages(self):
        self.assertEqual(
            ["<titles><title>Title in English</title></titles>", "<titles><title>Título en español</title></titles>"],
            [tostring(node) for node in self.pt.findall("titles")[1:]],
        )
        self.assertEqual(
            ["<titles><title>Título en español</title></titles>"],
            [tostring(node) for node in self.en.findall("titles")[1:]],
        )

    def test_acceptance_date(self):
        self.assertEqual(
            "<acceptance_date><month>03</month><day>20</day><year>2017</year></acceptance_date>",
            tostring(self.en.find("acceptance_date")),
        )

    def test_publication_date_is_the_article_date(self):
        self.assertEqual(
            '<publication_date media_type="online"><month>05</month><day>13</day><year>2018</year></publication_date>',
            tostring(self.en.find("publication_date")),
        )

    def test_pages_and_publisher_item_in_every_journal_article(self):
        for journal_article in (self.pt, self.en):
            self.assertEqual(
                "<pages><first_page>333</first_page><last_page>342</last_page>"
                "<other_pages>333-338, 340-342</other_pages></pages>",
                tostring(journal_article.find("pages")),
            )
            self.assertEqual(
                "<publisher_item>"
                '<identifier id_type="pii">S0103-21002017000400333</identifier>'
                '<identifier id_type="other">ZDnTXy9ZRKhSDdtF6BXvVxR</identifier>'
                "</publisher_item>",
                tostring(journal_article.find("publisher_item")),
            )

    def test_translation_relations(self):
        def relation(journal_article):
            item = journal_article.find(f"{REL}program/{REL}related_item")
            node = item.find(f"{REL}intra_work_relation")
            return item.findtext(f"{REL}description"), node.get("relationship-type"), node.text

        self.assertEqual(
            ("Title in English", "hasTranslation", "10.1590/1982-0194201700050.en"), relation(self.pt)
        )
        self.assertEqual(
            ("Título em português", "isTranslationOf", "10.1590/1982-0194201700050"), relation(self.en)
        )

    def test_doi_data(self):
        self.assertEqual("10.1590/1982-0194201700050.en", self.en.findtext("doi_data/doi"))
        self.assertTrue(self.en.findtext("doi_data/resource").endswith("tlng=en"))

    def test_doi_data_urls_from_data(self):
        xml_tree = ET.fromstring(XML)
        journal = ET.Element("journal")
        data = {"resource_url": "https://www.scielo.br/j/ape/a/{pid_v3}/?lang={lang}"}
        add_journal_articles(journal, xml_tree, ArticleDates(xml_tree), data)
        self.assertEqual(
            ["https://www.scielo.br/j/ape/a/ZDnTXy9ZRKhSDdtF6BXvVxR/?lang=pt", "https://www.scielo.br/j/ape/a/ZDnTXy9ZRKhSDdtF6BXvVxR/?lang=en"],
            [item.findtext("doi_data/resource") for item in journal],
        )


class CrossmarkInJournalArticleTest(TestCase):
    def test_access_indicators_go_inside_crossmark(self):
        xml = XML.replace(
            "<fpage>",
            '<related-article related-article-type="corrected-article" '
            'xlink:href="10.1590/errata" ext-link-type="doi"/><fpage>',
        )
        xml_tree = ET.fromstring(xml)
        journal = ET.Element("journal")
        add_journal_articles(journal, xml_tree, ArticleDates(xml_tree), {"crossmark_policy": "10.1590/policy"})
        for journal_article in journal:
            self.assertEqual(
                ["publisher_item", "crossmark", f"{REL}program", "doi_data"],
                [child.tag for child in journal_article][-4:],
            )
            self.assertIsNotNone(journal_article.find(f"crossmark/custom_metadata/{AI}program"))


class CitationListInJournalArticleTest(TestCase):
    def test_citation_list_after_doi_data(self):
        xml = XML.replace(
            '<sub-article article-type="translation" id="s1"',
            '<back><ref-list><ref id="B1"><mixed-citation>Ref.</mixed-citation>'
            '<element-citation publication-type="journal"><source>S</source></element-citation>'
            '</ref></ref-list></back><sub-article article-type="translation" id="s1"',
            1,
        )
        xml_tree = ET.fromstring(xml)
        journal = ET.Element("journal")
        add_journal_articles(journal, xml_tree, ArticleDates(xml_tree), {})
        for journal_article in journal:
            self.assertEqual(["doi_data", "citation_list"], [child.tag for child in journal_article][-2:])


class FundingInJournalArticleTest(TestCase):
    FUNDING = (
        "<funding-group><award-group>"
        "<funding-source>CNPq</funding-source><award-id>124647/2010-3</award-id>"
        "</award-group></funding-group>"
    )

    def journal(self, xml, data):
        xml_tree = ET.fromstring(xml)
        journal = ET.Element("journal")
        add_journal_articles(journal, xml_tree, ArticleDates(xml_tree), data)
        return journal

    def test_fundref_before_access_indicators(self):
        for journal_article in self.journal(XML.replace("<permissions>", self.FUNDING + "<permissions>"), {}):
            tags = [child.tag for child in journal_article]
            start = tags.index("publisher_item")
            self.assertEqual(["publisher_item", f"{FR}program", f"{AI}program"], tags[start:start + 3])

    def test_fundref_inside_crossmark(self):
        xml = XML.replace(
            "<fpage>",
            '<related-article related-article-type="corrected-article" '
            'xlink:href="10.1590/errata" ext-link-type="doi"/><fpage>',
        ).replace("<permissions>", self.FUNDING + "<permissions>")
        for journal_article in self.journal(xml, {"crossmark_policy": "10.1590/policy"}):
            self.assertEqual(
                ["assertion", f"{FR}program", f"{AI}program"],
                list(dict.fromkeys(child.tag for child in journal_article.find("crossmark/custom_metadata"))),
            )


class RelatedArticlesInJournalArticleTest(TestCase):
    def test_related_items_only_in_the_main_journal_article(self):
        xml = XML.replace(
            "<fpage>",
            '<related-article related-article-type="preprint" '
            'xlink:href="10.1590/preprint" ext-link-type="doi"/><fpage>',
        )
        xml_tree = ET.fromstring(xml)
        journal = ET.Element("journal")
        add_journal_articles(journal, xml_tree, ArticleDates(xml_tree), {})
        pt, en = journal

        def relations(journal_article):
            return [
                (node.get("relationship-type"), node.text)
                for node in journal_article.findall(f"{REL}program/{REL}related_item/*")
                if node.tag != f"{REL}description"
            ]

        self.assertEqual(
            [("hasTranslation", "10.1590/1982-0194201700050.en"), ("hasPreprint", "10.1590/preprint")],
            relations(pt),
        )
        self.assertEqual([("isTranslationOf", "10.1590/1982-0194201700050")], relations(en))
