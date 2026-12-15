from packtools.lib.normalizer import extract_number_and_supplment_from_issue_element
from packtools.sps.models.sps_package import SPS_Package, get_assets
from packtools.sps.utils.xml_utils import (
    parse_issue,
    get_year_month_day,
    formatted_text
)

from unittest import TestCase, skip

from lxml import etree


class TestParseIssue(TestCase):
    """
    Estes testes são para explicitar a saída de
    parse_issue usando o contéudo de <issue></issue>
    """
    def test_parse_issue_for_5_parenteses_suppl(self):
        expected = "05-s0"
        result = parse_issue("5 (suppl)")
        self.assertEqual(expected, result)

    def test_parse_issue_for_5_Suppl(self):
        expected = "05-s0"
        result = parse_issue("5 Suppl")
        self.assertEqual(expected, result)

    def test_parse_issue_for_5_Suppl_1(self):
        expected = "05-s01"
        result = parse_issue("5 Suppl 1")
        self.assertEqual(expected, result)

    def test_parse_issue_for_5_spe(self):
        expected = "05-spe"
        result = parse_issue("5 spe")
        self.assertEqual(expected, result)

    def test_parse_issue_for_5_suppl(self):
        expected = "05-s0"
        result = parse_issue("5 suppl")
        self.assertEqual(expected, result)

    def test_parse_issue_for_5_suppl_1(self):
        expected = "05-s01"
        result = parse_issue("5 suppl 1")
        self.assertEqual(expected, result)

    def test_parse_issue_for_5_suppl_dot_1(self):
        expected = "05-s01"
        result = parse_issue("5 suppl. 1")
        self.assertEqual(expected, result)

    def test_parse_issue_for_25_Suppl_1(self):
        expected = "25-s01"
        result = parse_issue("25 Suppl 1")
        self.assertEqual(expected, result)

    def test_parse_issue_for_2_hyphen_5_suppl_1(self):
        expected = "2-5-s01"
        result = parse_issue("2-5 suppl 1")
        self.assertEqual(expected, result)

    def test_parse_issue_for_2spe(self):
        expected = "spe"
        result = parse_issue("2spe")
        self.assertEqual(expected, result)

    def test_parse_issue_for_Spe(self):
        expected = "spe"
        result = parse_issue("Spe")
        self.assertEqual(expected, result)

    def test_parse_issue_for_Supldot_1(self):
        expected = "s01"
        result = parse_issue("Supl. 1")
        self.assertEqual(expected, result)

    def test_parse_issue_for_Suppl(self):
        expected = "s0"
        result = parse_issue("Suppl")
        self.assertEqual(expected, result)

    def test_parse_issue_for_Suppl_12(self):
        expected = "s12"
        result = parse_issue("Suppl 12")
        self.assertEqual(expected, result)

    def test_parse_issue_for_s2(self):
        expected = "s2"
        result = parse_issue("s2")
        self.assertEqual(expected, result)

    def test_parse_issue_for_spe(self):
        expected = "spe"
        result = parse_issue("spe")
        self.assertEqual(expected, result)

    def test_parse_issue_for_special(self):
        expected = "spe"
        result = parse_issue("Especial")
        self.assertEqual(expected, result)

    def test_parse_issue_for_spe_1(self):
        expected = "spe01"
        result = parse_issue("spe 1")
        self.assertEqual(expected, result)

    def test_parse_issue_for_spe_pr(self):
        expected = "spepr"
        result = parse_issue("spe pr")
        self.assertEqual(expected, result)

    def test_parse_issue_for_spe2(self):
        expected = "spe"
        result = parse_issue("spe2")
        self.assertEqual(expected, result)

    def test_parse_issue_for_spedot2(self):
        expected = "spe"
        result = parse_issue("spe.2")
        self.assertEqual(expected, result)

    def test_parse_issue_for_supp_1(self):
        expected = "s01"
        result = parse_issue("supp 1")
        self.assertEqual(expected, result)

    def test_parse_issue_for_suppl(self):
        expected = "s0"
        result = parse_issue("suppl")
        self.assertEqual(expected, result)

    def test_parse_issue_for_suppl_1(self):
        expected = "s01"
        result = parse_issue("suppl 1")
        self.assertEqual(expected, result)

    def test_parse_issue_for_suppl_12(self):
        expected = "s12"
        result = parse_issue("suppl 12")
        self.assertEqual(expected, result)

    def test_parse_issue_for_suppl_1hyphen2(self):
        expected = "s1-2"
        result = parse_issue("suppl 1-2")
        self.assertEqual(expected, result)

    def test_parse_issue_for_suppldot_1(self):
        expected = "s01"
        result = parse_issue("suppl. 1")
        self.assertEqual(expected, result)

    @skip("Encontrado no sistema, porém fora do padrão aceitável")
    def test_parse_issue_for_spepr(self):
        expected = "spepr"
        result = parse_issue("spepr")
        self.assertEqual(expected, result)

    @skip("Encontrado no sistema, porém fora do padrão aceitável")
    def test_parse_issue_for_supp5_1(self):
        expected = "supp5-s01"
        result = parse_issue("supp5 1")
        self.assertEqual(expected, result)

    @skip("Encontrado no sistema, porém fora do padrão aceitável")
    def test_parse_issue_for_suppl_5_pr(self):
        expected = "5pr"
        result = parse_issue("suppl 5 pr")
        self.assertEqual(expected, result)


