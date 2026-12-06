from unittest import TestCase, skip
from lxml import etree
from packtools.sps.models import funding_group


class FundingTest(TestCase):
    def setUp(self):
        xml = """
        <article xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML" dtd-version="1.1" specific-use="sps-1.9" article-type="research-article" xml:lang="en">
        <front>
        <article-meta>
        <article-id specific-use="scielo-v3" pub-id-type="publisher-id">jmDFVrCpQhRKx9bsw68xLPw</article-id>
        <article-id specific-use="scielo-v2" pub-id-type="publisher-id">S0102-86502022000100202</article-id>
        <article-id pub-id-type="other">00202</article-id>
        <article-id pub-id-type="doi">10.1590/acb370101</article-id>
        <funding-group>
        <award-group>
        <funding-source>Natural Science Foundation of Hunan Province</funding-source>
        <award-id>2019JJ40269</award-id>
        <principal-award-recipient>Stanford</principal-award-recipient>
        <principal-investigator>
            <string-name>
                <given-names>Sharon R.</given-names>
                <surname>Kaufman</surname>
            </string-name>
        </principal-investigator>
        </award-group>
        <award-group>
        <funding-source>Hubei Provincial Natural Science Foundation of China</funding-source>
        <award-id>2020CFB547</award-id>
        <principal-award-recipient>Berkeley</principal-award-recipient>
        <principal-investigator>
            <string-name>
                <given-names>João</given-names>
                <surname>Silva</surname>
            </string-name>
        </principal-investigator>
        </award-group>
        <funding-statement>Natural Science Foundation of Hunan Province Grant No. 2019JJ40269 Hubei Provincial Natural Science Foundation of China Grant No. 2020CFB547</funding-statement>
        </funding-group>
        </article-meta>
        </front>
        <back>
        <ack>
            <title>Acknowledgments</title>
            <p>Federal University of Rio de Janeiro (UFRJ), School of Medicine, <b>Department of Surgery and Anesthesiology</b>, RJ, Brazil, provided important support for this research.</p>
            <p>This study was funded by the Hospital Municipal Conde Modesto Leal, Center of Diagnostic and Treatment (CDT), Municipal Secretariat of Health, Maricá, RJ, Brazil.</p>
            <p>This study was presented as a poster presentation at the Brazilian Congress of Anesthesiology CBA Annual Meeting 10-14 November 2018, Belém do Pará, Brazil.</p>
        </ack>
        <fn-group>
        <fn fn-type="financial-disclosure">
        <label>Funding</label>
        <p>Conselho Nacional de Desenvolvimento Científico e Tecnológico</p>
        <p>[<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.13039/501100003593">https://doi.org/10.13039/501100003593</ext-link>]</p>
        <p>Grant No: 303625/2019-8</p>
        <p>Fundação de Amparo à Pesquisa do Estado de São Paulo</p>
        <p>[<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.13039/501100001807">https://doi.org/10.13039/501100001807</ext-link>]</p>
        <p>Grant No: 2016/17640-0</p>
        <p>Coordenação de Aperfeiçoamento de Pessoal de Nível Superior.</p>
        <p>[<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.13039/501100002322">https://doi.org/10.13039/501100002322</ext-link>]</p>
        <p>Finance code 0001.</p>
        </fn>
        <fn fn-type="other">
        <label>Data availability statement</label>
        <p>All dataset were generated or analyzed in the current study.</p>
        </fn>
        <fn fn-type="other">
        <p>Research performed at the Immunopharmacology Laboratory, Universidade São Francisco (USF), Bragança Paulista (SP), Brazil. Part of a master degree thesis of the Postgraduate Program in Health Science. Tutor: Alessandra Gambero.</p>
        </fn>
        <fn fn-type="supported-by">
        <p>Conselho Nacional de Desenvolvimento Científico e Tecnológico</p>
        <p>Número 123.456-7</p>
        </fn>
        </fn-group>
        </back>
        </article>
        """
        xml_tree = etree.fromstring(xml)
        params = {"special_chars_award_id": ["/", ".", "-"]}
        self.funding = funding_group.FundingGroup(xml_tree, params)
        self.funding_no_params = funding_group.FundingGroup(xml_tree)

    def test_financial_disclosure(self):
        self.maxDiff = None
        expected = [
            {
                "context": "financial-disclosure",
                "look-like-award-id": [],
                "text": "Conselho Nacional de Desenvolvimento Científico e Tecnológico",
            },
            {
                "context": "financial-disclosure",
                "look-like-award-id": [],
                "text": "[ https://doi.org/10.13039/501100003593 ]",
            },
            {
                "context": "financial-disclosure",
                "look-like-award-id": ["303625/2019-8"],
                "text": "Grant No: 303625/2019-8",
            },
            {
                "context": "financial-disclosure",
                "look-like-award-id": [],
                "text": "Fundação de Amparo à Pesquisa do Estado de São Paulo",
            },
            {
                "context": "financial-disclosure",
                "look-like-award-id": [],
                "text": "[ https://doi.org/10.13039/501100001807 ]",
            },
            {
                "context": "financial-disclosure",
                "look-like-award-id": ["2016/17640-0"],
                "text": "Grant No: 2016/17640-0",
            },
            {
                "context": "financial-disclosure",
                "look-like-award-id": [],
                "text": "Coordenação de Aperfeiçoamento de Pessoal de Nível Superior.",
            },
            {
                "context": "financial-disclosure",
                "look-like-award-id": [],
                "text": "[ https://doi.org/10.13039/501100002322 ]",
            },
            {
                "context": "financial-disclosure",
                "look-like-award-id": ["0001"],
                "text": "Finance code 0001.",
            },
        ]
        obtained = self.funding.financial_disclosure
        self.assertEqual(expected, obtained)

    def test_supported_by(self):
        self.maxDiff = None
        expected = [
            {
                "context": "supported-by",
                "look-like-award-id": [],
                "text": "Conselho Nacional de Desenvolvimento Científico e Tecnológico",
            },
            {
                "context": "supported-by",
                "look-like-award-id": ["123.456-7"],
                "text": "Número 123.456-7",
            },
        ]
        obtained = self.funding.supported_by
        self.assertEqual(expected, obtained)

    def test_award_groups(self):
        expected = [
            {
                "award-id": ["2019JJ40269"],
                "funding-source": ["Natural Science Foundation of Hunan Province"],
            },
            {
                "award-id": ["2020CFB547"],
                "funding-source": [
                    "Hubei Provincial Natural Science Foundation of China"
                ],
            },
        ]
        obtained = self.funding.award_groups
        self.assertEqual(expected, obtained)

    def test_funding_sources(self):
        expected = [
            "Natural Science Foundation of Hunan Province",
            "Hubei Provincial Natural Science Foundation of China",
        ]
        obtained = self.funding.funding_sources
        self.assertEqual(expected, obtained)

    def test_funding_statement(self):
        expected = (
            "Natural Science Foundation of Hunan Province Grant No. 2019JJ40269 Hubei Provincial Natural Science "
            "Foundation of China Grant No. 2020CFB547"
        )
        obtained = self.funding.funding_statement
        self.assertEqual(expected, obtained)

    def test_looks_like_award_ids(self):
        special = ["/", ".", "-"]
        self.assertEqual(
            ["303625/2019-8", "123.456.789-0"],
            funding_group.looks_like_award_ids(
                "Grant No: 303625/2019-8, 123.456.789-0. doi.org/123.456.789-0 2018", special
            ),
        )
        self.assertEqual([], funding_group.looks_like_award_ids("sem números", special))

    def test_funding_ack(self):
        items = self.funding.funding_ack
        self.assertEqual(3, len(items))
        self.assertEqual({"look-like-award-id", "text", "context"}, set(items[0]))
        self.assertEqual("ack", items[0]["context"])

    def test_funding_statement_data(self):
        expected = [{
            "look-like-award-id": ["2019JJ40269", "2020CFB547"],
            "text": "Natural Science Foundation of Hunan Province Grant No. 2019JJ40269 "
                    "Hubei Provincial Natural Science Foundation of China Grant No. 2020CFB547",
            "context": "funding-statement",
        }]
        self.assertEqual(expected, self.funding.funding_statement_data)

    def test_look_like_award_ids(self):
        self.assertEqual(
            ["ack", "supported-by", "financial-disclosure", "financial-disclosure",
             "financial-disclosure", "funding-statement"],
            [item["context"] for item in self.funding.look_like_award_ids],
        )

    def test_award_ids(self):
        self.assertEqual(["2019JJ40269", "2020CFB547"], self.funding.award_ids)

    def test_article_type_and_lang(self):
        self.assertEqual("research-article", self.funding.article_type)
        self.assertEqual("en", self.funding.article_lang)

    def test_statements_by_lang(self):
        data = self.funding.statements_by_lang
        self.assertEqual(["en"], list(data))
        self.assertEqual("article", data["en"]["parent"])
        self.assertTrue(data["en"]["funding_statement"].startswith("Natural Science"))
        self.assertIn("Grant No: 303625/2019-8", data["en"]["texts"]["financial_disclosure"])
        self.assertIn("Número 123.456-7", data["en"]["texts"]["supported_by"])
        self.assertIn("Maricá", data["en"]["texts"]["ack"])

    def test_award_groups_core(self):
        """core: FundingGroup(xmltree=).award_groups, listas de funding-source e award-id."""
        groups = funding_group.FundingGroup(xmltree=self.funding._xmltree).award_groups
        self.assertEqual(
            [["Natural Science Foundation of Hunan Province"], ["2019JJ40269"]],
            [groups[0]["funding-source"], groups[0]["award-id"]],
        )

    @skip("Fixture ausente no repositório: tests/sps/formats/am/examples/S0034-89102025000100200/S0034-89102025000100200.xml")
    def test_funding_statement_2(self):
        from packtools.sps.utils import xml_utils
        xmltree = xml_utils.get_xml_tree('tests/sps/formats/am/examples/S0034-89102025000100200/S0034-89102025000100200.xml')
        funding = funding_group.FundingGroup(xmltree)
        obtained = funding.funding_statement
        expected = "Funding: Coordenação de Aperfeiçoamento Pessoal de Nível Superior (CAPES – PhD fellowship for AFF). Conselho Nacional de Desenvolvimento Científico e Tecnológico (CNPq – productivity fellowship for ANRJ)."
        self.assertEqual(expected, obtained)
