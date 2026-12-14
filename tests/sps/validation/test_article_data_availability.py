import unittest
from contextvars import Context

from lxml import etree

from packtools.sps import i18n
from packtools.sps.validation.article_data_availability import (
    DataAvailabilityValidation,
)
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("data_availability")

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
        DataAvailabilityValidation(
            etree.fromstring(xml), {**RULES, **(params or {})}
        ).validate_data_availability()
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
        self.assertEqual(RULES["error_level"], result["response"])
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
        # tradução do parecer (dentro do parecer) com declaração: não é
        # esperada; não conta como declaração do parecer nem do artigo
        nested = translation(SEC.replace("data-available", "bad"), lang="es", id="s2")
        sub = (
            '<sub-article article-type="reviewer-report" id="r1" xml:lang="en">'
            f"<back/>{nested}</sub-article>"
        )
        results = problems(validate(article(SEC, sub_articles=sub)))
        self.assertEqual(1, len(results))
        self.assertEqual("s2", results[0]["parent_id"])
        self.assertEqual("/article/sub-article/sub-article/back/sec", results[0]["xpath"])
        self.assertEqual("unexpected", results[0]["validation_type"])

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


REVIEWER_REPORT = (
    '<sub-article article-type="reviewer-report" id="{id}" xml:lang="{lang}">\n'
    "<back>{back}</back>\n"
    "</sub-article>"
)


class OutsideArticleAndTranslationTest(unittest.TestCase):
    """Declaração só pode estar em <article> e nas traduções do artigo."""

    def test_reviewer_report_with_statement(self):
        sub = REVIEWER_REPORT.format(id="r1", lang="en", back=SEC)
        results = validate(article(SEC, sub_articles=sub))
        self.assertEqual(
            [("data availability statement", "OK"), ("data availability mode", "OK"),
             ("data availability statement", RULES["error_level"])],
            [(r["title"], r["response"]) for r in results],
        )
        result = results[-1]
        self.assertEqual("/article/sub-article/back/sec", result["xpath"])
        self.assertEqual(5, result["line"])
        self.assertEqual("sub-article", result["parent"])
        self.assertEqual("r1", result["parent_id"])
        self.assertEqual("/article/sub-article", result["related"][0]["xpath"])
        self.assertEqual(
            'Line 5: <sec sec-type="data-availability" specific-use="data-available"> is a '
            'data availability statement in <sub-article article-type="reviewer-report" '
            'id="r1" xml:lang="en">, which is not expected: the statement belongs only to '
            "the article and its translations",
            result["message"],
        )
        self.assertEqual(
            'Move <sec sec-type="data-availability" specific-use="data-available"> to <back> '
            'of <article> or of the article translation (<sub-article article-type="translation">), '
            "or remove it",
            result["advice"],
        )

    def test_reviewer_report_without_statement(self):
        sub = REVIEWER_REPORT.format(id="r1", lang="en", back="")
        self.assertEqual(
            ["article"], [r["parent"] for r in validate(article(SEC, sub_articles=sub))
                          if r["title"] == "data availability statement"],
        )

    def test_response_with_statement(self):
        sub = (
            '<response response-type="reply" id="resp1" xml:lang="en">\n'
            f"<back>{FN}</back>\n"
            "</response>"
        )
        results = problems(validate(article(SEC, sub_articles=sub)))
        self.assertEqual(1, len(results))
        self.assertEqual("/article/response/back/fn-group/fn", results[0]["xpath"])
        self.assertEqual("response", results[0]["parent"])
        self.assertEqual(5, results[0]["line"])

    def test_error_level_from_params(self):
        sub = REVIEWER_REPORT.format(id="r1", lang="en", back=SEC)
        results = problems(validate(article(SEC, sub_articles=sub), {"error_level": "WARNING"}))
        self.assertEqual(["WARNING"], [r["response"] for r in results])

    def test_statement_in_article_translation_and_in_reviewer_report_translation(self):
        # tradução do parecer dentro da tradução do artigo (com correspondente
        # r1 no original): a declaração da tradução do artigo (s3) é válida, a
        # da tradução do parecer (s4) não é esperada; cada uma contada uma vez
        sub = (
            REVIEWER_REPORT.format(id="r1", lang="pt", back="")
            + '<sub-article article-type="translation" id="s3" xml:lang="es">\n'
            f"<back>{SEC}</back>\n"
            + translation(FN, lang="es", id="s4")
            + "</sub-article>"
        )
        results = validate(article(SEC, sub_articles=sub))
        self.assertEqual(
            [
                ("data availability statement", None, "OK"),
                ("data availability statement", "s3", "OK"),
                ("data availability mode", None, "OK"),
                ("data availability mode", "s3", "OK"),
                ("data availability statement", "s4", RULES["error_level"]),
            ],
            [(r["title"], r["parent_id"], r["response"]) for r in results],
        )
        self.assertEqual(
            "/article/sub-article[2]/sub-article/back/fn-group/fn", results[-1]["xpath"]
        )

    def test_reviewer_report_translation_without_counterpart(self):
        # caso do #1653: tradução de parecer dentro da tradução do artigo sem
        # <sub-article> correspondente no original (article_type é None); não é
        # mais cobrada "in documents of type None"
        sub = (
            '<sub-article article-type="translation" id="s3" xml:lang="es">\n'
            f"<back>{SEC}</back>\n"
            + translation(lang="es", id="s4")
            + "</sub-article>"
        )
        results = validate(article(SEC, sub_articles=sub))
        self.assertEqual([], problems(results))
        self.assertNotIn("s4", [r["parent_id"] for r in results])
        self.assertFalse(any("None" in r["message"] for r in results))

    def test_reviewer_report_translation_without_counterpart_with_statement(self):
        sub = (
            '<sub-article article-type="translation" id="s3" xml:lang="es">\n'
            f"<back>{SEC}</back>\n"
            + translation(SEC, lang="es", id="s4")
            + "</sub-article>"
        )
        results = problems(validate(article(SEC, sub_articles=sub)))
        self.assertEqual(["s4"], [r["parent_id"] for r in results])
        self.assertNotIn("None", results[0]["message"])

    def test_message_is_localized(self):
        sub = REVIEWER_REPORT.format(id="r1", lang="en", back=SEC)
        xml = article(SEC, sub_articles=sub)
        expected = {
            "pt_BR": (
                'Linha 5: <sec sec-type="data-availability" specific-use="data-available"> é uma '
                "declaração de disponibilidade de dados em "
                '<sub-article article-type="reviewer-report" id="r1" xml:lang="en">, o que não '
                "é esperado: a declaração pertence só ao artigo e às suas traduções",
                'Mova <sec sec-type="data-availability" specific-use="data-available"> para o '
                '<back> de <article> ou da tradução do artigo '
                '(<sub-article article-type="translation">), ou remova-o',
            ),
            "es": (
                'Línea 5: <sec sec-type="data-availability" specific-use="data-available"> es una '
                "declaración de disponibilidad de datos en "
                '<sub-article article-type="reviewer-report" id="r1" xml:lang="en">, lo que no '
                "se espera: la declaración pertenece solo al artículo y a sus traducciones",
                'Mueva <sec sec-type="data-availability" specific-use="data-available"> al '
                '<back> de <article> o de la traducción del artículo '
                '(<sub-article article-type="translation">), o elimínelo',
            ),
        }
        for locale, (message, advice) in expected.items():
            with self.subTest(locale=locale):
                def run():
                    i18n.set_locale(locale)
                    return problems(validate(xml))[0]

                result = Context().run(run)
                self.assertEqual(message, result["message"])
                self.assertEqual(advice, result["advice"])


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