class TestSPSPackage(TestCase):
    """
    Estes testes são para explicitar a saída de
    SPS_Package.number e SPS_Package.supplement
    dado o valor de <issue></issue>
    """
    def get_sps_package(self, issue):
        xml_text = f"""
            <article><article-meta>
                <issue>{issue}</issue>
            </article-meta></article>
        """
        return SPS_Package(xml_text, "sps_package")

    def test_number_and_suppl_for_5_parenteses_suppl(self):
        expected = "5", "0"
        _sps_package = self.get_sps_package("5 (suppl)")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_5_Suppl(self):
        expected = "5", "0"
        _sps_package = self.get_sps_package("5 Suppl")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_5_Suppl_1(self):
        expected = "5", "1"
        _sps_package = self.get_sps_package("5 Suppl 1")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_5_spe(self):
        expected = "5spe", None
        _sps_package = self.get_sps_package("5 spe")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_5_suppl(self):
        expected = "5", "0"
        _sps_package = self.get_sps_package("5 suppl")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_5_suppl_1(self):
        expected = "5", "1"
        _sps_package = self.get_sps_package("5 suppl 1")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_5_suppl_dot_1(self):
        expected = "5", "1"
        _sps_package = self.get_sps_package("5 suppl. 1")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_25_Suppl_1(self):
        expected = "25", "1"
        _sps_package = self.get_sps_package("25 Suppl 1")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_2_hyphen_5_suppl_1(self):
        expected = "2-5", "1"
        _sps_package = self.get_sps_package("2-5 suppl 1")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_2spe(self):
        expected = "2spe", None
        _sps_package = self.get_sps_package("2spe")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_Spe(self):
        expected = "spe", None
        _sps_package = self.get_sps_package("Spe")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_Supldot_1(self):
        expected = None, "1"
        _sps_package = self.get_sps_package("Supl. 1")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_Suppl(self):
        expected = None, "0"
        _sps_package = self.get_sps_package("Suppl")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_Suppl_12(self):
        expected = None, "12"
        _sps_package = self.get_sps_package("Suppl 12")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_s2(self):
        expected = None, "2"
        _sps_package = self.get_sps_package("s2")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_spe(self):
        expected = "spe", None
        _sps_package = self.get_sps_package("spe")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_special(self):
        expected = "spe", None
        _sps_package = self.get_sps_package("Especial")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_spe_1(self):
        expected = "spe1", None
        _sps_package = self.get_sps_package("spe 1")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_spe_pr(self):
        expected = "spepr", None
        _sps_package = self.get_sps_package("spe pr")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_spe2(self):
        expected = "spe2", None
        _sps_package = self.get_sps_package("spe2")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_spedot2(self):
        expected = "spe2", None
        _sps_package = self.get_sps_package("spe.2")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    @skip("Encontrado no sistema, porém fora do padrão aceitável")
    def test_number_and_suppl_for_spepr(self):
        expected = "spepr", None
        _sps_package = self.get_sps_package("spepr")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_supp_1(self):
        expected = None, "1"
        _sps_package = self.get_sps_package("supp 1")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_suppl(self):
        expected = None, "0"
        _sps_package = self.get_sps_package("suppl")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_suppl_1(self):
        expected = None, "1"
        _sps_package = self.get_sps_package("suppl 1")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_suppl_12(self):
        expected = None, "12"
        _sps_package = self.get_sps_package("suppl 12")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_suppl_1hyphen2(self):
        expected = None, "1-2"
        _sps_package = self.get_sps_package("suppl 1-2")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    def test_number_and_suppl_for_suppldot_1(self):
        expected = None, "1"
        _sps_package = self.get_sps_package("suppl. 1")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    @skip("Encontrado no sistema, porém fora do padrão aceitável")
    def test_number_and_suppl_for_supp5_1(self):
        expected = "supp5", "1"
        _sps_package = self.get_sps_package("supp5 1")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)

    @skip("Encontrado no sistema, porém fora do padrão aceitável")
    def test_number_and_suppl_for_suppl_5_pr(self):
        expected = None, "5pr"
        _sps_package = self.get_sps_package("suppl 5 pr")
        result = _sps_package.number
        self.assertEqual(expected[0], result)
        result = _sps_package.supplement
        self.assertEqual(expected[1], result)


