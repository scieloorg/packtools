import unittest
from datetime import date

from lxml import etree

from packtools.sps.validation.history import HistoryValidation, get_rules
from tests.sps.validation.rules_for_tests import rules as rules_for

# como em xml_validations.validate_history: article_dates_rules + history_dates_rules
RULES = {**rules_for("article_dates"), **rules_for("history_dates")}
# níveis efetivos (error_level vale para os níveis de HISTORY_LEVELS sem valor próprio)
LEVELS = get_rules(RULES)

PUB = '<pub-date publication-format="electronic" date-type="pub"><day>15</day><month>06</month><year>2024</year></pub-date>'


def d(date_type, day="10", month="03", year="2024"):
    parts = "".join(
        f"<{name}>{value}</{name}>"
        for name, value in (("day", day), ("month", month), ("year", year))
        if value is not None
    )
    attr = f' date-type="{date_type}"' if date_type is not None else ""
    return f"<date{attr}>{parts}</date>"


VALID_HISTORY = "<history>" + d("received") + d("accepted", day="20", month="05") + "</history>"


def xml(history=VALID_HISTORY, article_type="research-article", extra_meta="", sub_articles=""):
    return etree.fromstring(
        f'<article article-type="{article_type}" xml:lang="en">\n'
        f"<front><article-meta>{PUB}{extra_meta}\n{history}</article-meta></front>\n"
        f"{sub_articles}</article>"
    )


def validate(tree, params=None):
    return list(HistoryValidation(tree, {**RULES, "today": date(2024, 7, 1), **(params or {})}).validate())


def problems(results, title=None):
    return [
        r for r in results
        if r["response"] != "OK" and (title is None or r["title"].startswith(title))
    ]


class HistoryTest(unittest.TestCase):
    def test_valid(self):
        results = validate(xml())
        self.assertEqual([], problems(results))
        titles = [r["title"] for r in results]
        self.assertIn("required date: received", titles)
        self.assertIn("ordered events", titles)

    def test_more_than_one_history(self):
        results = problems(validate(xml(VALID_HISTORY + "<history/>")), "history uniqueness")
        self.assertEqual(1, len(results))
        self.assertEqual("/article/front/article-meta/history[2]", results[0]["xpath"])

    def test_date_type_missing(self):
        history = "<history>" + d("received") + d("accepted") + d(None) + "</history>"
        results = problems(validate(xml(history)))
        self.assertEqual(["date-type presence"], [r["title"] for r in results])
        self.assertEqual(
            "Line 3: <date> does not have the attribute @date-type", results[0]["message"]
        )
        self.assertEqual(
            'Add the attribute @date-type to <date>. Example: <date date-type="received">',
            results[0]["advice"],
        )

    def test_date_type_not_allowed(self):
        history = "<history>" + d("received") + d("accepted") + d("revised") + "</history>"
        results = problems(validate(xml(history)))
        self.assertEqual(["date-type value"], [r["title"] for r in results])
        self.assertEqual(
            'Line 3: In <date date-type="revised">, the value "revised" of @date-type is not allowed',
            results[0]["message"],
        )

    def test_repeated_date_type(self):
        history = "<history>" + d("received") + d("received", day="11") + d("accepted", month="05") + "</history>"
        results = problems(validate(xml(history)))
        self.assertEqual(["unique date-type", "unique date-type"], [r["title"] for r in results])
        self.assertEqual(
            ["/article/front/article-meta/history/date[2]"],
            [r["xpath"] for r in results[0]["related"]],
        )

    def test_year_required(self):
        history = "<history>" + d("received") + d("accepted") + d("preprint", day=None, month=None, year=None) + "</history>"
        results = problems(validate(xml(history)))
        self.assertEqual(["year presence for preprint"], [r["title"] for r in results])

    def test_complete_date_for_critical_types(self):
        history = "<history>" + d("received", day=None) + d("accepted") + d("preprint", day=None) + "</history>"
        results = problems(validate(xml(history)))
        self.assertEqual(["complete date for received"], [r["title"] for r in results])
        self.assertEqual(
            'Line 3: <date date-type="received"> does not have <day>; this type of '
            "date must have day, month and year",
            results[0]["message"],
        )

    def test_zero_day_is_invalid(self):
        history = "<history>" + d("received", day="00") + d("accepted") + "</history>"
        results = problems(validate(xml(history)))
        self.assertEqual(["day value"], [r["title"] for r in results])
        self.assertEqual("/article/front/article-meta/history/date[1]/day", results[0]["xpath"])

    def test_error_level_from_history_rules(self):
        history = "<history>" + d("received") + d("accepted") + d(None) + "</history>"
        results = problems(validate(xml(history), {"error_level": "WARNING"}))
        self.assertEqual(["WARNING"], [r["response"] for r in results])


