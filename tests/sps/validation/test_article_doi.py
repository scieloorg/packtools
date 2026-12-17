import unittest
from unittest.mock import patch

from lxml import etree

from packtools.sps.validation.article_doi import ArticleDoiValidation
from packtools.sps.validation.xml_validations import validate_article_ids
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("article_doi")


ARTICLE_META = (
    '<article-id pub-id-type="doi">10.1590/main</article-id>'
    "<title-group><article-title>Título</article-title></title-group>"
    '<contrib-group><contrib contrib-type="author"><name><surname>Silva</surname>'
    "<given-names>Ana</given-names></name></contrib></contrib-group>"
)


def translation(doi="10.1590/en", id="s1", extra=""):
    return (
        f'<sub-article article-type="translation" id="{id}" xml:lang="en">\n'
        f'<front-stub><article-id pub-id-type="doi">{doi}</article-id>'
        "<title-group><article-title>Title</article-title></title-group></front-stub>\n"
        f"{extra}</sub-article>\n"
    )


def xmltree(article_meta=ARTICLE_META, sub_articles=""):
    return etree.fromstring(
        '<article article-type="research-article" xml:lang="pt">\n'
        f"<front><article-meta>\n{article_meta}\n</article-meta></front>\n"
        f"{sub_articles}"
        "</article>"
    )


def validate(article_meta=ARTICLE_META, sub_articles="", rules=None):
    return list(
        ArticleDoiValidation(
            xmltree(article_meta, sub_articles), {**RULES, **(rules or {})}
        ).validate()
    )


def problems(results):
    return [r for r in results if r["response"] != "OK"]