class TestExtractNumberAndSupplmentFromIssueElement(TestCase):
    """
    Extrai do conteúdo de <issue>xxxx</issue>, os valores number e suppl.
    Valores possíveis
    5 (suppl), 5 Suppl, 5 Suppl 1, 5 spe, 5 suppl, 5 suppl 1, 5 suppl. 1,
    25 Suppl 1, 2-5 suppl 1, 2spe, Spe, Supl. 1, Suppl, Suppl 12,
    s2, spe, spe 1, spe pr, spe2, spe.2, spepr, supp 1, supp5 1, suppl,
    suppl 1, suppl 5 pr, suppl 12, suppl 1-2, suppl. 1

    """
    def test_number_and_suppl_for_5_parenteses_suppl(self):
        expected = "5", "0"
        result = extract_number_and_supplment_from_issue_element("5 (suppl)")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_5_Suppl(self):
        expected = "5", "0"
        result = extract_number_and_supplment_from_issue_element("5 Suppl")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_5_Suppl_1(self):
        expected = "5", "1"
        result = extract_number_and_supplment_from_issue_element("5 Suppl 1")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_5_spe(self):
        expected = "5spe", None
        result = extract_number_and_supplment_from_issue_element("5 spe")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_5_suppl(self):
        expected = "5", "0"
        result = extract_number_and_supplment_from_issue_element("5 suppl")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_5_suppl_1(self):
        expected = "5", "1"
        result = extract_number_and_supplment_from_issue_element("5 suppl 1")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_5_suppl_dot_1(self):
        expected = "5", "1"
        result = extract_number_and_supplment_from_issue_element("5 suppl. 1")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_25_Suppl_1(self):
        expected = "25", "1"
        result = extract_number_and_supplment_from_issue_element("25 Suppl 1")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_2_hyphen_5_suppl_1(self):
        expected = "2-5", "1"
        result = extract_number_and_supplment_from_issue_element("2-5 suppl 1")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_2spe(self):
        expected = "2spe", None
        result = extract_number_and_supplment_from_issue_element("2spe")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_Spe(self):
        expected = "spe", None
        result = extract_number_and_supplment_from_issue_element("Spe")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_Supldot_1(self):
        expected = None, "1"
        result = extract_number_and_supplment_from_issue_element("Supl. 1")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_Suppl(self):
        expected = None, "0"
        result = extract_number_and_supplment_from_issue_element("Suppl")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_Suppl_12(self):
        expected = None, "12"
        result = extract_number_and_supplment_from_issue_element("Suppl 12")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_s2(self):
        expected = None, "2"
        result = extract_number_and_supplment_from_issue_element("s2")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_spe(self):
        expected = "spe", None
        result = extract_number_and_supplment_from_issue_element("spe")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_special(self):
        expected = "spe", None
        result = extract_number_and_supplment_from_issue_element("Especial")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_spe_1(self):
        expected = "spe1", None
        result = extract_number_and_supplment_from_issue_element("spe 1")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_spe_pr(self):
        expected = "spepr", None
        result = extract_number_and_supplment_from_issue_element("spe pr")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_spe2(self):
        expected = "spe2", None
        result = extract_number_and_supplment_from_issue_element("spe2")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_spedot2(self):
        expected = "spe2", None
        result = extract_number_and_supplment_from_issue_element("spe.2")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_supp_1(self):
        expected = None, "1"
        result = extract_number_and_supplment_from_issue_element("supp 1")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_suppl(self):
        expected = None, "0"
        result = extract_number_and_supplment_from_issue_element("suppl")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_suppl_1(self):
        expected = None, "1"
        result = extract_number_and_supplment_from_issue_element("suppl 1")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_suppl_12(self):
        expected = None, "12"
        result = extract_number_and_supplment_from_issue_element("suppl 12")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_suppl_1hyphen2(self):
        expected = None, "1-2"
        result = extract_number_and_supplment_from_issue_element("suppl 1-2")
        self.assertEqual(expected, result)

    def test_number_and_suppl_for_suppldot_1(self):
        expected = None, "1"
        result = extract_number_and_supplment_from_issue_element("suppl. 1")
        self.assertEqual(expected, result)

    @skip("Encontrado no sistema, porém fora do padrão aceitável")
    def test_number_and_suppl_for_spepr(self):
        expected = "spepr", None
        result = extract_number_and_supplment_from_issue_element("spepr")
        self.assertEqual(expected, result)

    @skip("Encontrado no sistema, porém fora do padrão aceitável")
    def test_number_and_suppl_for_supp5_1(self):
        expected = "supp5", "1"
        result = extract_number_and_supplment_from_issue_element("supp5 1")
        self.assertEqual(expected, result)

    @skip("Encontrado no sistema, porém fora do padrão aceitável")
    def test_number_and_suppl_for_suppl_5_pr(self):
        expected = None, "5pr"
        result = extract_number_and_supplment_from_issue_element("suppl 5 pr")
        self.assertEqual(expected, result)