class RequiredDatesTest(unittest.TestCase):
    def test_missing_accepted(self):
        results = problems(validate(xml("<history>" + d("received") + "</history>")))
        self.assertEqual(["required date: accepted"], [r["title"] for r in results])
        self.assertEqual(LEVELS["required_date_error_level"], results[0]["response"])
        self.assertEqual("/article/front/article-meta/history", results[0]["xpath"])
        self.assertEqual(
            'Line 3: <history> does not have <date date-type="accepted">, which is required',
            results[0]["message"],
        )
        self.assertEqual(
            'Add the date inside <history>. Example: <history><date date-type="accepted">'
            "<day>15</day><month>03</month><year>2024</year></date></history>",
            results[0]["advice"],
        )

    def test_without_history(self):
        results = problems(validate(xml("")))
        self.assertEqual(
            ["required date: received", "required date: accepted"],
            [r["title"] for r in results],
        )
        self.assertEqual("/article/front/article-meta", results[0]["xpath"])

    def test_exempt_article_types_have_no_result(self):
        for article_type in (
            "correction", "retraction", "partial-retraction", "addendum",
            "expression-of-concern", "editorial", "letter", "article-commentary",
            "reply", "clinical-instruction", "obituary", "other",
        ):
            with self.subTest(article_type=article_type):
                results = validate(xml("", article_type=article_type))
                self.assertEqual([], [r for r in results if r["title"].startswith("required date")])

    def test_exempt_article_types_from_json_rules(self):
        for article_type in (
            "editorial", "letter", "article-commentary", "reply",
            "clinical-instruction", "obituary", "other",
        ):
            with self.subTest(article_type=article_type):
                results = validate(xml("", article_type=article_type))
                self.assertEqual([], [r for r in results if r["title"].startswith("required date")])

    def test_research_article_without_history_is_still_critical(self):
        results = problems(validate(xml("")), "required date")
        level = LEVELS["required_date_error_level"]
        self.assertEqual(
            [("required date: received", level), ("required date: accepted", level)],
            [(r["title"], r["response"]) for r in results],
        )

    def test_exempt_sub_article_without_history(self):
        sub = '<sub-article article-type="reply" id="s1" xml:lang="en"><front-stub/></sub-article>'
        results = validate(xml(sub_articles=sub))
        self.assertEqual([], problems(results, "required date"))

    def test_exempt_dates_are_still_validated_when_present(self):
        history = "<history>" + d("received", month="13") + "</history>"
        results = problems(validate(xml(history, article_type="editorial")))
        self.assertTrue(results)
        self.assertEqual([], problems(results, "required date"))

    def test_required_by_article_type(self):
        results = problems(validate(xml("<history/>", article_type="reviewer-report")))
        self.assertEqual(["required date: reviewer-report-received"], [r["title"] for r in results])
        self.assertEqual(
            'Line 3: <history> does not have <date date-type="reviewer-report-received">, '
            "which is required for documents of type reviewer-report",
            results[0]["message"],
        )

    def test_required_by_related_article(self):
        related = '<related-article related-article-type="correction-forward" id="ra1"/>'
        results = problems(validate(xml(extra_meta=related)))
        self.assertEqual(["required date: corrected"], [r["title"] for r in results])
        self.assertEqual(
            'Line 3: <history> does not have <date date-type="corrected">, which is required '
            'because the document has <related-article related-article-type="correction-forward">',
            results[0]["message"],
        )
        self.assertEqual(
            ["/article/front/article-meta/related-article"],
            [r["xpath"] for r in results[0]["related"]],
        )

    def test_date_list_from_rules(self):
        params = {"date_list": [{"type": "received", "required": True}, {"type": "accepted", "required": False}]}
        results = problems(validate(xml("<history>" + d("received") + "</history>"), params))
        self.assertEqual([], results)

    def test_translation_without_history_is_not_validated(self):
        sub = '<sub-article article-type="translation" id="s1" xml:lang="pt"><front-stub/></sub-article>'
        self.assertEqual([], problems(validate(xml(sub_articles=sub))))

    def test_translation_with_history_is_validated(self):
        sub = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt"><front-stub>'
            "<history>" + d("received") + "</history></front-stub></sub-article>"
        )
        results = problems(validate(xml(sub_articles=sub)))
        self.assertEqual([("s1", "required date: accepted")], [(r["parent_id"], r["title"]) for r in results])

    def test_translation_uses_type_of_original(self):
        sub = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt"><front-stub>'
            "<history/></front-stub></sub-article>"
        )
        results = problems(validate(xml("", article_type="correction", sub_articles=sub)))
        self.assertEqual([], results)

    def test_sub_articles_counted_once_with_context(self):
        sub = (
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="en"><front-stub>'
            "<history>" + d("reviewer-report-received") + "</history></front-stub>"
            '<sub-article article-type="translation" id="s2" xml:lang="pt"><front-stub>'
            "<history>" + d("received") + "</history></front-stub></sub-article>"
            "</sub-article>"
        )
        results = problems(validate(xml(sub_articles=sub)))
        self.assertEqual(
            [("sub-article", "s2", "required date: reviewer-report-received")],
            [(r["parent"], r["parent_id"], r["title"]) for r in results],
        )


