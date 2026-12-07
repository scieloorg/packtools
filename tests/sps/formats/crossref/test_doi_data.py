from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.doi_data import add_doi_data, urls

DOI = "10.1590/1982-0194201700050"
PID = "S0103-21002017000400333"


def doi_data(data=None):
    journal_article = ET.Element("journal_article")
    add_doi_data(journal_article, DOI, PID, "pt", data, "ZDnTXy9ZRKhSDdtF6BXvVxR")
    return ET.tostring(journal_article, encoding="unicode")


class UrlsTest(TestCase):
    def test_default_urls(self):
        self.assertEqual(
            {
                "resource_url": f"http://www.scielo.br/scielo.php?script=sci_arttext&pid={PID}&tlng=pt",
                "pdf_url": f"http://www.scielo.br/scielo.php?script=sci_pdf&pid={PID}&tlng=pt",
                "xml_url": None,
            },
            urls({}, pid=PID, pid_v3=None, lang="pt", doi=DOI),
        )

    def test_urls_from_data(self):
        data = {
            "resource_url": "https://www.scielo.br/j/ape/a/{pid_v3}/?lang={lang}",
            "pdf_url": "https://www.scielo.br/j/ape/a/{pid_v3}/?format=pdf&lang={lang}",
            "xml_url": "https://www.scielo.br/j/ape/a/{pid_v3}/?format=xml&lang={lang}",
        }
        self.assertEqual(
            {
                "resource_url": "https://www.scielo.br/j/ape/a/V3/?lang=en",
                "pdf_url": "https://www.scielo.br/j/ape/a/V3/?format=pdf&lang=en",
                "xml_url": "https://www.scielo.br/j/ape/a/V3/?format=xml&lang=en",
            },
            urls(data, pid=PID, pid_v3="V3", lang="en", doi=DOI),
        )


class AddDoiDataTest(TestCase):
    def test_add_doi_data(self):
        pdf = f"http://www.scielo.br/scielo.php?script=sci_pdf&amp;pid={PID}&amp;tlng=pt"
        self.assertEqual(
            "<journal_article><doi_data>"
            f"<doi>{DOI}</doi>"
            f"<resource>http://www.scielo.br/scielo.php?script=sci_arttext&amp;pid={PID}&amp;tlng=pt</resource>"
            '<collection property="crawler-based"><item crawler="iParadigms">'
            f"<resource>{pdf}</resource>"
            "</item></collection>"
            '<collection property="text-mining"><item>'
            f'<resource mime_type="application/pdf" content_version="vor">{pdf}</resource>'
            "</item></collection>"
            "</doi_data></journal_article>",
            doi_data(),
        )

    def test_add_doi_data_with_urls_from_data(self):
        data = {
            "resource_url": "https://www.scielo.br/j/ape/a/{pid_v3}/?lang={lang}",
            "pdf_url": "https://www.scielo.br/j/ape/a/{pid_v3}/?format=pdf&lang={lang}",
            "xml_url": "https://www.scielo.br/j/ape/a/{pid_v3}/?format=xml&lang={lang}",
        }
        url = "https://www.scielo.br/j/ape/a/ZDnTXy9ZRKhSDdtF6BXvVxR/"
        self.assertEqual(
            "<journal_article><doi_data>"
            f"<doi>{DOI}</doi>"
            f"<resource>{url}?lang=pt</resource>"
            '<collection property="crawler-based"><item crawler="iParadigms">'
            f"<resource>{url}?format=pdf&amp;lang=pt</resource>"
            "</item></collection>"
            '<collection property="text-mining">'
            f'<item><resource mime_type="application/pdf" content_version="vor">{url}?format=pdf&amp;lang=pt</resource></item>'
            f'<item><resource mime_type="application/xml" content_version="vor">{url}?format=xml&amp;lang=pt</resource></item>'
            "</collection>"
            "</doi_data></journal_article>",
            doi_data(data),
        )