class DoiPresenceTest(unittest.TestCase):
    def test_valid(self):
        results = validate(sub_articles=translation())
        self.assertEqual([], problems(results))
        self.assertEqual(["DOI", "DOI format"] * 2, [r["title"] for r in results])

    def test_missing_in_article(self):
        results = problems(validate("<title-group/>"))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["error_level"], result["response"])
        self.assertEqual("/article/front/article-meta", result["xpath"])
        self.assertEqual(
            'Line 2: <article-meta> does not have the DOI (<article-id pub-id-type="doi">)',
            result["message"],
        )
        self.assertEqual(
            'Add <article-id pub-id-type="doi">10.1590/0103-5053.20140192</article-id> '
            "inside <article-meta>, with the DOI of the document",
            result["advice"],
        )

    def test_empty_doi_is_missing(self):
        results = problems(validate('<article-id pub-id-type="doi"> </article-id>'))
        self.assertEqual(["DOI"], [r["title"] for r in results])

    def test_required_in_translation(self):
        results = problems(
            validate(
                sub_articles=(
                    '<sub-article article-type="translation" id="s1" xml:lang="en">\n'
                    "<front-stub/></sub-article>"
                )
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        # nível próprio da tradução (decisão da usuária no #1590), configurável
        self.assertEqual(RULES["translation_doi_presence_error_level"], result["response"])
        self.assertEqual("/article/sub-article/front-stub", result["xpath"])
        self.assertEqual(6, result["line"])
        self.assertEqual("sub-article", result["parent"])
        self.assertEqual("s1", result["parent_id"])
        self.assertEqual("translation", result["parent_article_type"])
        self.assertEqual("en", result["parent_lang"])
        self.assertEqual(
            'Line 6: <front-stub> does not have the DOI (<article-id pub-id-type="doi">)',
            result["message"],
        )

    def test_translation_level_is_configurable(self):
        # decisão da usuária no #1590: nível da tradução sem DOI configurável
        sub_article = (
            '<sub-article article-type="translation" id="s1" xml:lang="en">\n'
            "<front-stub/></sub-article>"
        )
        for level in ("ERROR", "CRITICAL"):
            with self.subTest(level=level):
                results = problems(
                    validate(
                        sub_articles=sub_article,
                        rules={"translation_doi_presence_error_level": level},
                    )
                )
                self.assertEqual([level], [r["response"] for r in results])
                self.assertEqual(
                    'Line 6: <front-stub> does not have the DOI (<article-id pub-id-type="doi">)',
                    results[0]["message"],
                )

    def test_article_level_is_not_the_translation_level(self):
        results = problems(
            validate(
                "<title-group/>",
                sub_articles=(
                    '<sub-article article-type="translation" id="s1" xml:lang="en">\n'
                    "<front-stub/></sub-article>"
                ),
                rules={"error_level": "CRITICAL", "translation_doi_presence_error_level": "WARNING"},
            )
        )
        self.assertEqual(
            [("article-meta", "CRITICAL"), ("front-stub", "WARNING")],
            [(r["xpath"].split("/")[-1], r["response"]) for r in results],
        )

    def test_not_required_in_embedded_reviewer_report_and_reply(self):
        # XML da revisão do #1590: parecer e resposta incorporados ao artigo
        # (SPS 1.10: com exceção das traduções, sub-articles não têm DOI)
        tree = etree.fromstring(
            '<article article-type="research-article" xml:lang="en">\n'
            "  <front>\n"
            "    <article-meta>\n"
            '      <article-id pub-id-type="doi">10.1590/0074-02760250154</article-id>\n'
            "    </article-meta>\n"
            "  </front>\n"
            '  <sub-article article-type="reviewer-report" id="SA1" xml:lang="en">\n'
            "    <front-stub>\n"
            "      <title-group><article-title>Reviewer report</article-title></title-group>\n"
            "    </front-stub>\n"
            "  </sub-article>\n"
            '  <sub-article article-type="reply" id="SA2" xml:lang="en">\n'
            "    <front-stub>\n"
            "      <title-group><article-title>Reply to reviewer</article-title></title-group>\n"
            "    </front-stub>\n"
            "  </sub-article>\n"
            "</article>"
        )
        results = list(ArticleDoiValidation(tree, RULES).validate())
        self.assertEqual([], problems(results))
        self.assertEqual(["DOI", "DOI format"], [r["title"] for r in results])
        self.assertEqual(["article", "article"], [r["parent"] for r in results])

    def test_not_required_in_translation_of_reviewer_report(self):
        nested = (
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="pt">'
            "<front-stub/>"
            '<sub-article article-type="translation" id="s2" xml:lang="en">'
            "<front-stub/></sub-article>"
            "</sub-article>"
        )
        self.assertEqual([], problems(validate(sub_articles=nested)))

    def test_required_in_reviewer_report_published_as_article(self):
        tree = etree.fromstring(
            '<article article-type="reviewer-report" xml:lang="en">\n'
            "<front><article-meta>\n"
            "<title-group><article-title>Reviewer report</article-title></title-group>\n"
            "</article-meta></front>\n"
            "</article>"
        )
        results = problems(ArticleDoiValidation(tree, RULES).validate())
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["error_level"], result["response"])
        self.assertEqual("/article/front/article-meta", result["xpath"])
        self.assertEqual(2, result["line"])
        self.assertEqual("reviewer-report", result["parent_article_type"])
        self.assertEqual(
            'Line 2: <article-meta> does not have the DOI (<article-id pub-id-type="doi">)',
            result["message"],
        )
        self.assertEqual(
            'Add <article-id pub-id-type="doi">10.1590/0103-5053.20140192</article-id> '
            "inside <article-meta>, with the DOI of the document",
            result["advice"],
        )

    def test_not_required_in_response(self):
        results = validate(sub_articles='<response id="r1" xml:lang="en"><front-stub/></response>')
        self.assertEqual([], problems(results))


class DoiFormatTest(unittest.TestCase):
    def test_invalid_format(self):
        results = problems(validate('<article-id pub-id-type="doi">10.1590/ação</article-id>'))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("DOI format", result["title"])
        self.assertEqual("/article/front/article-meta/article-id", result["xpath"])
        self.assertEqual(
            'Line 3: The content "10.1590/ação" of <article-id pub-id-type="doi"> does not follow '
            "the format 10.XXXX/suffix (suffix with only letters, digits and - . _ ; : ( ) /)",
            result["message"],
        )
        self.assertTrue(result["advice"].endswith("Example: 10.1590/0103-5053.20140192"))

    def test_valid_formats(self):
        for doi in (
            "10.1590/abc",
            "10.12345/a_b;c(d)/e-f.g",
            # revisão do #1590: registrado no Crossref
            "10.51694/AdvWeedSci/2026;44:0011",
        ):
            with self.subTest(doi=doi):
                results = validate(f'<article-id pub-id-type="doi">{doi}</article-id>')
                self.assertEqual([], problems(results))


    def test_colon_in_suffix(self):
        # revisão do #1590: 2675-9462-aws-44-e020250106.xml, linha 18
        results = validate('<article-id pub-id-type="doi">10.51694/AdvWeedSci/2026;44:0011</article-id>')
        result = [r for r in results if r["title"] == "DOI format"][0]
        self.assertEqual("OK", result["response"])
        self.assertEqual(3, result["line"])
        self.assertEqual("10.51694/AdvWeedSci/2026;44:0011", result["got_value"])

class DoiUniquenessTest(unittest.TestCase):
    def test_translation_with_same_doi_reported_once_per_node(self):
        results = problems(validate(sub_articles=translation("10.1590/main")))
        self.assertEqual(["unique DOI", "unique DOI"], [r["title"] for r in results])
        main, trans = results
        self.assertEqual("/article/front/article-meta/article-id", main["xpath"])
        self.assertEqual(["/article/sub-article/front-stub/article-id"], [r["xpath"] for r in main["related"]])
        self.assertEqual("s1", trans["parent_id"])
        self.assertEqual(
            'Line 6: <article-id pub-id-type="doi"> uses the DOI "10.1590/main", which is also used in line(s) 3',
            trans["message"],
        )
        self.assertEqual(
            'Each DOI must be used only once. Change "10.1590/main" so that it is different in each element',
            trans["advice"],
        )

    def test_translation_level(self):
        results = problems(
            validate(
                sub_articles=translation("10.1590/main"),
                rules={"unique_error_level": "CRITICAL", "translation_doi_error_level": "WARNING"},
            )
        )
        self.assertEqual(["CRITICAL", "WARNING"], [r["response"] for r in results])

    def test_nested_sub_article_counted_once(self):
        nested = (
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
            '<front-stub><article-id pub-id-type="doi">10.1590/r1</article-id></front-stub>'
            + translation("10.1590/r1", "s2")
            + "</sub-article>"
        )
        results = problems(validate(sub_articles=nested))
        self.assertEqual(2, len(results))
        self.assertEqual(["s1", "s2"], [r["parent_id"] for r in results])


class DoiRegisteredTest(unittest.TestCase):
    def test_skipped_by_default(self):
        with patch("packtools.sps.validation.article_doi.check_doi_is_registered") as check:
            results = validate()
        check.assert_not_called()
        self.assertNotIn("registered DOI", [r["title"] for r in results])

    def test_crossref_when_not_skipped(self):
        with patch("packtools.sps.validation.article_doi.check_doi_is_registered") as check:
            check.return_value = {"valid": True}
            results = validate(rules={"skip_doi_check": False})
        check.assert_called_once()
        self.assertEqual("OK", results[-1]["response"])

    def test_data_given_to_callable(self):
        received = []

        def get_data(data):
            received.append(data)
            return {"valid": True}

        validate(sub_articles=translation(), rules={"doi_api_get": get_data})
        self.assertEqual(["10.1590/main", "10.1590/en"], [d["value"] for d in received])
        self.assertEqual(["Título", "Title"], [d["article_title"] for d in received])
        self.assertEqual([["Silva, Ana"], ["Silva, Ana"]], [d["authors"] for d in received])

    def test_registered_for_another_document(self):
        def get_data(data):
            return {"valid": False, "registered": {"all_titles": ["Outro"], "authors": ["Souza, Rui"]}}

        results = problems(validate(rules={"doi_api_get": get_data}))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["registered_doi_error_level"], result["response"])
        self.assertEqual(
            'Line 3: The DOI "10.1590/main" of <article-id pub-id-type="doi"> is registered for '
            'another document: "Outro" (Souza, Rui)',
            result["message"],
        )
        self.assertEqual(
            'Check that "10.1590/main" is the DOI of "Título" (Silva, Ana). If it is, the DOI '
            "registration must be updated with the title and authors of the document",
            result["advice"],
        )

    def test_unable_to_check(self):
        get_data = lambda data: {"exception_msg": "timeout"}
        results = problems(validate(rules={"doi_api_get": get_data}))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["unchecked_registered_doi_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: It was not possible to check whether the DOI "10.1590/main" of '
            '<article-id pub-id-type="doi"> is already registered for another document',
            results[0]["message"],
        )
        self.assertEqual(
            "Check at https://doi.org/10.1590/main that the DOI is not used by another work. "
            "The DOI of a new article may not be registered yet; if it is, it must belong "
            'to "Título"',
            results[0]["advice"],
        )


class OrchestratorTest(unittest.TestCase):
    def params(self, **rules):
        return {
            "article_ids_rules": {},
            "article_doi_rules": {"skip_doi_check": True, "doi_api_get": None, **rules},
        }

    def test_skip_doi_check_is_honored(self):
        params = self.params()
        with patch("packtools.sps.validation.article_doi.check_doi_is_registered") as check:
            results = list(validate_article_ids(xmltree(), params))
        check.assert_not_called()
        self.assertNotIn("registered DOI", [r["title"] for r in results])
        self.assertEqual({"skip_doi_check": True, "doi_api_get": None}, params["article_doi_rules"])

    def test_doi_api_get_from_params(self):
        params = self.params()
        params["doi_api_get"] = lambda data: {"valid": True}
        results = list(validate_article_ids(xmltree(), params))
        self.assertIn("registered DOI", [r["title"] for r in results])
        self.assertIsNone(params["article_doi_rules"]["doi_api_get"])


if __name__ == "__main__":
    unittest.main()
