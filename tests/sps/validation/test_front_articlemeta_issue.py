import unittest

from lxml import etree

from packtools.sps.validation import xml_validations
from packtools.sps.validation.front_articlemeta_issue import (
    IssueValidation,
    PaginationValidation,
    format_issue_value,
    issue_number_and_supplement,
    parse_issue_value,
)
from tests.sps.validation.rules_for_tests import all_rules, rules as rules_for

RULES = rules_for("front_articlemeta_issue")


def xml(meta, sub_articles=""):
    return etree.fromstring(
        '<article article-type="research-article" xml:lang="en">\n'
        "<front>\n<article-meta>\n"
        f"{meta}\n"
        "</article-meta>\n</front>\n"
        f"{sub_articles}"
        "</article>"
    )


def validate(meta, params=None, sub_articles=""):
    results = IssueValidation(xml(meta, sub_articles), {**RULES, **(params or {})}).validate()
    return [r for r in results if r]


def by_title(results, title):
    return [r for r in results if r["title"] == title]


class ParseIssueValueTest(unittest.TestCase):
    def test_format_issue_value(self):
        cases = {
            "4": "4",
            "4 suppl 1": "4 suppl 1",
            "suppl 1": "suppl 1",
            "spe1": "spe1",
            "spe 1": "spe1",
            "4 spe1": "spe1",
            "Suppl. 1": "suppl 1",
            "3 suppl1": "3 suppl 1",
            "3-suppl 1": "3 suppl 1",
            "3 supl 1": "3 suppl 1",
            "4 suppl 01": "4 suppl 1",
            "nspe1": "spe1",
            "s1": "suppl 1",
            "4s1": "4 suppl 1",
            "4 suppl": None,
            "spe": None,
        }
        for issue, expected in cases.items():
            with self.subTest(issue=issue):
                self.assertEqual(expected, format_issue_value(parse_issue_value(issue)))

    def test_parse_issue_value_not_recognized(self):
        for issue in ("spa 1", "4a", "suppl a", "4-5a"):
            with self.subTest(issue=issue):
                self.assertIsNone(parse_issue_value(issue))

    def test_issue_number_and_supplement(self):
        cases = {
            "4": ("4", None),
            "4 suppl 1": ("4", "1"),
            "suppl 1": (None, "1"),
            "4 suppl": ("4", "0"),
            "spe1": ("spe1", None),
            "4a": ("4a", None),
        }
        for issue, expected in cases.items():
            with self.subTest(issue=issue):
                self.assertEqual(expected, issue_number_and_supplement(issue))


class VolumeTest(unittest.TestCase):
    def test_valid(self):
        results = by_title(validate("<volume>12</volume>"), "issue volume format")
        self.assertEqual(["OK"], [r["response"] for r in results])

    def test_leading_zero(self):
        result = by_title(validate("<volume>012</volume>"), "issue volume format")[0]
        self.assertEqual(RULES["volume_format_error_level"], result["response"])
        self.assertEqual("/article/front/article-meta/volume", result["xpath"])
        self.assertEqual(4, result["line"])
        self.assertEqual("article", result["parent"])
        self.assertEqual(
            'Line 4: The content "012" of <volume> has leading zeros', result["message"]
        )
        self.assertEqual('Replace "012" with "12"', result["advice"])

    def test_zero(self):
        result = by_title(validate("<volume>0</volume>"), "issue volume format")[0]
        self.assertEqual(RULES["volume_format_error_level"], result["response"])
        self.assertEqual(
            'Replace "0" with the volume number. Zero is not a valid volume',
            result["advice"],
        )

    def test_punctuation(self):
        result = by_title(validate("<volume>v. 12</volume>"), "issue volume format")[0]
        self.assertEqual(RULES["volume_format_error_level"], result["response"])
        self.assertEqual(
            'Line 4: The content "v. 12" of <volume> has characters other than letters and numbers',
            result["message"],
        )
        self.assertEqual(
            "Keep only the volume number in <volume>, without punctuation or spaces. "
            "Example: <volume>12</volume>",
            result["advice"],
        )