class TestSPS_Package(TestCase):

    def setUp(self):
        self.xml_sps = SPS_Package("./tests/sps/fixtures/document.xml")
        self.xml_sps_3 = SPS_Package("./tests/sps/fixtures/document3.xml")

    def test_order(self):
        self.assertEqual(1, self.xml_sps.order)

    def test_scielo_pid_v2(self):
        self.assertEqual("S0036-36341997000100001", self.xml_sps.scielo_pid_v2)

    def test_scielo_pid_v3(self):
        self.assertIsNone(self.xml_sps.scielo_pid_v3)

    def test_doi(self):
        self.assertEqual('10.1590/S0036-36341997000100001', self.xml_sps.doi)

    def test_assets(self):
        self.assertEqual([], self.xml_sps.assets)

    def test_elocation_id(self):
        self.assertIsNone(self.xml_sps.elocation_id)

    def test_fpage(self):
        self.assertEqual('11', self.xml_sps_3.fpage)

    def test_fpage_seq(self):
        self.assertIsNone(self.xml_sps_3.fpage_seq)

    def test_assets_3(self):
        result = self.xml_sps_3.assets
        self.assertEqual('document3-xdadaf.jpg', result[0].xlink_href)
        self.assertEqual("graphic", result[0].node.tag)

    def test_package_name(self):
        self.assertEqual("0036-3634-spm-39-01-00001", self.xml_sps.package_name)

    def test_package_name_3(self):
        self.assertEqual("0036-3634-spm-39-01-00011", self.xml_sps_3.package_name)


class Test_sps_package(TestCase):

    def test_get_year_month_day(self):
        expected = ("2020", "03", "01")
        root = etree.fromstring(
            "<root><date>"
            "<year>2020</year>"
            "<month>3</month>"
            "<day>1</day>"
            "</date></root>"
        )
        result = get_year_month_day(root.find("date"))
        self.assertEqual(expected, result)

    def test_formatted_text(self):
        expected = (
            "<p>"
            "Um teste <bold>2020</bold> ... <italic>3</italic>"
            "</p>"
        )
        root = etree.fromstring(
            "<root><p>"
            "Um teste <bold>2020</bold> ... <italic>3</italic>"
            "</p></root>"
        )
        result = formatted_text(root)
        self.assertEqual(expected, result)


