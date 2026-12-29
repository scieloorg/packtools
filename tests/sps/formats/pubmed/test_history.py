import unittest

from lxml import etree as ET

from packtools.sps.formats.pubmed.history import add_history
from packtools.sps.models.dates import ArticleDates
from packtools.sps.models.front_articlemeta_issue import ArticleMetaIssue


def history(article_meta):
    xml_tree = ET.fromstring(
        f'<article xml:lang="pt"><front><article-meta>{article_meta}</article-meta></front></article>'
    )
    xml_pubmed = ET.Element("Article")
    add_history(xml_pubmed, ArticleDates(xml_tree), ArticleMetaIssue(xml_tree))
    return ET.tostring(xml_pubmed, encoding="unicode")


class AddHistoryTest(unittest.TestCase):
    maxDiff = None

    def test_received_revised_accepted_publication_and_collection(self):
        self.assertEqual(
            "<Article><History>"
            '<PubDate PubStatus="received"><Year>2021</Year><Month>06</Month><Day>22</Day></PubDate>'
            '<PubDate PubStatus="revised"><Year>2022</Year><Month>03</Month><Day>12</Day></PubDate>'
            '<PubDate PubStatus="accepted"><Year>2022</Year><Month>06</Month><Day>15</Day></PubDate>'
            '<PubDate PubStatus="aheadofprint"><Year>2023</Year><Month>01</Month><Day>09</Day></PubDate>'
            '<PubDate PubStatus="ecollection"><Year>2023</Year></PubDate>'
            "</History></Article>",
            history(
                '<pub-date date-type="pub"><day>09</day><month>01</month><year>2023</year></pub-date>'
                '<pub-date date-type="collection"><year>2023</year></pub-date>'
                "<history>"
                '<date date-type="received"><day>22</day><month>06</month><year>2021</year></date>'
                '<date date-type="rev-recd"><day>12</day><month>03</month><year>2022</year></date>'
                '<date date-type="accepted"><day>15</day><month>06</month><year>2022</year></date>'
                "</history>"
            ),
        )

    def test_without_dates_history_is_empty(self):
        self.assertEqual("<Article><History/></Article>", history(""))

    def test_publication_in_issue_is_epublish(self):
        self.assertEqual(
            "<Article><History>"
            '<PubDate PubStatus="epublish"><Year>2023</Year><Month>01</Month><Day>09</Day></PubDate>'
            "</History></Article>",
            history(
                "<volume>10</volume>"
                '<pub-date date-type="pub"><day>09</day><month>01</month><year>2023</year></pub-date>'
            ),
        )
