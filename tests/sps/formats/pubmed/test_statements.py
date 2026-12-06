import unittest

from lxml import etree as ET

from packtools.sps.formats.pubmed.statements import add_coi_statement, add_copyright_information


def run(add, content):
    xml_tree = ET.fromstring(f'<article xml:lang="pt">{content}</article>')
    xml_pubmed = ET.Element("Article")
    add(xml_pubmed, xml_tree)
    return ET.tostring(xml_pubmed, encoding="unicode")


class AddCopyrightInformationTest(unittest.TestCase):
    def test_copyright_statement(self):
        self.assertEqual(
            "<Article><CopyrightInformation>© 2018 Sociedade Brasileira de Anestesiologia"
            "</CopyrightInformation></Article>",
            run(
                add_copyright_information,
                "<front><article-meta><permissions><copyright-statement>© 2018 Sociedade "
                "<italic>Brasileira</italic> de Anestesiologia</copyright-statement>"
                "</permissions></article-meta></front>",
            ),
        )

    def test_without_copyright_statement(self):
        self.assertEqual("<Article/>", run(add_copyright_information, "<front><article-meta/></front>"))


class AddCoiStatementTest(unittest.TestCase):
    def test_conflict_in_author_notes(self):
        self.assertEqual(
            "<Article><CoiStatement>Os autores declaram não haver conflitos de interesse."
            "</CoiStatement></Article>",
            run(
                add_coi_statement,
                '<front><article-meta><author-notes><fn fn-type="conflict"><label>Conflito</label>'
                "<p>Os autores declaram não haver conflitos de interesse.</p></fn>"
                "</author-notes></article-meta></front>",
            ),
        )

    def test_coi_statement_in_back(self):
        self.assertEqual(
            "<Article><CoiStatement>None.</CoiStatement></Article>",
            run(add_coi_statement, '<back><fn-group><fn fn-type="coi-statement"><p>None.</p></fn></fn-group></back>'),
        )

    def test_sub_article_note_is_ignored(self):
        self.assertEqual(
            "<Article/>",
            run(
                add_coi_statement,
                '<sub-article article-type="translation" xml:lang="en"><front-stub><author-notes>'
                '<fn fn-type="conflict"><p>None.</p></fn></author-notes></front-stub></sub-article>',
            ),
        )