class TestGetAssets(TestCase):

    def _get_assets(self, xml_text, v3="v3"):
        return get_assets(SPS_Package(xml_text).xmltree, v3)

    def _check(self, expected, result):
        self.assertEqual(len(expected), len(result))
        for i, (href, uri, name) in enumerate(expected):
            with self.subTest(i):
                self.assertEqual(href, result[i].xlink_href)
                self.assertEqual(uri, result[i].uri)
                self.assertEqual(name, result[i].get_name("pkg"))

    def test_assets_returns_alternatives(self):
        result = self._get_assets(
        """<root xmlns:xlink="http://www.w3.org/1999/xlink">
            <article-meta><article-id pub-id-type="publisher-id" specific-use="scielo-v3">v3</article-id></article-meta>
            <fig id="f01">
               <label>Gráfico 1</label>
               <alternatives>
               <graphic xlink:href="2318-0889-tinf-33-e200025-gf01.tif"/>
               <graphic xlink:href="2318-0889-tinf-33-e200025-gf01.jpg"/>
               <graphic xlink:href="2318-0889-tinf-33-e200025-gf01.png" content-type="scielo-267x140"/>
               </alternatives>
            </fig>
        </root>
        """)
        self._check(
            [
                ("2318-0889-tinf-33-e200025-gf01.tif", "", "pkg-gf01.tif"),
                ("2318-0889-tinf-33-e200025-gf01.jpg", "", "pkg-gf01.jpg"),
                ("2318-0889-tinf-33-e200025-gf01.png", "", "pkg-gf01-scielo-267x140.png"),
            ],
            result,
        )

    def test_assets_returns_2_figures_and_1_table(self):
        result = self._get_assets(
        """<root xmlns:xlink="http://www.w3.org/1999/xlink">
            <fig id="f01"><graphic xlink:href="2318-0889-tinf-33-e200025-gf01.tif"/></fig>
            <fig id="f02"><graphic xlink:href="2318-0889-tinf-33-e200025-gf02.tif"/></fig>
            <table-wrap id="t01"><graphic xlink:href="2318-0889-tinf-33-e200025-gt01.tif"/></table-wrap>
        </root>
        """)
        self._check(
            [
                ("2318-0889-tinf-33-e200025-gf01.tif", "", "pkg-gf01.tif"),
                ("2318-0889-tinf-33-e200025-gf02.tif", "", "pkg-gf02.tif"),
                ("2318-0889-tinf-33-e200025-gt01.tif", "", "pkg-gt01.tif"),
            ],
            result,
        )

    def test_assets_returns_other_elements(self):
        result = self._get_assets(
        """<root xmlns:xlink="http://www.w3.org/1999/xlink">
            <p>
               <inline-graphic xlink:href="2318-0889-tinf-33-e200025-g1.tif"/>
               <media xlink:href="2318-0889-tinf-33-e200025-g2.tif"/>
               <supplementary-material xlink:href="2318-0889-tinf-33-e200025-g3.tif"/>
               <inline-supplementary-material xlink:href="2318-0889-tinf-33-e200025-g4.tif"/>
            </p>
        </root>
        """)
        self._check(
            [
                ("2318-0889-tinf-33-e200025-g1.tif", "", "pkg-g1.tif"),
                ("2318-0889-tinf-33-e200025-g2.tif", "", "pkg-g2.tif"),
                ("2318-0889-tinf-33-e200025-g3.tif", "", "pkg-g3.tif"),
                ("2318-0889-tinf-33-e200025-g4.tif", "", "pkg-g4.tif"),
            ],
            result,
        )

    def test_assets_remote_of_this_document(self):
        result = self._get_assets(
        """<root xmlns:xlink="http://www.w3.org/1999/xlink">
            <p>
               <inline-graphic xlink:href="http://internet.net/v3/a.tif"/>
               <media xlink:href="http://internet.net/outro/b.tif"/>
            </p>
        </root>
        """)
        self._check([("http://internet.net/v3/a.tif", "http://internet.net/v3/a.tif", "pkg-g1.tif")], result)

    def test_assets_returns_empty_list(self):
        result = self._get_assets(
        """<root xmlns:xlink="http://www.w3.org/1999/xlink">
            <p>
               <inline-graphic xlink:href="http://internet.net/2318-0889-tinf-33-e200025-g1.tif"/>
               <media xlink:href="http://internet.net/2318-0889-tinf-33-e200025-g2.tif"/>
            </p>
        </root>
        """)
        self.assertEqual([], result)


