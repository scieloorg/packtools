from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.journal import add_journal_issue, add_journal_metadata


def article(article_meta="", journal_meta=""):
    return ET.fromstring(
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="en">'
        f"<front><journal-meta>{journal_meta}</journal-meta>"
        f"<article-meta>{article_meta}</article-meta></front>"
        "</article>"
    )


def tostring(node):
    return ET.tostring(node, encoding="unicode")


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
            tostring(metadata),
        )


class AddJournalIssueTest(TestCase):
    def test_add_journal_issue(self):
        xml_tree = article(
            article_meta=(
                '<pub-date date-type="pub" publication-format="electronic">'
                "<day>13</day><month>05</month><year>2022</year></pub-date>"
                '<pub-date date-type="collection" publication-format="electronic">'
                "<year>2021</year></pub-date>"
                "<volume>56</volume><issue>4</issue>"
            )
        )
        journal_issue = add_journal_issue(ET.Element("journal"), xml_tree)
        self.assertEqual(
            "<journal_issue>"
            '<publication_date media_type="online"><year>2022</year></publication_date>'
            "<journal_volume><volume>56</volume><issue>4</issue></journal_volume>"
            "</journal_issue>",
            tostring(journal_issue),
        )

    def test_add_journal_issue_without_pub_date(self):
        xml_tree = article(article_meta="<volume>56</volume>")
        journal_issue = add_journal_issue(ET.Element("journal"), xml_tree)
        self.assertEqual(
            "<journal_issue>"
            "<journal_volume><volume>56</volume><issue/></journal_volume>"
            "</journal_issue>",
            tostring(journal_issue),
        )
