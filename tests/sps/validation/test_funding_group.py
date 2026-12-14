import unittest

from lxml import etree

from packtools.sps.validation.funding_group import (
    FundingGroupValidation,
    award_id_numbers,
    looks_like_award_ids,
)
from packtools.sps.validation.xml_validations import validate_funding_data
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("funding_data")


def validate(article_meta, back="", sub_articles="", rules=None):
    xml = (
        '<article article-type="research-article" xml:lang="pt">\n'
        f"<front><article-meta>\n{article_meta}\n</article-meta></front>\n"
        f"<back>{back}</back>\n"
        f"{sub_articles}"
        "</article>"
    )
    return list(FundingGroupValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


FUNDING = (
    "<funding-group><award-group>"
    "<funding-source>FAPESP</funding-source><award-id>2022/12345-6</award-id>"
    "</award-group>"
    "<funding-statement>Financiado pela FAPESP, processo 2022/12345-6.</funding-statement>"
    "</funding-group>"
)


class LooksLikeAwardIdsTest(unittest.TestCase):
    def test_looks_like_award_ids(self):
        self.assertEqual(
            ["2019/12345-6", "123.456-7"],
            looks_like_award_ids("processo 2019/12345-6. e 123.456-7, ano 2020"),
        )

    def test_doi_is_not_award_id(self):
        self.assertEqual([], looks_like_award_ids("https://doi.org/10.1590/123456"))


class SameFormTest(unittest.TestCase):
    """
    O número do texto e o de <award-id> têm de ser idênticos, inclusive o
    tipo de traço (#1498; decisão na revisão do #1593).
    """

    def test_numbers_as_written(self):
        self.assertEqual(
            ["2023/12231\u201390", "E\u201426/210.942/2024", "443302/2020\u20111"],
            looks_like_award_ids(
                "FAPESP (grant 2023/12231\u201390). FAPERJ (E\u201426/210.942/2024); CNPq 443302/2020\u20111",
            ),
        )

    def test_semicolon_separates_contract_numbers(self):
        expected = ["2012/50157-0", "2018/13076-9"]
        self.assertEqual(expected, award_id_numbers("2012/50157-0;2018/13076-9"))
        self.assertEqual(expected, looks_like_award_ids("FAPESP (2012/50157-0;2018/13076-9)"))

    def test_comma_separates_only_two_contract_numbers(self):
        expected = ["2012/50157-0", "2018/13076-9"]
        self.assertEqual(expected, award_id_numbers("2012/50157-0,2018/13076-9"))
        self.assertEqual(expected, award_id_numbers("2012/50157-0,2018/13076-9,"))
        self.assertEqual(expected, award_id_numbers("2012/50157-0,,2018/13076-9"))
        self.assertEqual(
            expected, looks_like_award_ids("FAPESP (2012/50157-0,2018/13076-9), CNPq.")
        )
        self.assertEqual(["1,118/2024"], looks_like_award_ids("Edital 1,118/2024"))

    def test_award_id_numbers(self):
        for award_id, expected in (
            ("2023/12231\u201390", ["2023/12231\u201390"]),
            ("PQ 309102/2022-7", ["309102/2022-7"]),
            ("#2012/50157-0 and 2018/13076-9", ["2012/50157-0", "2018/13076-9"]),
            ("001", ["001"]),
            ("1,118/2024", ["1,118/2024"]),
            ("", []),
        ):
            with self.subTest(award_id=award_id):
                self.assertEqual(expected, award_id_numbers(award_id))

    def missing(self, award_id, text):
        results = problems(
            validate(
                "<funding-group><award-group><funding-source>FAPESP</funding-source>"
                f"<award-id>{award_id}</award-id></award-group></funding-group>",
                back=f'<fn-group><fn fn-type="financial-disclosure"><p>{text}</p></fn></fn-group>',
            )
        )
        return [r for r in results if r["title"] == "contract number in <award-id>"]

    def test_identical_number_is_not_missing(self):
        for award_id, text in (
            ("2023/12231\u201390", "FAPESP (grant 2023/12231\u201390)."),
            ("2023/12231-90", "FAPESP (grant 2023/12231-90)."),
            ("E\u201426/210.942/2024", "FAPERJ, E\u201426/210.942/2024."),
            ("PQ 309102/2022-7", "CNPq (PQ 309102/2022-7)."),
            (" 309102/2022-7 ", "CNPq 309102/2022-7."),
            ("2012/50157-0;2018/13076-9", "FAPESP (2012/50157-0 and 2018/13076-9)."),
            ("NCS2022_013", "ANID (NCS2022_013)."),
            ("NCS2022_013", "ANID NCS2022_013."),
            ("01-2020_PIBIC", "Bolsa 01-2020_PIBIC."),
            ("2023/12231\u201390", "Processo 2023/12231\u201390"),
        ):
            with self.subTest(award_id=award_id, text=text):
                self.assertEqual([], self.missing(award_id, text))

    def test_en_dash_and_hyphen_are_different(self):
        results = self.missing("2023/12231\u201390", "FAPESP (grant 2023/12231-90).")
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["award_id_error_level"], result["response"])
        self.assertEqual(5, result["line"])
        self.assertEqual("/article/back/fn-group/fn/p", result["xpath"])
        self.assertEqual(
            'Line 5: <p> mentions "2023/12231-90", but <award-id> has "2023/12231\u201390". '
            'Different characters (text \u00d7 <award-id>): "-" (U+002D) \u00d7 "\u2013" (U+2013)',
            result["message"],
        )
        self.assertEqual(
            "Write the contract number with exactly the same characters in the text and in <award-id>, "
            'including dashes and letter case. If "2023/12231-90" is correct, use '
            '<award-id>2023/12231-90</award-id>; otherwise, write "2023/12231\u201390" in the text',
            result["advice"],
        )
        self.assertEqual(
            ["/article/front/article-meta/funding-group/award-group/award-id"],
            [r["xpath"] for r in result["related"]],
        )

    def test_any_difference_is_reported_with_both_values(self):
        for award_id, text, number, written, difference in (
            ("2023/12231-90", "FAPESP (grant 2023/12231\u201390).", "2023/12231\u201390", "2023/12231-90",
             '"\u2013" (U+2013) \u00d7 "-" (U+002D)'),
            ("E\u201426/210.942/2024", "FAPERJ, E-26/210.942/2024.", "E-26/210.942/2024",
             "E\u201426/210.942/2024", '"-" (U+002D) \u00d7 "\u2014" (U+2014)'),
            ("443302/2020\u20111", "CNPq 443302/2020-1.", "443302/2020-1", "443302/2020\u20111",
             '"-" (U+002D) \u00d7 "\u2011" (U+2011)'),
            ("NCS2022013", "ANID (NCS2022_013).", "NCS2022_013", "NCS2022013", '"_" (U+005F) \u00d7 ""'),
            ("ncs2022_013", "ANID NCS2022_013.", "NCS2022_013", "ncs2022_013",
             '"NCS" (U+004E U+0043 U+0053) \u00d7 "ncs" (U+006E U+0063 U+0073)'),
            ("2023/12231 - 90", "FAPESP 2023/12231-90.", "2023/12231-90", "2023/12231 - 90",
             '"" \u00d7 " " (U+0020); "" \u00d7 " " (U+0020)'),
        ):
            with self.subTest(award_id=award_id, text=text):
                (result,) = self.missing(award_id, text)
                self.assertEqual(
                    f'Line 5: <p> mentions "{number}", but <award-id> has "{written}". '
                    f"Different characters (text \u00d7 <award-id>): {difference}",
                    result["message"],
                )

    def test_number_absent_from_award_id_is_still_reported(self):
        results = self.missing("2023/12231\u201390", "FAPESP 2023/12231\u201390 and 2019/24215\u20132.")
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["award_id_error_level"], result["response"])
        self.assertEqual(5, result["line"])
        self.assertEqual("/article/back/fn-group/fn/p", result["xpath"])
        self.assertEqual(
            'Line 5: <p> mentions "2019/24215\u20132", which looks like a contract number, but there is no '
            "<award-id>2019/24215\u20132</award-id>",
            result["message"],
        )
        self.assertEqual(
            "If it is a contract number, add <award-group><funding-source>name of the funding "
            "institution</funding-source><award-id>2019/24215\u20132</award-id></award-group> inside "
            "<funding-group>. If it is not, no change is needed",
            result["advice"],
        )


