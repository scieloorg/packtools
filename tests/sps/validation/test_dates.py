import unittest
from datetime import date

from lxml import etree

from packtools.sps.validation.dates import (
    FulltextDatesValidation,
    date_value,
    publication_date,
)
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("article_dates")

PUB = '<pub-date publication-format="electronic" date-type="pub"><day>15</day><month>01</month><year>2025</year></pub-date>'
COLLECTION = '<pub-date publication-format="electronic" date-type="collection"><year>2025</year></pub-date>'
TODAY = date(2025, 2, 1)


def xml(meta=PUB + COLLECTION, sub_articles=""):
    return etree.fromstring(
        '<article article-type="research-article" xml:lang="en">\n'
        f"<front><article-meta>{meta}</article-meta></front>\n"
        f"{sub_articles}</article>"
    )


def validate(tree, **rules):
    return list(FulltextDatesValidation(tree, {**RULES, "today": TODAY, **rules}).validate())


def problems(results, title=None):
    return [
        r for r in results
        if r["response"] != "OK" and (title is None or r["title"] == title)
    ]


class PresenceTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual([], problems(validate(xml())))

    def test_pub_missing(self):
        results = problems(validate(xml(COLLECTION)))
        self.assertEqual(["pub-date pub presence"], [r["title"] for r in results])
        self.assertEqual(RULES["pub_date_presence_error_level"], results[0]["response"])
        self.assertEqual("/article/front/article-meta", results[0]["xpath"])
        self.assertEqual(
            "Line 2: <article-meta> does not have the publication date of the "
            'document (<pub-date date-type="pub">)',
            results[0]["message"],
        )
        self.assertEqual(
            'Add <pub-date publication-format="electronic" date-type="pub"> with '
            "<day>, <month> and <year>",
            results[0]["advice"],
        )

    def test_collection_missing(self):
        results = problems(validate(xml(PUB)))
        self.assertEqual(["pub-date collection presence"], [r["title"] for r in results])

    def test_old_pub_type(self):
        meta = (
            '<pub-date publication-format="electronic" pub-type="epub"><day>15</day><month>01</month><year>2025</year></pub-date>'
            '<pub-date publication-format="electronic" pub-type="collection"><year>2025</year></pub-date>'
        )
        self.assertEqual([], problems(validate(xml(meta))))

    def test_presence_not_required_in_sub_article(self):
        sub = '<sub-article article-type="translation" id="s1" xml:lang="pt"><front-stub/></sub-article>'
        self.assertEqual([], problems(validate(xml(sub_articles=sub))))


class PubDateTest(unittest.TestCase):
    def test_publication_format(self):
        results = problems(validate(xml(PUB.replace("electronic", "print") + COLLECTION)))
        self.assertEqual(["pub-date publication-format"], [r["title"] for r in results])
        self.assertEqual(
            'Line 2: In <pub-date publication-format="print" date-type="pub">, the '
            'value "print" of @publication-format is not allowed',
            results[0]["message"],
        )

    def test_pub_without_day(self):
        results = problems(validate(xml(PUB.replace("<day>15</day>", "") + COLLECTION)))
        self.assertEqual(["pub-date pub day"], [r["title"] for r in results])
        self.assertEqual(
            'Line 2: <pub-date publication-format="electronic" date-type="pub"> does not have <day>',
            results[0]["message"],
        )

    def test_collection_with_day(self):
        results = problems(validate(xml(PUB + COLLECTION.replace("<year>", "<day>01</day><month>01</month><year>"))))
        self.assertEqual(["pub-date collection day"], [r["title"] for r in results])
        self.assertEqual("/article/front/article-meta/pub-date[2]/day", results[0]["xpath"])

    def test_collection_with_season(self):
        meta = PUB + COLLECTION.replace("<year>", "<season>Jan-Feb</season><year>")
        self.assertEqual([], problems(validate(xml(meta))))

    def test_duplicated(self):
        results = problems(validate(xml(PUB + PUB + COLLECTION)))
        self.assertEqual(["pub-date pub uniqueness"], [r["title"] for r in results])
        self.assertEqual("/article/front/article-meta/pub-date[2]", results[0]["xpath"])
        self.assertEqual(
            'Line 2: There is more than one <pub-date date-type="pub"> (lines 2, 2); only one is allowed',
            results[0]["message"],
        )
        self.assertEqual(["/article/front/article-meta/pub-date[1]"], [r["xpath"] for r in results[0]["related"]])

    def test_collection_year_in_far_future(self):
        results = problems(validate(xml(PUB + COLLECTION.replace("2025", "2027"))))
        self.assertIn("year value", [r["title"] for r in results])