class LimitAndOrderTest(unittest.TestCase):
    def test_pre_pub_date_after_publication(self):
        history = "<history>" + d("received") + d("accepted", day="20", month="06") + "</history>"
        results = problems(validate(xml(history)))
        self.assertEqual(["history date limit"], [r["title"] for r in results])
        self.assertEqual(
            'Line 3: The date 2024-06-20 of <date date-type="accepted"> is later than the '
            'publication date of the document (2024-06-15, in <pub-date date-type="pub">)',
            results[0]["message"],
        )

    def test_pre_pub_date_equal_to_publication(self):
        history = "<history>" + d("received") + d("accepted", day="15", month="06") + "</history>"
        self.assertEqual([], problems(validate(xml(history))))

    def test_post_pub_date_after_limit(self):
        history = VALID_HISTORY.replace("</history>", d("corrected", day="01", month="12") + "</history>")
        results = problems(validate(xml(history)))
        self.assertEqual(["history date limit"], [r["title"] for r in results])
        self.assertEqual(
            'Line 3: The date 2024-12-01 of <date date-type="corrected"> is later than '
            "2024-08-30 (the validation date, 2024-07-01, plus 60 days)",
            results[0]["message"],
        )

    def test_limit_date_from_rules(self):
        history = VALID_HISTORY.replace("</history>", d("corrected", day="01", month="12") + "</history>")
        results = problems(validate(xml(history), {"limit_date": "2024-12-31"}))
        self.assertEqual([], results)
        results = problems(validate(xml(history), {"limit_date": "2024-11-30"}))
        self.assertEqual(
            'Line 3: The date 2024-12-01 of <date date-type="corrected"> is later than the '
            "limit date 2024-11-30 defined in the validation rules",
            results[0]["message"],
        )

    def test_order(self):
        history = "<history>" + d("received", month="05") + d("accepted", month="04") + "</history>"
        results = problems(validate(xml(history)))
        self.assertEqual(["ordered events"], [r["title"] for r in results])
        self.assertEqual("/article/front/article-meta/history/date[2]", results[0]["xpath"])
        self.assertEqual(
            'Line 3: The date 2024-04-10 of <date date-type="accepted"> is earlier than '
            '2024-05-10 of <date date-type="received">, but "received" comes before "accepted"',
            results[0]["message"],
        )
        self.assertEqual(
            ["/article/front/article-meta/history/date[1]"],
            [r["xpath"] for r in results[0]["related"]],
        )


