from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.doi_data import add_doi_data


class AddDoiDataTest(TestCase):
    def test_add_doi_data(self):
        journal_article = ET.Element("journal_article")
        add_doi_data(journal_article, "10.1590/1982-0194201700050", "S0103-21002017000400333", "pt")
        self.assertEqual(
            "<journal_article><doi_data>"
            "<doi>10.1590/1982-0194201700050</doi>"
            "<resource>http://www.scielo.br/scielo.php?script=sci_arttext&amp;pid=S0103-21002017000400333&amp;tlng=pt</resource>"
            '<collection property="crawler-based"><item crawler="iParadigms">'
            "<resource>http://www.scielo.br/scielo.php?script=sci_pdf&amp;pid=S0103-21002017000400333&amp;tlng=pt</resource>"
            "</item></collection>"
            "</doi_data></journal_article>",
            ET.tostring(journal_article, encoding="unicode"),
        )
