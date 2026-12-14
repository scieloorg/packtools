import unittest

from lxml import etree

from packtools.sps.validation import xml_validations
from packtools.sps.validation.article_abstract import XMLAbstractsValidation
from tests.sps.validation.rules_for_tests import all_rules, rules as rules_for


def xml(meta, article_type="research-article", sub_articles=""):
    return etree.fromstring(
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'article-type="{article_type}" xml:lang="en">\n'
        "<front>\n<article-meta>\n"
        f"{meta}\n"
        "</article-meta>\n</front>\n"
        f"{sub_articles}"
        "</article>"
    )


# regras de cada tipo de resumo, como em XMLAbstractsValidation
PARAMS = {
    "abstract_rules": rules_for("abstract"),
    "highlight_rules": rules_for("highlight"),
    "graphical_abstract_rules": rules_for("graphical_abstract"),
    "summary_rules": rules_for("summary"),
}
RULES = PARAMS["abstract_rules"]


def level(group, name):
    """Nível esperado de ``name`` para o tipo de resumo ``group``."""
    rules = {**RULES, **PARAMS[f"{group}_rules"]}
    return rules.get(name) or rules["default_error_level"]


def validate(meta, article_type="research-article", sub_articles="", params=None):
    tree = xml(meta, article_type, sub_articles)
    params = {key: {**value, **((params or {}).get(key) or {})} for key, value in PARAMS.items()}
    return list(XMLAbstractsValidation(tree, params).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


def by_title(results, title):
    return [r for r in results if r["title"] == title]


ABSTRACT = (
    '<abstract><title>Abstract</title><p>Text.</p></abstract>\n'
    '<kwd-group xml:lang="en"><kwd>word</kwd></kwd-group>'
)


class StandardAbstractTest(unittest.TestCase):
    def test_valid(self):
        results = validate(ABSTRACT)
        self.assertEqual([], problems(results))
        self.assertEqual(["title", "kwd", "abstract"], [r["title"] for r in results])

    def test_without_kwd(self):
        results = problems(validate("<abstract><title>Abstract</title><p>Text.</p></abstract>"))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("kwd", result["title"])
        self.assertEqual(level("abstract", "kwd_error_level"), result["response"])
        self.assertEqual("/article/front/article-meta/abstract", result["xpath"])
        self.assertEqual(4, result["line"])
        self.assertEqual(
            'Line 4: <abstract> has no <kwd-group> with the keywords in the same language (xml:lang="en")',
            result["message"],
        )
        self.assertEqual(
            'Add the keywords next to <abstract>. Example: '
            '<kwd-group xml:lang="en"><kwd>keyword</kwd></kwd-group>',
            result["advice"],
        )

    def test_kwd_related(self):
        result = by_title(validate(ABSTRACT), "kwd")[0]
        self.assertEqual(
            "/article/front/article-meta/kwd-group", result["related"][0]["xpath"]
        )

    def test_trans_abstract_uses_own_lang(self):
        results = problems(
            validate(
                ABSTRACT
                + '\n<trans-abstract xml:lang="pt"><title>Resumo</title><p>T.</p></trans-abstract>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("/article/front/article-meta/trans-abstract", results[0]["xpath"])
        self.assertIn('xml:lang="pt"', results[0]["message"])

    def test_without_title(self):
        results = problems(
            validate(
                "<abstract><p>Text.</p></abstract>"
                '<kwd-group xml:lang="en"><kwd>word</kwd></kwd-group>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("title", results[0]["title"])
        self.assertEqual("Line 4: <abstract> does not have <title>", results[0]["message"])
        self.assertEqual("Add <title>Abstract</title> inside <abstract>", results[0]["advice"])

    def test_title_with_only_spaces(self):
        # revisão do #1587
        results = problems(
            validate(
                "<abstract>\n<title>   </title>\n<p>Study summary.</p>\n</abstract>\n"
                '<kwd-group xml:lang="en"><kwd>Public health</kwd></kwd-group>'
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("title", result["title"])
        self.assertEqual(level("abstract", "title_error_level"), result["response"])
        self.assertEqual(5, result["line"])
        self.assertEqual("/article/front/article-meta/abstract/title", result["xpath"])
        self.assertEqual("Line 5: <title> is empty", result["message"])
        self.assertEqual(
            "Write the content of <title>. Example: <title>Abstract</title>", result["advice"]
        )

    def test_title_with_markup_is_valid(self):
        results = validate(
            "<abstract><title><italic>Abstract</italic></title><p>Text.</p></abstract>\n"
            '<kwd-group xml:lang="en"><kwd>word</kwd></kwd-group>'
        )
        self.assertEqual([], problems(results))
        self.assertEqual("OK", by_title(results, "title")[0]["response"])

    def test_kwd_group_without_kwd(self):
        # revisão do #1587: grupo vazio ou só com <title> não atende
        for kwd_group in (
            '<kwd-group xml:lang="en"/>',
            '<kwd-group xml:lang="en"><title>Keywords</title></kwd-group>',
            '<kwd-group xml:lang="en"><title>Keywords</title><kwd> </kwd></kwd-group>',
        ):
            with self.subTest(kwd_group=kwd_group):
                results = problems(
                    validate(
                        "<abstract><title>Abstract</title><p>Study summary.</p></abstract>\n"
                        + kwd_group
                    )
                )
                self.assertEqual(1, len(results))
                result = results[0]
                self.assertEqual("kwd", result["title"])
                self.assertEqual(level("abstract", "kwd_error_level"), result["response"])
                self.assertEqual(5, result["line"])
                self.assertEqual("/article/front/article-meta/kwd-group", result["xpath"])
                self.assertEqual(
                    "/article/front/article-meta/abstract", result["related"][0]["xpath"]
                )
                self.assertEqual(
                    'Line 5: <kwd-group xml:lang="en"> has no <kwd>, so <abstract> has no '
                    "keywords in the same language",
                    result["message"],
                )
                self.assertEqual(
                    'Add one <kwd> for each keyword inside <kwd-group xml:lang="en">. '
                    "Example: <kwd>keyword</kwd>",
                    result["advice"],
                )

    def test_ok_message_has_no_python_values(self):
        for result in validate(ABSTRACT):
            self.assertNotIn("None", result["message"])
            self.assertNotIn("[", result["message"])


class AbstractTypeTest(unittest.TestCase):
    def test_invalid_type_is_reported(self):
        # antes o model descartava o resumo e a verificação nunca falhava
        results = by_title(
            validate('<abstract abstract-type="highlights"><title>H</title><p>a</p></abstract>'),
            "@abstract-type",
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["abstract_type_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 4: In <abstract abstract-type="highlights">, the value "highlights" of '
            "@abstract-type is not allowed",
            results[0]["message"],
        )
        self.assertEqual(
            'Replace "highlights" with one of the allowed values: key-points, graphical, summary',
            results[0]["advice"],
        )

    def test_empty_type(self):
        # revisão do #1587: abstract-type="" é apontado, sem "unexpected kwd"
        results = validate(
            '<abstract abstract-type=""><title>Abstract</title><p>Study summary.</p></abstract>\n'
            '<kwd-group xml:lang="en"><kwd>Public health</kwd></kwd-group>'
        )
        self.assertEqual([], by_title(results, "unexpected kwd"))
        result = by_title(results, "@abstract-type")[0]
        self.assertEqual(RULES["abstract_type_error_level"], result["response"])
        self.assertEqual(4, result["line"])
        self.assertEqual("/article/front/article-meta/abstract", result["xpath"])
        self.assertEqual(
            'Line 4: <abstract abstract-type=""> has the attribute @abstract-type with no value',
            result["message"],
        )
        self.assertEqual(
            'Remove @abstract-type from <abstract abstract-type=""> if it is a simple or '
            "structured abstract, or fill in one of the allowed values: key-points, "
            "graphical, summary",
            result["advice"],
        )

    def test_unknown_type_has_no_kwd_restriction(self):
        results = validate(
            '<abstract abstract-type="highlights"><title>H</title><p>a</p></abstract>\n'
            '<kwd-group xml:lang="en"><kwd>word</kwd></kwd-group>'
        )
        self.assertEqual([], by_title(results, "unexpected kwd"))

    def test_valid_types(self):
        for abstract_type in ("key-points", "graphical", "summary"):
            with self.subTest(abstract_type=abstract_type):
                result = by_title(
                    validate(f'<abstract abstract-type="{abstract_type}"><title>T</title></abstract>'),
                    "@abstract-type",
                )[0]
                self.assertEqual("OK", result["response"])


class KeyPointsTest(unittest.TestCase):
    def test_valid(self):
        results = validate(
            ABSTRACT
            + '<abstract abstract-type="key-points"><title>Highlights</title>'
            "<p>One</p><p>Two</p></abstract>"
        )
        self.assertEqual([], problems(results))
        self.assertIn("p", [r["title"] for r in results])

    def test_single_p(self):
        results = problems(
            validate(
                ABSTRACT
                + '\n<abstract abstract-type="key-points"><title>Highlights</title><p>One</p></abstract>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(level("highlight", "p_error_level"), results[0]["response"])
        self.assertEqual(
            'Line 6: <abstract abstract-type="key-points"> has 1 <p>, but highlights must '
            "have more than one, one for each highlight",
            results[0]["message"],
        )

    def test_list(self):
        results = problems(
            validate(
                ABSTRACT
                + '\n<abstract abstract-type="key-points"><title>Highlights</title>'
                "<p>One</p><p>Two</p>\n<list><list-item><p>a</p></list-item></list></abstract>"
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("list", results[0]["title"])
        self.assertEqual(level("highlight", "list_error_level"), results[0]["response"])
        self.assertEqual("/article/front/article-meta/abstract[2]/list", results[0]["xpath"])
        self.assertEqual(
            'Replace <list> with one <p> for each highlight in <abstract abstract-type="key-points">',
            results[0]["advice"],
        )

    def test_kwd_of_standard_abstract_in_same_lang_is_not_reported(self):
        # o <kwd-group> pertence ao resumo simples do mesmo idioma
        results = validate(
            ABSTRACT
            + '<abstract abstract-type="key-points"><title>H</title><p>1</p><p>2</p></abstract>'
        )
        self.assertEqual([], by_title(results, "unexpected kwd"))

    def test_kwd_only_with_special_abstract(self):
        results = by_title(
            validate(
                '<abstract abstract-type="summary"><title>In brief</title><p>1</p></abstract>\n'
                '<kwd-group xml:lang="en"><kwd>word</kwd></kwd-group>',
                article_type="editorial",
            ),
            "unexpected kwd",
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(level("summary", "kwd_error_level"), result["response"])
        self.assertEqual("/article/front/article-meta/kwd-group", result["xpath"])
        self.assertEqual(
            "/article/front/article-meta/abstract", result["related"][0]["xpath"]
        )
        self.assertEqual(
            'Line 5: <kwd-group xml:lang="en"> is associated by language only with '
            '<abstract abstract-type="summary">, but abstracts of type "summary" do not have keywords',
            result["message"],
        )


class GraphicalTest(unittest.TestCase):
    def test_valid(self):
        results = validate(
            ABSTRACT
            + '<abstract abstract-type="graphical"><title>Visual abstract</title>'
            '<p><fig id="va1"><graphic xlink:href="a.jpg"/></fig></p></abstract>'
        )
        self.assertEqual([], problems(results))

    def test_without_graphic(self):
        results = problems(
            validate(
                ABSTRACT
                + '\n<abstract abstract-type="graphical"><title>Visual</title><p>x</p></abstract>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("graphic", results[0]["title"])
        self.assertEqual(level("graphical_abstract", "graphic_error_level"), results[0]["response"])
        self.assertEqual(
            'Line 6: <abstract abstract-type="graphical"> does not have <graphic>',
            results[0]["message"],
        )


class PresenceTest(unittest.TestCase):
    def test_required_and_missing(self):
        results = by_title(validate("<title-group/>"), "abstract")
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["article_type_requires_abstract_error_level"], result["response"])
        self.assertEqual("/article/front/article-meta", result["xpath"])
        self.assertEqual(
            'Line 3: <article-meta> has no <abstract>, which is required for '
            'article-type="research-article"',
            result["message"],
        )

    def test_required_sub_article_abstract_does_not_count(self):
        sub = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt">'
            "<front-stub><abstract><title>Resumo</title><p>T.</p></abstract>"
            '<kwd-group xml:lang="pt"><kwd>p</kwd></kwd-group></front-stub></sub-article>'
        )
        results = by_title(validate("", sub_articles=sub), "abstract")
        self.assertEqual(
            [RULES["article_type_requires_abstract_error_level"]], [r["response"] for r in results]
        )

    def test_unexpected(self):
        results = by_title(validate(ABSTRACT, article_type="editorial"), "abstract")
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["article_type_unexpects_abstract_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 4: <abstract> is not expected in documents with article-type="editorial"',
            results[0]["message"],
        )

    def test_unexpected_and_absent(self):
        results = by_title(validate("", article_type="editorial"), "abstract")
        self.assertEqual(["OK"], [r["response"] for r in results])

    def test_neutral_and_unknown(self):
        self.assertEqual(
            ["OK"], [r["response"] for r in by_title(validate("", article_type="data-article"), "abstract")]
        )
        self.assertEqual([], by_title(validate("", article_type="xyz"), "abstract"))

    def test_rules(self):
        params = {"abstract_rules": {"article_type_requires_abstract_error_level": "WARNING"}}
        results = by_title(validate("", params=params), "abstract")
        self.assertEqual(["WARNING"], [r["response"] for r in results])


class SubArticleTest(unittest.TestCase):
    def test_sub_article_context_and_lang(self):
        sub = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt">\n'
            "<front-stub>\n<abstract><title>Resumo</title><p>T.</p></abstract>\n"
            "</front-stub>\n</sub-article>"
        )
        results = problems(validate(ABSTRACT, sub_articles=sub))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("sub-article", result["parent"])
        self.assertEqual("s1", result["parent_id"])
        self.assertEqual("pt", result["parent_lang"])
        self.assertEqual("/article/sub-article/front-stub/abstract", result["xpath"])
        self.assertIn('xml:lang="pt"', result["message"])

    def test_nested_sub_article_counted_once(self):
        sub = (
            '<sub-article article-type="reviewer-report" id="r1" xml:lang="en">'
            "<front-stub/>"
            '<sub-article article-type="translation" id="r1pt" xml:lang="pt">'
            "<front-stub><abstract><title>Resumo</title><p>T.</p></abstract></front-stub>"
            "</sub-article></sub-article>"
        )
        results = by_title(validate(ABSTRACT, sub_articles=sub), "kwd")
        self.assertEqual(
            ["/article/front/article-meta/abstract", "/article/sub-article/sub-article/front-stub/abstract"],
            [r["xpath"] for r in results],
        )
        self.assertEqual("r1pt", results[1]["parent_id"])


class XMLValidationsTest(unittest.TestCase):
    def test_validate_abstracts_with_default_rules(self):
        params = all_rules()
        results = list(xml_validations.validate_abstracts(xml(ABSTRACT), params))
        self.assertEqual([], problems(results))


if __name__ == "__main__":
    unittest.main()