class ReviewTest(unittest.TestCase):
    """Casos da revisão do PR #1580."""

    def tree(self, history):
        return etree.fromstring(
            '<article article-type="research-article" xml:lang="en">\n'
            "  <front>\n"
            "    <article-meta>\n"
            '      <pub-date date-type="pub" publication-format="electronic">\n'
            "        <day>10</day><month>04</month><year>2025</year>\n"
            "      </pub-date>\n"
            '      <pub-date date-type="collection" publication-format="electronic">\n'
            "        <year>2025</year>\n"
            "      </pub-date>\n"
            "      <history>\n"
            f"{history}"
            "      </history>\n"
            "    </article-meta>\n"
            "  </front>\n"
            "</article>"
        )

    def run_history(self, *dates):
        history = "".join(
            f'        <date date-type="{date_type}"><day>{day}</day><month>{month}</month><year>2025</year></date>\n'
            for date_type, day, month in dates
        )
        return list(HistoryValidation(self.tree(history), {**RULES, "today": date(2025, 5, 1)}).validate())

    def test_review_rounds_in_chronological_order(self):
        results = self.run_history(
            ("received", "01", "01"),
            ("rev-request", "01", "02"),
            ("rev-recd", "15", "02"),
            ("rev-request", "01", "03"),
            ("rev-recd", "15", "03"),
            ("accepted", "01", "04"),
        )
        self.assertEqual([], problems(results))
        self.assertNotIn("unique date-type", [r["title"] for r in results])
        self.assertIn("ordered events", [r["title"] for r in results])

    def test_review_round_before_previous_round(self):
        results = problems(self.run_history(
            ("received", "01", "01"),
            ("rev-request", "01", "02"),
            ("rev-recd", "15", "03"),
            ("rev-request", "01", "03"),
            ("rev-recd", "20", "03"),
            ("accepted", "01", "04"),
        ))
        self.assertEqual(["ordered events"], [r["title"] for r in results])
        self.assertEqual(LEVELS["history_order_error_level"], results[0]["response"])
        self.assertEqual(14, results[0]["line"])
        self.assertEqual("/article/front/article-meta/history/date[4]", results[0]["xpath"])
        self.assertEqual(
            ["/article/front/article-meta/history/date[3]"],
            [r["xpath"] for r in results[0]["related"]],
        )
        self.assertEqual(
            'Line 14: The date 2025-03-01 of <date date-type="rev-request"> (review round 2) '
            'is earlier than 2025-03-15 of <date date-type="rev-recd"> (review round 1), '
            "but review round 1 comes before review round 2",
            results[0]["message"],
        )
        self.assertEqual(
            'Check the dates of <date date-type="rev-request"> and <date date-type="rev-recd">. '
            "Each review round (rev-request, rev-recd) comes after the previous one",
            results[0]["advice"],
        )

    def test_review_received_before_request_in_same_round(self):
        results = problems(self.run_history(
            ("received", "01", "01"),
            ("rev-request", "01", "02"),
            ("rev-recd", "15", "01"),
            ("accepted", "01", "04"),
        ))
        self.assertEqual(["ordered events"], [r["title"] for r in results])
        self.assertEqual(
            'Line 13: The date 2025-01-15 of <date date-type="rev-recd"> is earlier than '
            '2025-02-01 of <date date-type="rev-request">, but "rev-request" comes before "rev-recd"',
            results[0]["message"],
        )

    def test_other_date_types_are_still_unique(self):
        results = problems(self.run_history(
            ("received", "01", "01"),
            ("rev-request", "01", "02"),
            ("rev-recd", "15", "02"),
            ("rev-request", "01", "03"),
            ("accepted", "01", "04"),
            ("accepted", "02", "04"),
        ))
        self.assertEqual(["unique date-type", "unique date-type"], [r["title"] for r in results])
        self.assertEqual([15, 16], [r["line"] for r in results])
        self.assertEqual(
            'Line 15: <date date-type="accepted"> uses the date-type "accepted", which is '
            "also used in line(s) 16",
            results[0]["message"],
        )

    def test_review_round_events_from_rules(self):
        tree = self.tree(
            '        <date date-type="received"><day>01</day><month>01</month><year>2025</year></date>\n'
            '        <date date-type="rev-request"><day>01</day><month>02</month><year>2025</year></date>\n'
            '        <date date-type="rev-request"><day>01</day><month>03</month><year>2025</year></date>\n'
            '        <date date-type="accepted"><day>01</day><month>04</month><year>2025</year></date>\n'
        )
        params = {**RULES, "today": date(2025, 5, 1), "review_round_events": []}
        results = problems(list(HistoryValidation(tree, params).validate()))
        self.assertEqual(["unique date-type", "unique date-type"], [r["title"] for r in results])

    def test_day_and_month_format_are_both_reported(self):
        tree = self.tree(
            '        <date date-type="received"><day>5</day><month>2</month><year>2025</year></date>\n'
            '        <date date-type="accepted"><day>01</day><month>04</month><year>2025</year></date>\n'
        )
        results = problems(list(HistoryValidation(tree, {**RULES, "today": date(2025, 5, 1)}).validate()))
        self.assertEqual(["month format", "day format"], [r["title"] for r in results])
        self.assertEqual(
            [LEVELS["month_format_error_level"], LEVELS["day_format_error_level"]],
            [r["response"] for r in results],
        )
        self.assertEqual([11, 11], [r["line"] for r in results])
        self.assertEqual(
            [
                "/article/front/article-meta/history/date[1]/month",
                "/article/front/article-meta/history/date[1]/day",
            ],
            [r["xpath"] for r in results],
        )
        self.assertEqual(
            [
                'Line 11: The content "2" of <month> does not follow the format MM',
                'Line 11: The content "5" of <day> does not follow the format DD',
            ],
            [r["message"] for r in results],
        )
        self.assertEqual(
            [
                'Correct "2" following the format MM. Example: 03',
                'Correct "5" following the format DD. Example: 15',
            ],
            [r["advice"] for r in results],
        )


class RulesTest(unittest.TestCase):
    def test_params_are_not_changed(self):
        params = {"error_level": "ERROR", "date_list": []}
        HistoryValidation(xml(), params)
        self.assertEqual({"error_level": "ERROR", "date_list": []}, params)

    def test_explicit_level_has_priority_over_error_level(self):
        rules = get_rules({"error_level": "WARNING", "required_date_error_level": "ERROR"})
        self.assertEqual("ERROR", rules["required_date_error_level"])
        self.assertEqual("WARNING", rules["complete_date_error_level"])


if __name__ == "__main__":
    unittest.main()