class IssueTest(unittest.TestCase):
    def issue_result(self, issue):
        results = by_title(validate(f"<issue>{issue}</issue>"), "issue format")
        self.assertEqual(1, len(results))
        return results[0]

    def test_sps_forms_are_valid(self):
        for issue in ("4", "4a", "4 suppl 1", "suppl 1", "spe1", "spe12"):
            with self.subTest(issue=issue):
                self.assertEqual("OK", self.issue_result(issue)["response"])

    def test_one_result_for_supplement_out_of_format(self):
        # antes: pontuação, maiúscula, formato e número geravam resultados à parte
        results = [r for r in validate("<issue>Suppl. 1</issue>") if r["response"] != "OK"]
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["issue_format_error_level"], result["response"])
        self.assertEqual("/article/front/article-meta/issue", result["xpath"])
        self.assertEqual(
            'Line 4: The content "Suppl. 1" of <issue> does not follow the SPS format',
            result["message"],
        )
        self.assertEqual('Replace "Suppl. 1" with "suppl 1"', result["advice"])
        self.assertEqual("suppl 1", result["expected_value"])

    def test_forms_out_of_sps(self):
        cases = {
            "spe 1": "spe1",
            "suppl1": "suppl 1",
            "s1": "suppl 1",
            "4s1": "4 suppl 1",
            "spe.1": "spe1",
            "3 supl 1": "3 suppl 1",
            "Spe1": "spe1",
            "04": "4",
            "04A": "4a",
        }
        for issue, expected in cases.items():
            with self.subTest(issue=issue):
                result = self.issue_result(issue)
                level = "number" if issue in ("04", "04A") else "issue"
                self.assertEqual(RULES[f"{level}_format_error_level"], result["response"])
                self.assertEqual(expected, result["expected_value"])
                self.assertEqual(f'Replace "{issue}" with "{expected}"', result["advice"])

    def test_missing_supplement_or_special_issue_number(self):
        cases = {"suppl": "suppl N", "4 suppl": "4 suppl N", "spe": "speN"}
        for issue, expected in cases.items():
            with self.subTest(issue=issue):
                result = self.issue_result(issue)
                self.assertEqual(RULES["issue_format_error_level"], result["response"])
                self.assertEqual(
                    "Line 4: <issue> does not have the number of the supplement or special issue",
                    result["message"],
                )
                self.assertEqual(
                    "Add the number of the supplement or special issue in <issue>, "
                    f'in the form "{expected}", where N is the number',
                    result["advice"],
                )

    def test_number_with_special_issue(self):
        result = self.issue_result("4 spe1")
        self.assertEqual(RULES["issue_format_error_level"], result["response"])
        self.assertEqual(
            'Line 4: The content "4 spe1" of <issue> has the issue number 4 together '
            "with a special issue, which SPS does not provide for",
            result["message"],
        )
        self.assertEqual(
            'Remove the issue number 4 and replace "4 spe1" with "spe1"', result["advice"]
        )

    def test_zero(self):
        result = self.issue_result("0")
        self.assertEqual(RULES["number_format_error_level"], result["response"])
        self.assertEqual(
            'Replace "0" with the issue number. If the document has no issue number, remove <issue>',
            result["advice"],
        )

    def test_consecutive_double_number_is_valid(self):
        for issue in ("5-6", "13-14"):
            with self.subTest(issue=issue):
                self.assertEqual("OK", self.issue_result(issue)["response"])

    def test_double_number_out_of_the_exception(self):
        for issue in ("6-5", "5-5", "5-8", "0-1", "05-06", "5/6", "5 - 6", "5-6 suppl 1"):
            with self.subTest(issue=issue):
                result = self.issue_result(issue)
                self.assertEqual(RULES["issue_format_error_level"], result["response"])
                self.assertEqual(
                    f'Line 4: The content "{issue}" of <issue> is not an issue number, '
                    "supplement or special issue in the SPS format",
                    result["message"],
                )

    def test_unrecognized(self):
        result = self.issue_result("4/5")
        self.assertEqual(RULES["issue_format_error_level"], result["response"])
        self.assertEqual(
            'Line 4: The content "4/5" of <issue> is not an issue number, supplement '
            "or special issue in the SPS format",
            result["message"],
        )
        self.assertIn('"4 suppl 1" (supplement of issue 4)', result["advice"])

    def test_error_levels(self):
        params = {"number_format_error_level": "ERROR", "issue_format_error_level": "WARNING"}
        number = by_title(validate("<issue>04</issue>", params), "issue format")[0]
        suppl = by_title(validate("<issue>suppl1</issue>", params), "issue format")[0]
        self.assertEqual("ERROR", number["response"])
        self.assertEqual("WARNING", suppl["response"])

    def test_more_than_one_issue(self):
        results = by_title(
            validate("<issue>4</issue>\n<issue>5</issue>"), "issue element uniqueness"
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["issue_element_uniqueness_error_level"], result["response"])
        self.assertEqual("/article/front/article-meta/issue[2]", result["xpath"])
        self.assertEqual(5, result["line"])
        self.assertEqual(
            "/article/front/article-meta/issue[1]", result["related"][0]["xpath"]
        )

    def test_supplement_element_not_allowed(self):
        results = by_title(
            validate("<issue>4</issue>\n<supplement>1</supplement>"),
            "supplement element not allowed",
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["no_supplement_element_error_level"], result["response"])
        self.assertEqual("Line 5: <supplement> is not allowed in <article-meta>", result["message"])
        self.assertEqual(
            "Remove <supplement> from <article-meta> and identify the supplement in <issue>. "
            "Example: <issue>4 suppl 1</issue>",
            result["advice"],
        )

    def test_sub_article_is_not_validated(self):
        sub = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt">'
            "<front-stub><volume>01</volume></front-stub></sub-article>"
        )
        results = validate("<volume>1</volume>", sub_articles=sub)
        self.assertEqual(["OK"], [r["response"] for r in results])


