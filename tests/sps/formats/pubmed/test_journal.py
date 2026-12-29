import unittest

from lxml import etree as ET

from packtools.sps.formats.pubmed.journal import add_journal
from packtools.sps.models.dates import ArticleDates
from packtools.sps.models.front_articlemeta_issue import ArticleMetaIssue


def journal(front):
    xml_tree = ET.fromstring(
        '<article article-type="research-article" xml:lang="en">'
        f"<front>{front}</front></article>"
    )
    xml_pubmed = ET.Element("Article")
    add_journal(xml_pubmed, xml_tree, ArticleMetaIssue(xml_tree), ArticleDates(xml_tree))
    return ET.tostring(xml_pubmed, encoding="unicode")


JOURNAL_META = (
    "<journal-meta>"
    '<journal-title-group><abbrev-journal-title abbrev-type="publisher">Arq Bras Cir Dig'
    "</abbrev-journal-title></journal-title-group>"
    '<issn pub-type="ppub">0102-6720</issn>'
    '<issn pub-type="epub">2317-6326</issn>'
    "<publisher><publisher-name>Colégio Brasileiro de Cirurgia Digestiva</publisher-name></publisher>"
    "</journal-meta>"
)


class AddJournalTest(unittest.TestCase):
    maxDiff = None

    def test_journal(self):
        article_meta = (
            "<article-meta>"
            '<pub-date publication-format="electronic" date-type="pub">'
            "<day>06</day><month>01</month><year>2023</year></pub-date>"
            "<volume>37</volume><issue>11</issue>"
            "</article-meta>"
        )
        self.assertEqual(
            "<Article><Journal>"
            "<PublisherName>Colégio Brasileiro de Cirurgia Digestiva</PublisherName>"
            "<JournalTitle>Arq Bras Cir Dig</JournalTitle>"
            "<Issn>2317-6326</Issn>"
            "<Volume>37</Volume>"
            "<Issue>11</Issue>"
            '<PubDate PubStatus="epublish"><Year>2023</Year><Month>01</Month><Day>06</Day></PubDate>'
            "</Journal></Article>",
            journal(JOURNAL_META + article_meta),
        )

    def test_issn_ppub_when_there_is_no_epub(self):
        self.assertEqual(
            "<Article><Journal><Issn>0102-6720</Issn></Journal></Article>",
            journal('<journal-meta><issn pub-type="ppub">0102-6720</issn></journal-meta>'),
        )

    def test_pub_date_without_day(self):
        self.assertEqual(
            '<Article><Journal><Volume>37</Volume><PubDate PubStatus="epublish">'
            "<Year>2023</Year><Month>01</Month></PubDate></Journal></Article>",
            journal(
                '<article-meta><pub-date date-type="pub">'
                "<month>01</month><year>2023</year></pub-date><volume>37</volume></article-meta>"
            ),
        )

    def test_without_data(self):
        self.assertEqual(
            "<Article><Journal/></Article>",
            journal("<journal-meta/><article-meta/>"),
        )

    def test_pub_date_from_collection_date_when_there_is_no_epub(self):
        self.assertEqual(
            '<Article><Journal><PubDate PubStatus="ppublish">'
            "<Year>2014</Year><Month>04</Month></PubDate></Journal></Article>",
            journal(
                '<article-meta><pub-date pub-type="epub-ppub">'
                "<month>04</month><year>2014</year></pub-date></article-meta>"
            ),
        )

    def test_ahead_of_print_without_volume_and_issue(self):
        self.assertEqual(
            '<Article><Journal><PubDate PubStatus="aheadofprint">'
            "<Year>2023</Year><Month>01</Month><Day>06</Day></PubDate></Journal></Article>",
            journal(
                '<article-meta><pub-date date-type="pub">'
                "<day>06</day><month>01</month><year>2023</year></pub-date></article-meta>"
            ),
        )

    def test_journal_title_is_the_nlm_title_abbreviation(self):
        self.assertEqual(
            "<Article><Journal><JournalTitle>Rev Saude Publica</JournalTitle></Journal></Article>",
            journal(
                '<journal-meta><journal-id journal-id-type="nlm-ta">Rev Saude Publica</journal-id>'
                '<journal-title-group><abbrev-journal-title abbrev-type="publisher">Rev. Saúde Pública'
                "</abbrev-journal-title></journal-title-group></journal-meta>"
            ),
        )
