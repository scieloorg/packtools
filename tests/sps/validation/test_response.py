import unittest

from lxml import etree

from packtools.sps.validation.response import ResponseValidation, validate_response
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("response")


VALID = (
    '<response response-type="reply" xml:lang="en" id="r1">'
    "<front-stub><article-title>Reply</article-title></front-stub>"
    "<body><p>Text.</p></body>"
    "</response>"
)


# validações do conjunto de <response> do documento (#1662), testadas em
# ResponseSetTest; os demais testes olham cada <response>
SET_TITLES = ("response article type", "response count")


def validate_all(responses, sub_articles="", rules=None, article_type="letter"):
    xml = (
        f'<article article-type="{article_type}" xml:lang="en">\n'
        "<body><p>Letter.</p></body>\n"
        f"{responses}\n"
        f"{sub_articles}"
        "</article>"
    )
    return list(ResponseValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate())


def validate(responses, sub_articles="", rules=None):
    return [r for r in validate_all(responses, sub_articles, rules) if r["title"] not in SET_TITLES]


def response(index, lang="en"):
    return VALID.replace('id="r1"', f'id="r{index}"').replace('xml:lang="en"', f'xml:lang="{lang}"')


def problems(results):
    return [r for r in results if r["response"] != "OK"]


class ResponseValidTest(unittest.TestCase):
    def test_valid_response(self):
        results = validate(VALID)
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["@response-type", "@response-type", "@xml:lang", "@id", "<front-stub>", "<body>"],
            [r["title"] for r in results],
        )
        self.assertEqual("/article/response", results[0]["xpath"])
        self.assertEqual(3, results[0]["line"])
        self.assertEqual("article", results[0]["parent"])
        self.assertEqual("letter", results[0]["parent_article_type"])
        self.assertEqual(
            '<response response-type="reply" xml:lang="en" id="r1">',
            results[0]["xml"],
        )

    def test_no_response(self):
        self.assertEqual([], validate(""))

    def test_response_inside_body_is_ignored(self):
        xml = (
            '<article article-type="letter"><body>'
            '<response id="r1"/></body></article>'
        )
        self.assertEqual(
            [], list(ResponseValidation(etree.fromstring(xml)).validate())
        )


class ResponseAttributesTest(unittest.TestCase):
    def test_missing_response_type(self):
        results = problems(
            validate(VALID.replace(' response-type="reply"', ""))
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["response_type_presence_error_level"], result["response"])
        self.assertEqual("@response-type", result["sub_item"])
        self.assertEqual(
            'Line 3: <response xml:lang="en" id="r1"> does not have the attribute @response-type',
            result["message"],
        )
        self.assertEqual(
            'Add the attribute @response-type to <response xml:lang="en" id="r1">. '
            'Example: <response response-type="reply">',
            result["advice"],
        )

    def test_invalid_response_type(self):
        results = problems(validate(VALID.replace('"reply"', '"addendum"')))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["response_type_value_error_level"], result["response"])
        self.assertEqual("addendum", result["got_value"])
        self.assertEqual(["reply"], result["expected_value"])
        self.assertEqual(
            'Line 3: In <response response-type="addendum" xml:lang="en" id="r1">, '
            'the value "addendum" of @response-type is not allowed',
            result["message"],
        )
        self.assertEqual(
            'Replace "addendum" with one of the allowed values: reply',
            result["advice"],
        )

    def test_missing_xml_lang(self):
        results = problems(validate(VALID.replace(' xml:lang="en"', "")))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["xml_lang_presence_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: <response response-type="reply" id="r1"> does not have the attribute @xml:lang',
            results[0]["message"],
        )
        self.assertEqual(
            'Add the attribute @xml:lang to <response response-type="reply" id="r1"> '
            'with the language of the response. Example: <response xml:lang="en">',
            results[0]["advice"],
        )

    def test_missing_id(self):
        results = problems(validate(VALID.replace(' id="r1"', "")))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["id_presence_error_level"], results[0]["response"])
        self.assertEqual(
            'Add the attribute @id to <response response-type="reply" xml:lang="en">. '
            'Example: <response id="r1">',
            results[0]["advice"],
        )

    def test_custom_error_levels(self):
        results = problems(
            validate(
                '<response xml:lang="en" id="r1"><front-stub/><body/></response>',
                rules={"response_type_presence_error_level": "WARNING"},
            )
        )
        self.assertEqual(["WARNING"], [r["response"] for r in results])