PIN_XML = """<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="en">
<front><journal-meta><journal-id journal-id-type="publisher-id">abc</journal-id>
<issn pub-type="ppub">1234-5678</issn><issn pub-type="epub">8765-4321</issn></journal-meta>
<article-meta>
<article-id pub-id-type="publisher-id" specific-use="scielo-v3">V3ID</article-id>
<article-id pub-id-type="publisher-id" specific-use="scielo-v2">S1234-56782020000100123</article-id>
<article-id pub-id-type="doi">10.1590/abc.2020.x01</article-id>
{meta}
</article-meta></front>
<body>
<fig id="f1"><graphic xlink:href="a.tif"/><alternatives><graphic xlink:href="https://x/V3ID/b.jpg" content-type="scielo-267x140"/></alternatives></fig>
<p><inline-graphic xlink:href="c.png"/><ext-link xlink:href="https://www.scielo.br/x">x</ext-link> <ext-link xlink:href="mailto:a">m</ext-link></p>
<supplementary-material id="s1" xlink:href="d.pdf"/>
<fig-group id="fg1"><fig id="f2"><graphic xlink:href="e.jpg"/></fig></fig-group>
<table-wrap id="t1"><alternatives><graphic xlink:href="t1.svg" content-type="svg"/></alternatives></table-wrap>
</body></article>"""


class TestPackageNamePins(TestCase):
    """Fixa package_name, usado pelo sps_maker para nomear o pacote."""

    def _name(self, meta):
        return SPS_Package(PIN_XML.format(meta=meta)).package_name

    def test_fpage_with_seq_and_suppl(self):
        self.assertEqual(
            "8765-4321-abc-09-03-s1-0005b",
            self._name('<volume>9</volume><issue>3 suppl 1</issue><fpage seq="b">5</fpage>'),
        )

    def test_elocation_id(self):
        self.assertEqual(
            "8765-4321-abc-09-03-0e123",
            self._name("<volume>9</volume><issue>3</issue><elocation-id>e123</elocation-id>"),
        )

    def test_order_from_pid_v2(self):
        self.assertEqual(
            "8765-4321-abc-09-s0-00123",
            self._name("<volume>9</volume><issue>suppl</issue>"),
        )

    def test_order_from_other_id(self):
        self.assertEqual(
            "8765-4321-abc-09-00042",
            self._name('<article-id pub-id-type="other">00042</article-id><volume>9</volume>'),
        )

    def test_without_order_raises(self):
        xml = PIN_XML.replace("scielo-v2", "scielo-vx").format(meta="")
        with self.assertRaises(TypeError):
            SPS_Package(xml).package_name


class TestAssetNamesPins(TestCase):
    """Fixa os nomes dos assets usados pelo sps_maker."""

    def setUp(self):
        self.xml_sps = SPS_Package(PIN_XML.format(meta=""))

    def test_assets_uris_and_names(self):
        from packtools.sps import sps_maker
        expected = [
            {"uri": "a.tif", "name": "8765-4321-abc-00123-gf1.tif"},
            {"uri": "https://x/V3ID/b.jpg", "name": "8765-4321-abc-00123-gf1-scielo-267x140.jpg"},
            {"uri": "e.jpg", "name": "8765-4321-abc-00123-gfg1.jpg"},
            {"uri": "e.jpg", "name": "8765-4321-abc-00123-gf2.jpg"},
            {"uri": "t1.svg", "name": "8765-4321-abc-00123-gt1-svg.svg"},
            {"uri": "c.png", "name": "8765-4321-abc-00123-g1.png"},
            {"uri": "mailto:a", "name": "8765-4321-abc-00123-g2"},
            {"uri": "d.pdf", "name": "8765-4321-abc-00123-g3.pdf"},
        ]
        self.assertEqual(expected, sps_maker._get_assets_uris_and_names(self.xml_sps))

    def test_discover_asset_name(self):
        from packtools.sps.models.sps_package import discover_asset_name
        expected = {
            "a.tif": "8765-4321-abc-00123-gf1.tif",
            "b.jpg": "8765-4321-abc-00123-gf1-scielo-267x140.jpg",
            "c.png": "8765-4321-abc-00123-g1.png",
            "e.jpg": "8765-4321-abc-00123-gfg1.jpg",
            "nada.jpg": "nada.jpg",
        }
        for name, value in expected.items():
            with self.subTest(name):
                self.assertEqual(value, discover_asset_name(self.xml_sps, "/p/" + name))
