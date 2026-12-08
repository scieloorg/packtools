import unittest

from lxml import etree

from packtools.sps.validation.article_data_availability import (
    DataAvailabilityValidation,
)

SEC = (
    '<sec sec-type="data-availability" specific-use="data-available">'
    "<title>Data availability</title><p>Data at https://osf.io/x</p></sec>"
)
FN = (
    '<fn-group><fn fn-type="data-availability" specific-use="data-in-article" id="fn1">'
    "<p>The data are in the article.</p></fn></fn-group>"
)


def article(back="", body="", article_type="research-article", sub_articles=""):
    return (
        f'<article article-type="{article_type}" xml:lang="en">\n'
        f"<body>{body}</body>\n"
        f"<back>{back}</back>\n"
        f"{sub_articles}"
        "</article>"
    )


def translation(back="", lang="pt", id="s1"):
    return (
        f'<sub-article article-type="translation" id="{id}" xml:lang="{lang}">\n'
        f"<back>{back}</back>\n"
        "</sub-article>"
    )


def validate(xml, params=None):
    return list(
        DataAvailabilityValidation(etree.fromstring(xml), params).validate_data_availability()
    )


def problems(results):
    return [r for r in results if r["response"] != "OK"]


class PresenceTest(unittest.TestCase):
    def test_required_and_present_in_sec(self):
        results = validate(article(SEC))
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["data availability statement", "data availability mode"],
            [r["title"] for r in results],
        )
        self.assertEqual("/article/back/sec", results[0]["xpath"])
        self.assertEqual("sec", results[1]["item"])

    def test_required_and_present_in_fn(self):
        results = validate(article(FN))
        self.assertEqual([], problems(results))
        self.assertEqual("fn", results[1]["item"])
        self.assertEqual("/article/back/fn-group/fn", results[1]["xpath"])

    def test_required_and_present_in_body(self):
        self.assertEqual([], problems(validate(article(body=SEC))))

    def test_required_and_missing(self):
        results = validate(article())
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("CRITICAL", result["response"])
        self.assertEqual("article", result["item"])
        self.assertEqual("/article", result["xpath"])
        self.assertEqual(1, result["line"])
        self.assertEqual("data availability statement", result["expected_value"])
        self.assertIsNone(result["got_value"])
        self.assertEqual(
            'Line 1: <article article-type="research-article" xml:lang="en"> has no data '
            "availability statement, which is required in documents of type research-article",
            result["message"],
        )
        self.assertEqual(
            "Add the data availability statement in <back> as a section or as a footnote "
            '<fn fn-type="data-availability" specific-use="...">. Example: '
            '<sec sec-type="data-availability" specific-use="data-available">'
            "<title>Data availability</title><p>...</p></sec>. In specific-use, use one of: "
            "data-available, data-available-upon-request, data-not-available, uninformed, "
            "data-in-article",
            result["advice"],
        )

    def test_unknown_type_is_required(self):
        self.assertEqual(1, len(problems(validate(article(article_type="unknown")))))

    def test_optional(self):
        self.assertEqual([], validate(article(article_type="editorial")))
        results = validate(article(SEC, article_type="editorial"))
        self.assertEqual(["data availability mode"], [r["title"] for r in results])

    def test_unexpected_and_absent(self):
        results = validate(article(article_type="correction"))
        self.assertEqual(1, len(results))
        self.assertEqual("OK", results[0]["response"])

    def test_unexpected_and_present(self):
        results = problems(validate(article(SEC, article_type="correction")))
        self.assertEqual(1, len(results))
        self.assertEqual("/article/back/sec", results[0]["xpath"])
        self.assertEqual("/article", results[0]["related"][0]["xpath"])
        self.assertEqual(
            'Line 3: <sec sec-type="data-availability" specific-use="data-available"> is a '
            "data availability statement, which is not expected in documents of type correction",
            results[0]["message"],
        )
        self.assertEqual(
            'Remove <sec sec-type="data-availability" specific-use="data-available">, or check '
            'whether article-type="correction" is correct',
            results[0]["advice"],
        )

    def test_rules_from_params(self):
        params = {"article-types": {"editorial": "required"}}
        self.assertEqual(1, len(problems(validate(article(article_type="editorial"), params))))


