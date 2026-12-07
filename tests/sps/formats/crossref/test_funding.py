from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.funding import funding

FR = "{http://www.crossref.org/fundref.xsd}"

XML = (
    '<article xml:lang="pt"><front><article-meta>'
    "<funding-group>"
    "<award-group>"
    "<funding-source>Conselho Nacional de <italic>Desenvolvimento</italic></funding-source>"
    "<award-id>124647/2010-3</award-id>"
    "<award-id>200741/2011-0</award-id>"
    "</award-group>"
    "<award-group><funding-source>FAPESP</funding-source></award-group>"
    "<award-group><award-id>sem financiador</award-id></award-group>"
    "<funding-statement>Financiado pelo CNPq.</funding-statement>"
    "</funding-group>"
    "</article-meta></front>"
    '<sub-article article-type="translation" id="s1" xml:lang="en"><front-stub>'
    "<funding-group><award-group><funding-source>National Council</funding-source></award-group></funding-group>"
    "</front-stub></sub-article>"
    "</article>"
)


def assertions(node):
    return [(item.get("name"), item.text, assertions(item)) for item in node]


class FundingTest(TestCase):
    def test_funding(self):
        program = funding(ET.fromstring(XML))
        self.assertEqual((f"{FR}program", "fundref"), (program.tag, program.get("name")))
        self.assertEqual(
            [
                ("fundgroup", None, [
                    ("funder_name", "Conselho Nacional de Desenvolvimento", []),
                    ("award_number", "124647/2010-3", []),
                    ("award_number", "200741/2011-0", []),
                ]),
                ("fundgroup", None, [("funder_name", "FAPESP", [])]),
            ],
            assertions(program),
        )

    def test_without_funding(self):
        self.assertIsNone(funding(ET.fromstring('<article><front><article-meta/></front></article>')))