class ResponseChildrenTest(unittest.TestCase):
    def test_missing_front_stub(self):
        results = problems(
            validate(
                '<response response-type="reply" xml:lang="en" id="r1">'
                "<body><p>Text.</p></body></response>"
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["front_stub_presence_error_level"], result["response"])
        self.assertEqual("<front-stub>", result["title"])
        self.assertEqual("/article/response", result["xpath"])
        self.assertEqual(
            'Line 3: <response response-type="reply" xml:lang="en" id="r1"> does not have <front-stub>',
            result["message"],
        )
        self.assertEqual(
            'Add <front-stub> inside <response response-type="reply" xml:lang="en" id="r1">, '
            "with the metadata of the response (title, authors, affiliations)",
            result["advice"],
        )

    def test_missing_body(self):
        results = problems(
            validate(
                '<response response-type="reply" xml:lang="en" id="r1">'
                "<front-stub/></response>"
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["body_presence_error_level"], results[0]["response"])
        self.assertEqual(
            'Add <body> inside <response response-type="reply" xml:lang="en" id="r1">, '
            "with the text of the response",
            results[0]["advice"],
        )

    def test_body_of_nested_element_does_not_count(self):
        results = problems(
            validate(
                '<response response-type="reply" xml:lang="en" id="r1">'
                "<front-stub><body/></front-stub></response>"
            )
        )
        self.assertEqual(["<body>"], [r["title"] for r in results])

    def test_present_child_points_to_child(self):
        results = validate(VALID)
        front_stub = [r for r in results if r["title"] == "<front-stub>"][0]
        self.assertEqual("/article/response/front-stub", front_stub["xpath"])


class ResponseIdUniquenessTest(unittest.TestCase):
    def test_duplicated_id(self):
        results = problems(
            validate(
                VALID,
                sub_articles=(
                    '<sub-article article-type="translation" id="s1" xml:lang="pt">'
                    "<front-stub/><body/>"
                    + VALID.replace('xml:lang="en"', 'xml:lang="pt"')
                    + "</sub-article>"
                ),
            )
        )
        self.assertEqual(2, len(results))
        first, second = results
        self.assertEqual(RULES["id_uniqueness_error_level"], first["response"])
        self.assertEqual("uniqueness", first["validation_type"])
        self.assertEqual("/article/response", first["xpath"])
        self.assertEqual("/article/sub-article/response", second["xpath"])
        self.assertEqual("sub-article", second["parent"])
        self.assertEqual("s1", second["parent_id"])
        self.assertEqual(
            "/article/sub-article/response", first["related"][0]["xpath"]
        )
        self.assertEqual("/article/response", second["related"][0]["xpath"])
        self.assertEqual(
            'Line 3: <response response-type="reply" xml:lang="en" id="r1"> uses the @id "r1", '
            "which is also used in line(s) 4",
            first["message"],
        )

    def test_distinct_ids(self):
        results = validate(VALID + VALID.replace('id="r1"', 'id="r2"'))
        self.assertEqual([], problems(results))


class ResponseSubArticleTest(unittest.TestCase):
    def test_response_in_sub_article(self):
        results = problems(
            validate(
                "",
                sub_articles=(
                    '<sub-article article-type="translation" id="s1" xml:lang="pt">'
                    '<response response-type="reply" id="r2"><front-stub/><body/></response>'
                    "</sub-article>"
                ),
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("@xml:lang", results[0]["title"])
        self.assertEqual("/article/sub-article/response", results[0]["xpath"])
        self.assertEqual("sub-article", results[0]["parent"])
        self.assertEqual("s1", results[0]["parent_id"])
        self.assertEqual("pt", results[0]["parent_lang"])

    def test_nested_sub_article_counted_once(self):
        results = problems(
            validate(
                "",
                sub_articles=(
                    '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
                    '<sub-article article-type="translation" id="s2" xml:lang="pt">'
                    '<response id="r2" xml:lang="pt"><front-stub/><body/></response>'
                    "</sub-article></sub-article>"
                ),
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("@response-type", results[0]["title"])
        self.assertEqual("s2", results[0]["parent_id"])
        self.assertEqual(
            "/article/sub-article/sub-article/response", results[0]["xpath"]
        )


class ResponseSetTest(unittest.TestCase):
    """#1662: <response> só em carta ou comentário, e só com mais de uma resposta."""

    def set_results(self, *args, **kwargs):
        return {r["title"]: r for r in validate_all(*args, **kwargs) if r["title"] in SET_TITLES}

    def test_letter_with_two_responses(self):
        results = self.set_results(response(1) + response(2))
        self.assertEqual(["OK", "OK"], [r["response"] for r in results.values()])

    def test_commentary_with_two_responses(self):
        results = self.set_results(response(1) + response(2), article_type="article-commentary")
        self.assertEqual(["OK", "OK"], [r["response"] for r in results.values()])

    def test_research_article_with_two_responses(self):
        result = self.set_results(response(1) + response(2), article_type="research-article")["response article type"]
        self.assertEqual(RULES["article_type_error_level"], result["response"])
        self.assertEqual("/article/response[1]", result["xpath"])
        self.assertEqual("article", result["parent"])
        self.assertEqual(
            'Line 3: <response response-type="reply" xml:lang="en" id="r1"> is in a document with '
            '@article-type="research-article", but <response> is only used in "letter", "article-commentary"',
            result["message"],
        )
        self.assertEqual(
            "Check @article-type of <article>. <response> groups the replies to a letter or commentary",
            result["advice"],
        )

    def test_letter_with_one_response(self):
        results = self.set_results(response(1))
        self.assertEqual("OK", results["response article type"]["response"])
        result = results["response count"]
        self.assertEqual(RULES["response_count_error_level"], result["response"])
        self.assertEqual(
            'Line 3: <response response-type="reply" xml:lang="en" id="r1"> is the only response of the '
            "document, but <response> is only used for two or more responses",
            result["message"],
        )
        self.assertEqual(
            'Replace <response response-type="reply" xml:lang="en" id="r1"> with <sub-article '
            'article-type="reply">. Example: <sub-article article-type="reply" xml:lang="pt" id="S1">',
            result["advice"],
        )

    def test_commentary_with_one_response(self):
        result = self.set_results(response(1), article_type="article-commentary")["response count"]
        self.assertEqual(RULES["response_count_error_level"], result["response"])

    def test_without_response_there_is_no_result(self):
        self.assertEqual({}, self.set_results("", article_type="research-article"))

    def test_sub_article_uses_the_article_type_of_article(self):
        sub_article = (
            '<sub-article article-type="translation" xml:lang="pt" id="s1">'
            "<front-stub/>" + response(3, "pt") + response(4, "pt") + "</sub-article>"
        )
        results = [
            r for r in validate_all(response(1) + response(2), sub_article, article_type="research-article")
            if r["title"] == "response article type"
        ]
        self.assertEqual(["article", "sub-article"], [r["parent"] for r in results])
        self.assertEqual([RULES["article_type_error_level"]] * 2, [r["response"] for r in results])

    def test_responses_are_counted_per_document(self):
        sub_article = (
            '<sub-article article-type="translation" xml:lang="pt" id="s1">'
            "<front-stub/>" + response(3, "pt") + "</sub-article>"
        )
        results = [
            (r["parent"], r["response"])
            for r in validate_all(response(1) + response(2), sub_article)
            if r["title"] == "response count"
        ]
        self.assertEqual([("article", "OK"), ("sub-article", RULES["response_count_error_level"])], results)

    def test_allowed_article_types_are_configurable(self):
        rules = {"allowed_article_types": ["research-article"]}
        result = self.set_results(response(1) + response(2), rules=rules, article_type="research-article")
        self.assertEqual("OK", result["response article type"]["response"])

    def test_levels_are_configurable(self):
        rules = {"article_type_error_level": "WARNING", "response_count_error_level": "INFO"}
        results = self.set_results(response(1), rules=rules, article_type="research-article")
        self.assertEqual("WARNING", results["response article type"]["response"])
        self.assertEqual("INFO", results["response count"]["response"])


class ValidateResponseFunctionTest(unittest.TestCase):
    def test_partial_rules_are_merged_with_defaults(self):
        node = etree.fromstring('<response response-type="reply" xml:lang="en" id="r1"/>')
        rules = {
            "front_stub_presence_error_level": RULES["front_stub_presence_error_level"],
            "body_presence_error_level": "WARNING",
        }
        expected = dict(rules)
        results = problems(list(validate_response(node, rules)))
        self.assertEqual(
            [RULES["front_stub_presence_error_level"], "WARNING"],
            [r["response"] for r in results],
        )
        self.assertEqual(expected, rules)


if __name__ == "__main__":
    unittest.main()