class FundingGroupTest(unittest.TestCase):
    def test_valid(self):
        results = validate(FUNDING)
        self.assertEqual([], problems(results))
        self.assertEqual(
            [
                "<funding-group> occurrence",
                "<funding-statement>",
                "<funding-source>",
                "award-id and funding-source consistency",
                "award-id content",
            ],
            [r["title"] for r in results],
        )

    def test_without_funding_group(self):
        self.assertEqual([], validate("<title-group/>"))

    def test_negative_declaration(self):
        results = validate(
            "<funding-group><funding-statement>Não houve financiamento.</funding-statement></funding-group>",
            back="<ack><p>Agradecemos aos revisores.</p></ack>",
        )
        self.assertEqual([], problems(results))

    def test_duplicated_funding_group(self):
        results = problems(validate(f"{FUNDING}\n{FUNDING}"))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["funding_group_uniqueness_error_level"], result["response"])
        self.assertEqual("/article/front/article-meta/funding-group[2]", result["xpath"])
        self.assertEqual(4, result["line"])
        self.assertEqual(
            "Line 4: <article-meta> has 2 <funding-group>, but only one is allowed", result["message"]
        )
        self.assertEqual(
            ["/article/front/article-meta/funding-group[1]"], [r["xpath"] for r in result["related"]]
        )

    def test_missing_funding_statement_reported_once(self):
        results = problems(
            validate(
                "<funding-group><award-group><funding-source>CNPq</funding-source>"
                "</award-group></funding-group>",
                back='<fn-group><fn fn-type="financial-disclosure"><p>Apoio CNPq.</p></fn></fn-group>',
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["funding_statement_error_level"], results[0]["response"])
        self.assertEqual("Line 3: <funding-group> does not have <funding-statement>", results[0]["message"])
        self.assertEqual(
            "Add <funding-statement> inside <funding-group>. The text originally marked in a note or in "
            "the acknowledgments that contains support, funding or a negative funding statement must be "
            'replicated in <funding-statement>. Texts found: <fn fn-type="financial-disclosure">: "Apoio CNPq."',
            results[0]["advice"],
        )

    def test_missing_funding_statement_without_funding_texts(self):
        results = problems(
            validate(
                "<funding-group><award-group><funding-source>CNPq</funding-source>"
                "</award-group></funding-group>",
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(
            "Add <funding-statement>This study was funded by ...</funding-statement> inside <funding-group>",
            results[0]["advice"],
        )

    def test_statement_does_not_match_notes(self):
        results = problems(
            validate(
                FUNDING.replace("Financiado pela FAPESP, processo 2022/12345-6.", "Outro texto"),
                back=(
                    '<fn-group><fn fn-type="financial-disclosure"><p>Financiado\n   pela FAPESP '
                    "processo 2022/12345-6</p></fn></fn-group>"
                ),
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("<funding-statement> matches ack or funding note", result["title"])
        self.assertEqual("/article/front/article-meta/funding-group/funding-statement", result["xpath"])
        self.assertEqual(
            "Line 3: <funding-statement> does not match the funding texts of the document",
            result["message"],
        )
        self.assertEqual(
            "The text originally marked in a note or in the acknowledgments that contains support, "
            "funding or a negative funding statement must be replicated in <funding-statement>. "
            'Texts found: <fn fn-type="financial-disclosure">: "Financiado pela FAPESP processo 2022/12345-6"',
            result["advice"],
        )

    def test_statement_matches_joined_notes(self):
        results = validate(
            "<funding-group><award-group><funding-source>FAPESP</funding-source>"
            "<award-id>2022/12345-6</award-id></award-group>"
            "<funding-statement>Financiado pela FAPESP processo 2022/12345-6 Apoio CNPq</funding-statement>"
            "</funding-group>",
            back=(
                '<fn-group><fn fn-type="financial-disclosure"><p>Financiado pela FAPESP processo 2022/12345-6</p></fn>'
                '<fn fn-type="financial-disclosure"><p>Apoio CNPq</p></fn></fn-group>'
            ),
        )
        self.assertEqual([], problems(results))
        self.assertIn("<funding-statement> matches ack or funding note", [r["title"] for r in results])

    def test_label_and_title_not_allowed(self):
        results = problems(
            validate(FUNDING.replace("<funding-group>", "<funding-group><label>1</label><title>Funding</title>"))
        )
        self.assertEqual(["forbidden <label>", "forbidden <title>"], [r["title"] for r in results])
        self.assertEqual("Line 3: <title> is not allowed in <funding-group>", results[1]["message"])
        self.assertEqual("Remove <title> from <funding-group>", results[1]["advice"])
        self.assertEqual("/article/front/article-meta/funding-group/title", results[1]["xpath"])


class FundingStatementCombinedTextsTest(unittest.TestCase):
    """<funding-statement> com o texto de <ack>, da nota ou dos dois juntos (#1499)."""

    ACK = "The authors would like to thank the support of the Brazilian National Research Council."
    FUNDING = (
        "This study was supported by Fundação de Amparo à Pesquisa do Estado de São Paulo "
        "(FAPESP - Grant no. 04/08142-0; São Paulo, Brazil)"
    )
    BACK = (
        f"<ack><title>Acknowledgements</title><p>{ACK}</p></ack>"
        '<fn-group><fn fn-type="financial-disclosure"><label>Funding:</label>'
        f"<p>{FUNDING}</p></fn></fn-group>"
    )
    FOUND = f'<ack>: "{ACK}"; <fn fn-type="financial-disclosure">: "{FUNDING}"'

    def statement_results(self, statement):
        results = validate(
            "<funding-group><award-group><funding-source>FAPESP</funding-source>"
            "<award-id>04/08142-0</award-id></award-group>"
            f"<funding-statement>{statement}</funding-statement></funding-group>",
            back=self.BACK,
        )
        return [r for r in results if r["title"] == "<funding-statement> matches ack or funding note"]

    def test_ack_and_financial_disclosure_sps_example_8(self):
        statement = (
            f"{self.ACK}<bold>Funding:</bold>This study was supported in part by Coordenação de "
            "Aperfeiçoamento de Pessoal de Nível Superior (Capes - Brasília,Brazil), Fundação de "
            "Amparo à Pesquisa do Estado de São Paulo (FAPESP - Grant no. 04/08142-0; São Paulo, Brazil)"
        )
        (result,) = self.statement_results(statement)
        self.assertEqual("OK", result["response"])
        self.assertIsNone(result["advice"])

    def test_financial_disclosure_and_ack(self):
        (result,) = self.statement_results(f"{self.FUNDING}. {self.ACK}")
        self.assertEqual("OK", result["response"])

    def test_only_ack(self):
        (result,) = self.statement_results(self.ACK)
        self.assertEqual("OK", result["response"])

    def test_unrelated_statement_lists_the_texts_found(self):
        (result,) = self.statement_results("Outro texto completamente diferente")
        self.assertEqual(RULES["funding_statement_error_level"], result["response"])
        self.assertEqual(3, result["line"])
        self.assertEqual("/article/front/article-meta/funding-group/funding-statement", result["xpath"])
        self.assertEqual(
            "Line 3: <funding-statement> does not match the funding texts of the document",
            result["message"],
        )
        self.assertEqual(
            "The text originally marked in a note or in the acknowledgments that contains support, "
            "funding or a negative funding statement must be replicated in <funding-statement>. "
            f"Texts found: {self.FOUND}",
            result["advice"],
        )

    def test_missing_statement_lists_the_texts_found(self):
        (result,) = problems(
            validate(
                "<funding-group><award-group><funding-source>FAPESP</funding-source>"
                "<award-id>04/08142-0</award-id></award-group></funding-group>",
                back=self.BACK,
            )
        )
        self.assertEqual("/article/front/article-meta/funding-group", result["xpath"])
        self.assertEqual(
            "Add <funding-statement> inside <funding-group>. The text originally marked in a note or in "
            "the acknowledgments that contains support, funding or a negative funding statement must be "
            f"replicated in <funding-statement>. Texts found: {self.FOUND}",
            result["advice"],
        )

    def test_texts_of_the_sub_article(self):
        results = problems(
            validate(
                "",
                sub_articles=(
                    '<sub-article article-type="translation" id="s1" xml:lang="en">\n'
                    "<front-stub><funding-group><award-group><funding-source>FAPESP</funding-source>"
                    "<award-id>04/08142-0</award-id></award-group>"
                    "<funding-statement>Outro texto</funding-statement></funding-group></front-stub>\n"
                    f"<back><ack><p>{self.ACK}</p></ack></back></sub-article>"
                ),
            )
        )
        (result,) = [r for r in results if r["title"] == "<funding-statement> matches ack or funding note"]
        self.assertEqual(("sub-article", "s1", "en"), (result["parent"], result["parent_id"], result["parent_lang"]))
        self.assertEqual(7, result["line"])
        self.assertTrue(result["advice"].endswith(f'Texts found: <ack>: "{self.ACK}"'))


class NotContractNumberTest(unittest.TestCase):
    """Ano isolado e endereço de site não são números de contrato (revisão do #1593)."""

    def test_isolated_year(self):
        self.assertEqual([], looks_like_award_ids("Pesquisa feita em 2023, com apoio."))
        self.assertEqual([], problems(validate("", back="<ack><p>Pesquisa feita em 2023, com apoio.</p></ack>")))

    def test_web_addresses(self):
        for text in (
            "Dados em www3.unicentro.br/ppgvet/2020.",
            "Dados em http://www.example.org/a12345.",
            "Dados em unicentro.br/ppgvet/12345.",
            "Contato: autor2020@example.org.",
        ):
            with self.subTest(text=text):
                self.assertEqual([], looks_like_award_ids(text))
                self.assertEqual([], problems(validate("", back=f"<ack><p>{text}</p></ack>")))

    def test_contract_number_next_to_year_is_reported(self):
        results = problems(validate("", back="<ack><p>Processo 2019/12345-6, em 2023.</p></ack>"))
        self.assertEqual(['Line 5: <p> mentions "2019/12345-6", which looks like a contract number, '
                          "but there is no <award-id>2019/12345-6</award-id>"], [r["message"] for r in results])


class AwardGroupTest(unittest.TestCase):
    def test_missing_funding_source_reported_once(self):
        results = problems(
            validate(
                "<funding-group><award-group><award-id>2019/12345-6</award-id><award-id>2019/99999-0</award-id>"
                "</award-group><funding-statement>Processos 2019/12345-6 e 2019/99999-0</funding-statement>"
                "</funding-group>"
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["funding_source_in_award_group_error_level"], result["response"])
        self.assertEqual("/article/front/article-meta/funding-group/award-group", result["xpath"])
        self.assertEqual("Line 3: <award-group> does not have <funding-source>", result["message"])
        self.assertEqual(
            "Add <funding-source>name of the funding institution</funding-source> inside <award-group>",
            result["advice"],
        )

    def test_funding_source_without_award_id_is_valid(self):
        results = validate(
            "<funding-group><award-group><funding-source>FAPESP</funding-source></award-group>"
            "<funding-statement>Financiado pela FAPESP.</funding-statement></funding-group>"
        )
        self.assertEqual([], problems(results))

    def test_inconsistent_quantities(self):
        results = problems(
            validate(
                "<funding-group><award-group><funding-source>A</funding-source><funding-source>B</funding-source>"
                "<funding-source>C</funding-source><award-id>11111</award-id><award-id>22222</award-id>"
                "</award-group><funding-statement>11111 22222</funding-statement></funding-group>"
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["award_id_consistency_error_level"], results[0]["response"])
        self.assertEqual("Line 3: <award-group> has 2 <award-id> and 3 <funding-source>", results[0]["message"])


class AwardIdContentTest(unittest.TestCase):
    """<award-id> preenchido e com um só número de contrato (#1509)."""

    def results(self, *award_ids, rules=None):
        ids = "".join(f"<award-id>{a}</award-id>" for a in award_ids)
        results = validate(
            f"<funding-group><award-group><funding-source>CNPq</funding-source>{ids}</award-group>"
            "</funding-group>",
            rules=rules,
        )
        return [r for r in results if r["title"] == "award-id content"]

    def test_contract_numbers_are_valid(self):
        results = self.results("04/08142-0", "2023/12231\u201390", "001", " 141256/2021-4 ")
        self.assertEqual(["OK"] * 4, [r["response"] for r in results])
        self.assertIsNone(results[0]["advice"])

    def test_identifiers_in_other_formats_are_not_reported(self):
        award_ids = (
            "NCS2022_013",
            "01-2020_PIBIC",
            "1,118/2024",
            "#2025/11112-1",
            "PQ 309102/2022-7",
            "NSTC 112-2313-B-005-051-MY3",
            "Finance Code 001",
            "PIBIC",
        )
        results = self.results(*award_ids)
        self.assertEqual(["OK"] * len(award_ids), [r["response"] for r in results])

    def test_ambiguous_numbers_are_not_reported(self):
        for award_id in ("1,118/2024;2018/13076-9", "Finance Code 001 (2024)", "62.0042/01 0 QEQ"):
            with self.subTest(award_id=award_id):
                (result,) = self.results(award_id)
                self.assertEqual("OK", result["response"])

    def test_two_numbers_in_one_award_id(self):
        (result,) = self.results("#2012/50157-0 and 2018/13076-9")
        self.assertEqual(RULES["award_id_content_error_level"], result["response"])
        self.assertEqual(3, result["line"])
        self.assertEqual("/article/front/article-meta/funding-group/award-group/award-id", result["xpath"])
        self.assertEqual(
            "Line 3: <award-id> has 2 contract numbers: 2012/50157-0, 2018/13076-9", result["message"]
        )
        self.assertEqual(
            "Mark each contract number in its own <award-id>: 2012/50157-0, 2018/13076-9", result["advice"]
        )

    def test_numbers_clearly_separated(self):
        for award_id, numbers in (
            ("2012/50157-0;2018/13076-9", "2012/50157-0, 2018/13076-9"),
            ("2012/50157-0,2018/13076-9,", "2012/50157-0, 2018/13076-9"),
            ("140100/2020-2, 310048/2022 and 165186/2015-1", "140100/2020-2, 310048/2022, 165186/2015-1"),
        ):
            with self.subTest(award_id=award_id):
                (result,) = self.results(award_id)
                self.assertEqual(RULES["award_id_content_error_level"], result["response"])
                self.assertEqual(
                    f"Mark each contract number in its own <award-id>: {numbers}", result["advice"]
                )

    def test_empty_award_id(self):
        (result,) = self.results("")
        self.assertEqual(RULES["award_id_content_error_level"], result["response"])
        self.assertEqual("Line 3: <award-id> is empty", result["message"])
        self.assertEqual("Mark the contract number in <award-id> or remove the element", result["advice"])

    def test_error_level_is_configurable(self):
        (result,) = self.results(
            "2012/50157-0; 2018/13076-9", rules={"award_id_content_error_level": "ERROR"}
        )
        self.assertEqual("ERROR", result["response"])

    def test_award_id_in_translation_reports_the_sub_article(self):
        results = validate(
            "<funding-group><award-group><funding-source>FAPESP</funding-source>"
            "<award-id>2012/50157-0</award-id></award-group></funding-group>",
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="en">\n'
                "<front-stub><funding-group><award-group><funding-source>FAPESP</funding-source>"
                "<award-id>2012/50157-0; 2018/13076-9</award-id></award-group></funding-group></front-stub>\n"
                "</sub-article>"
            ),
        )
        main, translation = [r for r in results if r["title"] == "award-id content"]
        self.assertEqual(("article", None, "pt", "OK"), (main["parent"], main["parent_id"], main["parent_lang"], main["response"]))
        self.assertEqual(
            ("sub-article", "s1", "en", "translation", RULES["award_id_content_error_level"], 7),
            (
                translation["parent"],
                translation["parent_id"],
                translation["parent_lang"],
                translation["parent_article_type"],
                translation["response"],
                translation["line"],
            ),
        )


class AwardIdMentionedTest(unittest.TestCase):
    def test_number_in_ack_without_award_id(self):
        results = problems(validate("", back="<ack><p>Project funded by grant 123.456-7</p></ack>"))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("contract number in <award-id>", result["title"])
        self.assertEqual(RULES["award_id_error_level"], result["response"])
        self.assertEqual("/article/back/ack/p", result["xpath"])
        self.assertEqual(
            'Line 5: <p> mentions "123.456-7", which looks like a contract number, but there is no '
            "<award-id>123.456-7</award-id>",
            result["message"],
        )
        self.assertEqual(
            "If it is a contract number, add <award-group><funding-source>name of the funding "
            "institution</funding-source><award-id>123.456-7</award-id></award-group> inside "
            "<funding-group>. If it is not, no change is needed",
            result["advice"],
        )

    def test_number_in_notes_and_statement(self):
        for back in (
            '<fn-group><fn fn-type="financial-disclosure"><p>Grant 2019/12345-6</p></fn></fn-group>',
            '<fn-group><fn fn-type="supported-by"><p>Grant 2019/12345-6</p></fn></fn-group>',
        ):
            with self.subTest(back=back):
                results = problems(validate("", back=back))
                self.assertEqual(["contract number in <award-id>"], [r["title"] for r in results])

    def test_number_in_statement(self):
        results = problems(
            validate(
                "<funding-group><award-group><funding-source>FAPESP</funding-source></award-group>"
                "<funding-statement>Financiado pela FAPESP, processo 2019/12345-6.</funding-statement>"
                "</funding-group>"
            )
        )
        self.assertEqual(1, len(results))
        self.assertIn('"2019/12345-6"', results[0]["message"])

    def test_number_marked_as_award_id(self):
        results = validate(FUNDING, back="<ack><p>Financiado pela FAPESP, processo 2022/12345-6.</p></ack>")
        self.assertEqual([], problems(results))

    def test_same_number_reported_once_with_related(self):
        results = problems(
            validate(
                "",
                back="<ack><p>Grant 2019/12345-6</p></ack>",
                sub_articles=(
                    '<sub-article article-type="translation" id="s1" xml:lang="en"><front-stub/>'
                    "<back><ack><p>Grant 2019/12345-6</p></ack></back></sub-article>"
                ),
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(
            ["/article/sub-article/back/ack/p"], [r["xpath"] for r in results[0]["related"]]
        )


class SubArticleTest(unittest.TestCase):
    def test_funding_group_in_front_stub(self):
        results = problems(
            validate(
                FUNDING,
                sub_articles=(
                    '<sub-article article-type="translation" id="s1" xml:lang="en">\n'
                    "<front-stub><funding-group><award-group><funding-source>FAPESP</funding-source>"
                    "<award-id>2022/12345-6</award-id></award-group></funding-group></front-stub>\n"
                    "</sub-article>"
                ),
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("<funding-statement>", result["title"])
        self.assertEqual(7, result["line"])
        self.assertEqual("/article/sub-article/front-stub/funding-group", result["xpath"])
        self.assertEqual("sub-article", result["parent"])
        self.assertEqual("s1", result["parent_id"])
        self.assertEqual("translation", result["parent_article_type"])
        self.assertEqual("en", result["parent_lang"])

    def test_nested_sub_article_validated_once(self):
        results = problems(
            validate(
                FUNDING,
                sub_articles=(
                    '<sub-article article-type="reviewer-report" id="s1" xml:lang="en"><front-stub/>'
                    '<sub-article article-type="translation" id="s2" xml:lang="pt">'
                    "<front-stub><funding-group/></front-stub>"
                    "</sub-article></sub-article>"
                ),
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("s2", results[0]["parent_id"])


class OrchestratorTest(unittest.TestCase):
    def test_validate_funding_data_uses_rules(self):
        xml = etree.fromstring(
            "<article><front><article-meta>"
            f"{FUNDING}{FUNDING}"
            "</article-meta></front></article>"
        )
        rules = {"funding_data_rules": {"funding_group_uniqueness_error_level": "CRITICAL"}}
        results = problems(validate_funding_data(xml, rules))
        self.assertEqual(["CRITICAL"], [r["response"] for r in results])
        self.assertEqual({"funding_group_uniqueness_error_level": "CRITICAL"}, rules["funding_data_rules"])

    def test_validate_funding_data_uses_award_id_content_error_level(self):
        xml = etree.fromstring(
            "<article><front><article-meta>"
            f"{FUNDING.replace('2022/12345-6</award-id>', '2022/12345-6; 2018/13076-9</award-id>')}"
            "</article-meta></front></article>"
        )
        rules = {"funding_data_rules": {"award_id_content_error_level": "ERROR"}}
        results = [r for r in validate_funding_data(xml, rules) if r["title"] == "award-id content"]
        self.assertEqual(["ERROR"], [r["response"] for r in results])


if __name__ == "__main__":
    unittest.main()