class MaxLengthTest(unittest.TestCase):
    def test_too_long(self):
        long = "1" * 33
        results = by_title(validate(f"<volume>{long}</volume>"), "max length")
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["crossref_max_length_error_level"], results[0]["response"])
        self.assertEqual(
            "Line 4: <volume> has 33 characters, but Crossref accepts at most 32",
            results[0]["message"],
        )

    def test_within_limit(self):
        self.assertEqual([], by_title(validate("<volume>12</volume>"), "max length"))


class RegisteredIssueTest(unittest.TestCase):
    params = {
        "journal_data": {
            "issues": [
                {"volume": "56", "number": "4", "supplement": "1"},
                {"volume": "56", "number": "5", "supplement": ""},
            ]
        }
    }

    def registered(self, meta, params=None):
        return by_title(validate(meta, self.params if params is None else params), "registered issue")

    def test_without_journal_data_has_no_result(self):
        self.assertEqual([], self.registered("<volume>56</volume><issue>4</issue>", {}))
        self.assertEqual(
            [],
            self.registered(
                "<volume>56</volume><issue>4</issue>", {"journal_data": {"issues": []}}
            ),
        )

    def test_registered(self):
        for meta in (
            "<volume>56</volume><issue>4 suppl 1</issue>",
            "<volume>56</volume><issue>5</issue>",
        ):
            with self.subTest(meta=meta):
                self.assertEqual("OK", self.registered(meta)[0]["response"])

    def test_registered_double_number(self):
        params = {"journal_data": {"issues": [{"volume": "3", "number": "5-6"}]}}
        result = self.registered("<volume>3</volume><issue>5-6</issue>", params)[0]
        self.assertEqual("OK", result["response"])

    def test_not_registered(self):
        result = self.registered("<volume>56</volume>\n<issue>6</issue>")[0]
        self.assertEqual(RULES["expected_issues_error_level"], result["response"])
        self.assertEqual("/article/front/article-meta/issue", result["xpath"])
        self.assertEqual(
            "/article/front/article-meta/volume", result["related"][0]["xpath"]
        )
        self.assertEqual(
            "Line 5: The issue identified by <volume> and <issue> (volume 56, number 6) "
            "is not registered for this journal",
            result["message"],
        )
        self.assertEqual(
            "Check the content of <volume> and <issue>. The registered issues are: "
            "volume 56, number 4, supplement 1; volume 56, number 5",
            result["advice"],
        )

    def test_not_registered_error_level_is_configurable(self):
        # #1534: com o cadastro informado, o padrão é CRITICAL (upload);
        # quem aceita fascículo fora da coleção (SciELO Tools) configura WARNING
        params = dict(self.params, expected_issues_error_level="WARNING")
        result = self.registered("<volume>56</volume>\n<issue>6</issue>", params)[0]
        self.assertEqual("WARNING", result["response"])
        self.assertEqual(
            "Line 5: The issue identified by <volume> and <issue> (volume 56, number 6) "
            "is not registered for this journal",
            result["message"],
        )