class TranslationTest(unittest.TestCase):
    def test_translation_without_statement(self):
        results = problems(validate(article(SEC, sub_articles=translation())))
        self.assertEqual(1, len(results))
        self.assertEqual("sub-article", results[0]["parent"])
        self.assertEqual("s1", results[0]["parent_id"])
        self.assertEqual("pt", results[0]["parent_lang"])
        self.assertEqual("/article/sub-article", results[0]["xpath"])

    def test_translation_with_statement(self):
        results = validate(article(SEC, sub_articles=translation(SEC)))
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["article", "sub-article", "article", "sub-article"],
            [r["parent"] for r in results],
        )

    def test_translation_with_same_lang_is_validated_separately(self):
        results = problems(validate(article(SEC, sub_articles=translation(lang="en"))))
        self.assertEqual(["s1"], [r["parent_id"] for r in results])

    def test_reviewer_report_is_not_validated(self):
        sub = (
            '<sub-article article-type="reviewer-report" id="r1" xml:lang="en">'
            "<back/></sub-article>"
        )
        self.assertEqual([], problems(validate(article(SEC, sub_articles=sub))))

    def test_nested_translation_counted_once(self):
        nested = translation(SEC.replace("data-available", "bad"), lang="es", id="s2")
        sub = (
            '<sub-article article-type="reviewer-report" id="r1" xml:lang="en">'
            f"<back/>{nested}</sub-article>"
        )
        results = problems(validate(article(SEC, sub_articles=sub)))
        self.assertEqual(1, len(results))
        self.assertEqual("s2", results[0]["parent_id"])
        self.assertEqual("data availability mode", results[0]["title"])


    def test_reviewer_report_translation_inside_article_translation(self):
        # revisão do #1589 (estrutura de 2176-4573-bak-21-02-e70143.xml): s4
        # traduz o parecer s1, e não o artigo; parecer tem a declaração
        # opcional, então s4 não é cobrada
        report = (
            '<sub-article article-type="reviewer-report" id="{id}" xml:lang="{lang}">'
            "<back/></sub-article>"
        )
        sub = (
            report.format(id="s1", lang="pt")
            + report.format(id="s2", lang="pt")
            + '<sub-article article-type="translation" id="s3" xml:lang="en">\n'
            f"<back>{FN}</back>\n"
            '<sub-article article-type="translation" id="s4" xml:lang="en"><back/></sub-article>\n'
            + report.format(id="s5", lang="en")
            + "</sub-article>"
        )
        results = validate(article(SEC, article_type="research-article", sub_articles=sub))
        self.assertEqual([], problems(results))
        self.assertEqual(
            [
                ("data availability statement", None),
                ("data availability statement", "s3"),
                ("data availability mode", None),
                ("data availability mode", "s3"),
            ],
            [(r["title"], r["parent_id"]) for r in results],
        )


class SpecificUseTest(unittest.TestCase):
    def test_missing(self):
        sec = '<sec sec-type="data-availability"><p>x</p></sec>'
        results = problems(validate(article(sec)))
        self.assertEqual(1, len(results))
        self.assertEqual("data availability mode", results[0]["title"])
        self.assertEqual("/article/back/sec", results[0]["xpath"])
        self.assertEqual(
            'Line 3: <sec sec-type="data-availability"> does not have the attribute '
            "@specific-use, which tells whether the data are available",
            results[0]["message"],
        )
        self.assertEqual(
            'Add to <sec sec-type="data-availability"> the attribute specific-use with one of: '
            "data-available, data-available-upon-request, data-not-available, uninformed, "
            'data-in-article. Example: specific-use="data-available"',
            results[0]["advice"],
        )

    def test_invalid(self):
        fn = '<fn-group><fn fn-type="data-availability" specific-use="open"><p>x</p></fn></fn-group>'
        results = problems(validate(article(fn)))
        self.assertEqual(1, len(results))
        self.assertEqual("fn", results[0]["item"])
        self.assertEqual("open", results[0]["got_value"])
        self.assertEqual(
            'Line 3: In <fn fn-type="data-availability" specific-use="open">, the value "open" '
            "of @specific-use is not one of the types of data availability",
            results[0]["message"],
        )
        self.assertEqual(
            'Replace "open" with one of the allowed values: data-available, '
            "data-available-upon-request, data-not-available, uninformed, data-in-article",
            results[0]["advice"],
        )

    def test_each_statement_is_validated(self):
        results = validate(article(SEC + FN))
        self.assertEqual(
            ["/article/back/sec", "/article/back/fn-group/fn"],
            [r["xpath"] for r in results if r["title"] == "data availability mode"],
        )


if __name__ == "__main__":
    unittest.main()