class DatePartsTest(unittest.TestCase):
    def test_format(self):
        results = problems(validate(xml(PUB.replace("<month>01</month>", "<month>1</month>") + COLLECTION)))
        self.assertEqual(["month format"], [r["title"] for r in results])
        self.assertEqual(
            'Line 2: The content "1" of <month> does not follow the format MM',
            results[0]["message"],
        )
        self.assertEqual('Correct "1" following the format MM. Example: 03', results[0]["advice"])

    def test_zero_day_and_month_are_invalid(self):
        meta = PUB.replace("<day>15</day><month>01</month>", "<day>00</day><month>00</month>") + COLLECTION
        results = problems(validate(xml(meta)))
        self.assertEqual(["month value"], [r["title"] for r in results])
        self.assertEqual(RULES["month_value_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 2: The month "00" of <pub-date publication-format="electronic" date-type="pub"> does not exist',
            results[0]["message"],
        )

    def test_day_does_not_exist(self):
        meta = PUB.replace("<day>15</day><month>01</month>", "<day>30</day><month>02</month>") + COLLECTION
        results = problems(validate(xml(meta)))
        self.assertEqual(["day value"], [r["title"] for r in results])
        self.assertEqual(
            'Line 2: The day "30" of <pub-date publication-format="electronic" '
            'date-type="pub"> does not exist in 02/2025',
            results[0]["message"],
        )

    def test_date_value(self):
        tree = xml()
        self.assertEqual(date(2025, 1, 15), date_value(tree.find(".//pub-date")))
        self.assertIsNone(date_value(tree.findall(".//pub-date")[1]))
        self.assertEqual(date(2025, 1, 15), publication_date(tree))


class PubDateLimitsTest(unittest.TestCase):
    def test_future(self):
        results = problems(validate(xml(PUB.replace("2025", "2029") + COLLECTION.replace("2025", "2026"))))
        self.assertEqual(["pub-date pub not in future"], [r["title"] for r in results])
        self.assertEqual(
            "Line 2: The publication date 2029-01-15 is later than 2025-02-08 "
            "(today, 2025-02-01, plus 7 days)",
            results[0]["message"],
        )

    def test_within_tolerance(self):
        meta = PUB.replace("<day>15</day><month>01</month>", "<day>05</day><month>02</month>") + COLLECTION
        self.assertEqual([], problems(validate(xml(meta))))

    def test_too_far_before_collection(self):
        meta = PUB.replace("2025", "2023") + COLLECTION.replace("2025", "2026")
        results = problems(validate(xml(meta)))
        self.assertEqual(["pub-date pub not too far before collection"], [r["title"] for r in results])
        self.assertEqual(
            "Line 2: The publication date 2023-01-15 is more than 12 months before the "
            'year of the issue (2026, in <pub-date date-type="collection">)',
            results[0]["message"],
        )
        self.assertEqual(1, len(results[0]["related"]))

    def test_tolerance_from_rules(self):
        meta = PUB.replace("2025", "2023") + COLLECTION.replace("2025", "2026")
        results = validate(xml(meta), pub_date_past_collection_tolerance_months=40)
        self.assertEqual([], problems(results))


class ReviewTest(unittest.TestCase):
    """Casos da revisão do PR #1580."""

    def test_invalid_collection_year_is_reported_and_group_continues(self):
        tree = etree.fromstring(
            '<article article-type="research-article" xml:lang="en">\n'
            "  <front>\n"
            "    <article-meta>\n"
            '      <pub-date date-type="pub" publication-format="electronic">\n'
            "        <day>15</day><month>01</month><year>2025</year>\n"
            "      </pub-date>\n"
            '      <pub-date date-type="collection" publication-format="electronic">\n'
            "        <year>0000</year>\n"
            "      </pub-date>\n"
            "    </article-meta>\n"
            "  </front>\n"
            "</article>"
        )
        results = validate(tree)
        errors = problems(results)
        self.assertEqual(["year value"], [r["title"] for r in errors])
        self.assertEqual(RULES["year_value_error_level"], errors[0]["response"])
        self.assertEqual(8, errors[0]["line"])
        self.assertEqual("/article/front/article-meta/pub-date[2]/year", errors[0]["xpath"])
        self.assertEqual(
            'Line 8: The year "0000" of <pub-date date-type="collection" '
            'publication-format="electronic"> does not exist',
            errors[0]["message"],
        )
        self.assertEqual(
            'Correct <year> of <pub-date date-type="collection" '
            'publication-format="electronic"> with the year with 4 digits. Example: 2024',
            errors[0]["advice"],
        )
        # sem comparação com o ano do fascículo
        titles = [r["title"] for r in results]
        self.assertNotIn("pub-date pub not too far before collection", titles)
        self.assertIn("pub-date pub not in future", titles)

    def test_valid_collection_year_is_compared(self):
        results = validate(xml(PUB + COLLECTION.replace("2025", "0001")))
        self.assertIn(
            "pub-date pub not too far before collection",
            [r["title"] for r in results if r["response"] == "OK"],
        )

    def test_superscript_year_is_format_error(self):
        results = problems(validate(xml(PUB + COLLECTION.replace("2025", "202²"))))
        self.assertEqual(["year format"], [r["title"] for r in results])

    def test_day_and_month_format_are_both_reported(self):
        meta = PUB.replace("<day>15</day><month>01</month>", "<day>5</day><month>2</month>") + COLLECTION
        results = problems(validate(xml(meta)))
        self.assertEqual(["month format", "day format"], [r["title"] for r in results])
        self.assertEqual(
            [
                'Line 2: The content "2" of <month> does not follow the format MM',
                'Line 2: The content "5" of <day> does not follow the format DD',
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


class SubArticleTest(unittest.TestCase):
    def test_sub_article_pub_date_is_validated_once_with_context(self):
        sub = (
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="en"><front-stub>'
            '<pub-date publication-format="electronic" date-type="pub"><day>31</day><month>02</month><year>2025</year></pub-date>'
            "</front-stub>"
            '<sub-article article-type="reply" id="s2" xml:lang="en"><front-stub>'
            '<pub-date date-type="pub"><day>01</day><month>02</month><year>2025</year></pub-date>'
            "</front-stub></sub-article></sub-article>"
        )
        results = problems(validate(xml(sub_articles=sub)))
        self.assertEqual(
            [("s1", "day value"), ("s2", "pub-date publication-format")],
            [(r["parent_id"], r["title"]) for r in results],
        )

    def test_params_are_not_changed(self):
        params = {"today": TODAY}
        validate(xml(), **params)
        FulltextDatesValidation(xml(), params)
        self.assertEqual({"today": TODAY}, params)


if __name__ == "__main__":
    unittest.main()