class RegisteredIssueLeadingZeroTest(unittest.TestCase):
    """Caso da revisão do PR #1592: zero à esquerda no XML e no cadastro."""

    def validate(self, issue, number):
        tree = etree.fromstring(
            '<article article-type="research-article" xml:lang="pt">\n'
            "<front>\n<article-meta>\n"
            "<volume>78</volume>\n"
            f"<issue>{issue}</issue>\n"
            "</article-meta>\n</front>\n</article>"
        )
        params = {"journal_data": {"issues": [{"volume": "78", "number": number, "supplement": None}]}}
        return [r for r in IssueValidation(tree, {**RULES, **params}).validate() if r]

    def test_leading_zero_in_xml_and_in_registered_issue(self):
        results = self.validate("01", "01")
        registered = by_title(results, "registered issue")
        self.assertEqual(["OK"], [r["response"] for r in registered])
        issue_format = by_title(results, "issue format")
        self.assertEqual(RULES["number_format_error_level"], issue_format[0]["response"])
        self.assertEqual(5, issue_format[0]["line"])
        self.assertEqual(
            'Line 5: The content "01" of <issue> does not follow the SPS format',
            issue_format[0]["message"],
        )
        self.assertEqual('Replace "01" with "1"', issue_format[0]["advice"])

    def test_leading_zero_only_on_one_side(self):
        for issue, number in (("01", "1"), ("1", "01")):
            with self.subTest(issue=issue, number=number):
                registered = by_title(self.validate(issue, number), "registered issue")
                self.assertEqual(["OK"], [r["response"] for r in registered])

    def test_other_number_is_not_registered(self):
        registered = by_title(self.validate("02", "01"), "registered issue")
        self.assertEqual(RULES["expected_issues_error_level"], registered[0]["response"])
        self.assertEqual(
            "Line 5: The issue identified by <volume> and <issue> (volume 78, number 2) "
            "is not registered for this journal",
            registered[0]["message"],
        )
        self.assertEqual(
            "Check the content of <volume> and <issue>. The registered issues are: "
            "volume 78, number 01",
            registered[0]["advice"],
        )


class PaginationTest(unittest.TestCase):
    def validate(self, meta, params=None):
        return PaginationValidation(xml(meta), {**RULES, **(params or {})}).validate()

    def test_valid(self):
        for meta in (
            "<volume>1</volume><fpage>1</fpage><lpage>10</lpage>",
            "<volume>1</volume><elocation-id>e1</elocation-id>",
            "",  # ahead of print
        ):
            with self.subTest(meta=meta):
                self.assertEqual("OK", self.validate(meta)["response"])

    def test_without_pagination(self):
        result = self.validate("<volume>1</volume><issue>2</issue>")
        self.assertEqual(RULES["pagination_error_level"], result["response"])
        self.assertEqual("/article/front/article-meta", result["xpath"])
        self.assertEqual(
            "Line 3: <article-meta> has neither <elocation-id> nor <fpage> and <lpage>",
            result["message"],
        )
        self.assertIn("<elocation-id>e123</elocation-id>", result["advice"])

    def test_fpage_without_lpage(self):
        result = self.validate("<volume>1</volume>\n<fpage>1</fpage>", {"pagination_error_level": "ERROR"})
        self.assertEqual("ERROR", result["response"])
        self.assertEqual("/article/front/article-meta/fpage", result["xpath"])
        self.assertEqual(
            "Line 5: <fpage> has no corresponding <lpage>", result["message"]
        )


class XMLValidationsTest(unittest.TestCase):
    def test_validate_bibliographic_strip(self):
        params = all_rules()
        params["journal_data"] = {"issues": [{"volume": "1", "number": "2"}]}
        tree = xml("<volume>1</volume><issue>2</issue><fpage>1</fpage><lpage>2</lpage>")
        results = [r for r in xml_validations.validate_bibliographic_strip(tree, params) if r]
        self.assertEqual(
            ["issue volume format", "issue format", "registered issue", "Pagination"],
            [r["title"] for r in results],
        )
        self.assertEqual({"OK"}, {r["response"] for r in results})
        # params compartilhados não são alterados
        self.assertEqual(
            {"issues": []}, params["front_articlemeta_issue_rules"]["journal_data"]
        )


if __name__ == "__main__":
    unittest.main()
