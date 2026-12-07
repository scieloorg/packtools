from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.journal import add_journal_issue, add_journal_metadata
from packtools.sps.models.dates import ArticleDates


def article(article_meta="", journal_meta=""):
    return ET.fromstring(
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="en">'
        f"<front><journal-meta>{journal_meta}</journal-meta>"
        f"<article-meta>{article_meta}</article-meta></front>"
        "</article>"
    )


def journal_issue(article_meta):
    xml_tree = article(article_meta=article_meta)
    return ET.tostring(
        add_journal_issue(ET.Element("journal"), xml_tree, ArticleDates(xml_tree)), encoding="unicode"
    )


PUB_DATE = (
    '<pub-date date-type="pub" publication-format="electronic">'
    "<day>13</day><month>5</month><year>2022</year></pub-date>"
)
COLLECTION_DATE = (
    '<pub-date date-type="collection" publication-format="electronic">'
    "<year>2021</year></pub-date>"
)


class AddJournalMetadataTest(TestCase):
    def test_add_journal_metadata(self):
        xml_tree = article(
            journal_meta=(
                "<journal-title-group>"
                "<journal-title>Revista da Escola de Enfermagem da USP</journal-title>"
                '<abbrev-journal-title abbrev-type="publisher">Rev. esc. enferm. USP</abbrev-journal-title>'
                "</journal-title-group>"
                '<issn pub-type="ppub">0080-6234</issn>'
                '<issn pub-type="epub">1980-220X</issn>'
            )
        )
        journal = ET.Element("journal")
        metadata = add_journal_metadata(journal, xml_tree)
        self.assertIs(metadata, journal[0])
        self.assertEqual(
            "<journal_metadata>"
            "<full_title>Revista da Escola de Enfermagem da USP</full_title>"
            "<abbrev_title>Rev. esc. enferm. USP</abbrev_title>"
            '<issn media_type="electronic">1980-220X</issn>'
            '<issn media_type="print">0080-6234</issn>'
            "</journal_metadata>",
            ET.tostring(metadata, encoding="unicode"),
        )

    def test_add_journal_metadata_without_optional_values(self):
        xml_tree = article(
            journal_meta="<journal-title-group><journal-title>Revista</journal-title></journal-title-group>"
        )
        metadata = add_journal_metadata(ET.Element("journal"), xml_tree)
        self.assertEqual(
            "<journal_metadata><full_title>Revista</full_title></journal_metadata>",
            ET.tostring(metadata, encoding="unicode"),
        )


class AddJournalIssueTest(TestCase):
    def test_add_journal_issue_uses_collection_date(self):
        self.assertEqual(
            "<journal_issue>"
            '<publication_date media_type="online"><year>2021</year></publication_date>'
            "<journal_volume><volume>56</volume></journal_volume>"
            "<issue>4</issue>"
            "</journal_issue>",
            journal_issue(PUB_DATE + COLLECTION_DATE + "<volume>56</volume><issue>4</issue>"),
        )

    def test_add_journal_issue_falls_back_to_article_date(self):
        self.assertEqual(
            "<journal_issue>"
            '<publication_date media_type="online">'
            "<month>05</month><day>13</day><year>2022</year>"
            "</publication_date>"
            "<journal_volume><volume>56</volume></journal_volume>"
            "</journal_issue>",
            journal_issue(PUB_DATE + "<volume>56</volume>"),
        )

    def test_add_journal_issue_without_volume_and_issue(self):
        self.assertEqual(
            "<journal_issue>"
            '<publication_date media_type="online"><year>2021</year></publication_date>'
            "</journal_issue>",
            journal_issue(COLLECTION_DATE),
        )

    def test_add_journal_issue_with_supplement(self):
        self.assertEqual(
            "<journal_issue>"
            '<publication_date media_type="online"><year>2021</year></publication_date>'
            "<journal_volume><volume>56</volume></journal_volume>"
            "<issue>4</issue>"
            "<special_numbering>suppl 1</special_numbering>"
            "</journal_issue>",
            journal_issue(COLLECTION_DATE + "<volume>56</volume><issue>4 suppl 1</issue>"),
        )

    def test_add_journal_issue_with_supplement_without_number(self):
        self.assertEqual(
            "<journal_issue>"
            '<publication_date media_type="online"><year>2021</year></publication_date>'
            "<special_numbering>suppl</special_numbering>"
            "</journal_issue>",
            journal_issue(COLLECTION_DATE + "<issue>suppl</issue>"),
        )
