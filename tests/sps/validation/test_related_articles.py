import unittest

from lxml import etree

from packtools.sps.validation.related_articles import XMLRelatedArticlesValidation
from packtools.sps.validation.xml_validations import validate_related_articles
from tests.sps.validation.rules_for_tests import all_rules, rules as rules_for

TYPE_RULES = {
    "article-types-and-related-article-types": {
        "correction": {
            "required_related_article_types": ["corrected-article"],
            "acceptable_related_article_types": ["addendum"],
        },
        "reply": {
            "required_related_article_types": [],
            "required_one_of_related_article_types": ["letter", "commentary"],
            "acceptable_related_article_types": [],
        },
        "research-article": {
            "required_related_article_types": [],
            "acceptable_related_article_types": ["preprint", "commentary"],
        },
        "reviewer-report": {
            "required_related_article_types": ["reviewed-article"],
            "acceptable_related_article_types": [],
        },
    },
}

RULES = rules_for("related_article", **TYPE_RULES)

VALID = (
    '<related-article related-article-type="corrected-article" id="ra1" '
    'xlink:href="10.1590/abc.123" ext-link-type="doi"/>'
)


def validate(meta, article_type="correction", sub_articles="", rules=None):
    xml = (
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'article-type="{article_type}" xml:lang="en">\n'
        f"<front><article-meta>\n{meta}\n</article-meta></front>\n"
        f"{sub_articles}"
        "</article>"
    )
    return list(
        XMLRelatedArticlesValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate()
    )


def problems(results):
    return [r for r in results if r["response"] != "OK"]


class ValidRelatedArticleTest(unittest.TestCase):
    def test_valid(self):
        results = validate(VALID)
        self.assertEqual([], problems(results))
        self.assertEqual(
            [
                "Required related articles",
                "@related-article-type",
                "Related article type",
                "@id",
                "@ext-link-type",
                "Related article doi preference",
                "@xlink:href",
                "Related article attribute order",
            ],
            [r["title"] for r in results],
        )
        for r in results:
            self.assertEqual("/article/front/article-meta/related-article", r["xpath"])
            self.assertEqual(3, r["line"])
            self.assertEqual("article", r["parent"])
            self.assertEqual("correction", r["parent_article_type"])
            self.assertEqual("en", r["parent_lang"])

    def test_preprint_with_uri(self):
        results = validate(
            '<related-article related-article-type="preprint" id="pp1" '
            'xlink:href="https://preprints.scielo.org/123" ext-link-type="uri"/>',
            article_type="research-article",
        )
        self.assertEqual([], problems(results))


class AttributesTest(unittest.TestCase):
    def test_missing_related_article_type(self):
        results = problems(
            validate(
                '<related-article id="ra1" xlink:href="10.1590/abc" ext-link-type="doi"/>',
                article_type="research-article",
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["related_article_type_presence_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: <related-article id="ra1" xlink:href="10.1590/abc" ext-link-type="doi"> '
            "does not have the attribute @related-article-type",
            results[0]["message"],
        )

    def test_invalid_related_article_type(self):
        # a mensagem é a do valor não permitido, e não "@xlink:href is required"
        results = problems(
            validate(
                '<related-article related-article-type="errata" id="ra1" '
                'xlink:href="10.1590/abc" ext-link-type="uri"/>',
                article_type="research-article",
            )
        )
        self.assertEqual(
            ["@related-article-type", "@xlink:href"], [r["title"] for r in results]
        )
        self.assertEqual(RULES["related_article_type_value_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: In <related-article related-article-type="errata" id="ra1" '
            'xlink:href="10.1590/abc" ext-link-type="uri">, the value "errata" of '
            "@related-article-type is not allowed",
            results[0]["message"],
        )
        self.assertIn('Replace "errata" with one of the allowed values: corrected-article,', results[0]["advice"])

    def test_missing_id(self):
        results = problems(
            validate(
                '<related-article related-article-type="corrected-article" '
                'xlink:href="10.1590/abc" ext-link-type="doi"/>'
            )
        )
        self.assertEqual(["@id"], [r["title"] for r in results])
        self.assertEqual(RULES["id_error_level"], results[0]["response"])
        self.assertTrue(results[0]["advice"].endswith('Example: <related-article id="ra1">'))

    def test_missing_ext_link_type_reported_once(self):
        results = problems(
            validate(
                '<related-article related-article-type="corrected-article" id="ra1" '
                'xlink:href="10.1590/abc"/>'
            )
        )
        self.assertEqual(["@ext-link-type"], [r["title"] for r in results])
        self.assertEqual(RULES["ext_link_type_presence_error_level"], results[0]["response"])

    def test_invalid_ext_link_type_reported_once(self):
        results = problems(
            validate(
                '<related-article related-article-type="corrected-article" id="ra1" '
                'xlink:href="10.1590/abc" ext-link-type="DOI"/>'
            )
        )
        self.assertEqual(["@ext-link-type"], [r["title"] for r in results])
        self.assertEqual(RULES["ext_link_type_value_error_level"], results[0]["response"])
        self.assertEqual(
            'Replace "DOI" with one of the allowed values: doi, uri', results[0]["advice"]
        )

    def test_missing_xlink_href_reported_once(self):
        results = problems(
            validate(
                '<related-article related-article-type="corrected-article" id="ra1" '
                'ext-link-type="doi"/>'
            )
        )
        self.assertEqual(["@xlink:href"], [r["title"] for r in results])
        self.assertEqual(RULES["xlink_href_presence_error_level"], results[0]["response"])
        self.assertEqual(
            'Add the attribute @xlink:href to <related-article related-article-type="corrected-article" '
            'id="ra1" ext-link-type="doi">. Example: <related-article '
            'xlink:href="10.1590/0101-3173.2022.v45n1.p139" ext-link-type="doi">',
            results[0]["advice"],
        )


class LinkTest(unittest.TestCase):
    def test_invalid_doi(self):
        results = problems(
            validate(
                '<related-article related-article-type="corrected-article" id="ra1" '
                'xlink:href="https://doi.org/10.1590/abc" ext-link-type="doi"/>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["doi_format_error_level"], results[0]["response"])
        self.assertEqual("format", results[0]["validation_type"])
        self.assertEqual(
            'Line 3: In <related-article related-article-type="corrected-article" id="ra1" '
            'xlink:href="https://doi.org/10.1590/abc" ext-link-type="doi">, the value '
            '"https://doi.org/10.1590/abc" of @xlink:href does not follow the format DOI',
            results[0]["message"],
        )
        self.assertEqual(
            'Write in @xlink:href only the DOI, starting with "10." and without '
            '"https://doi.org/". Example: 10.1590/0101-3173.2022.v45n1.p139',
            results[0]["advice"],
        )

    def test_invalid_uri(self):
        results = problems(
            validate(
                '<related-article related-article-type="preprint" id="ra1" '
                'xlink:href="preprints.scielo.org" ext-link-type="uri"/>',
                article_type="research-article",
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(
            'Correct "preprints.scielo.org" following the format URI. '
            "Example: https://www.example.org/article",
            results[0]["advice"],
        )

    def test_doi_preference(self):
        results = problems(
            validate(
                '<related-article related-article-type="corrected-article" id="ra1" '
                'xlink:href="https://www.example.org/a" ext-link-type="uri"/>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["doi_preference_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: <related-article related-article-type="corrected-article" id="ra1" '
            'xlink:href="https://www.example.org/a" ext-link-type="uri"> has '
            'ext-link-type="uri", but for related-article-type="corrected-article" '
            "the link should be a DOI",
            results[0]["message"],
        )
        self.assertTrue(
            results[0]["advice"].endswith(
                'The value "uri" is recommended only for: reviewer-report, preprint'
            )
        )


class TypeForArticleTypeTest(unittest.TestCase):
    def test_type_not_expected(self):
        results = problems(
            validate(
                VALID + '<related-article related-article-type="letter" id="ra2" '
                'xlink:href="10.1590/def" ext-link-type="doi"/>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("Related article type", results[0]["title"])
        self.assertEqual(RULES["type_error_level"], results[0]["response"])
        self.assertEqual("/article/front/article-meta/related-article[2]", results[0]["xpath"])
        self.assertEqual(
            'Check whether related-article-type="letter" is correct. In documents of type '
            "correction, use one of: corrected-article, addendum",
            results[0]["advice"],
        )

    def test_without_rules_for_article_type(self):
        # sem regra para o tipo: não há "Provide one of: []"
        results = validate(
            '<related-article related-article-type="letter" id="ra2" '
            'xlink:href="10.1590/def" ext-link-type="doi"/>',
            article_type="editorial",
        )
        self.assertEqual([], problems(results))
        self.assertNotIn("Related article type", [r["title"] for r in results])


class RequiredTypesTest(unittest.TestCase):
    def test_missing_required(self):
        results = problems(validate("", article_type="correction"))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("Required related articles", result["title"])
        self.assertEqual(RULES["required_related_articles_error_level"], result["response"])
        self.assertEqual("/article/front/article-meta", result["xpath"])
        self.assertEqual(
            "Line 2: <article-meta> has no <related-article> with "
            'related-article-type="corrected-article", which is required in documents '
            "of type correction",
            result["message"],
        )
        self.assertEqual(
            "Add inside <article-meta> the reference to the related document. Example: "
            '<related-article related-article-type="corrected-article" id="ra1" '
            'xlink:href="10.1590/0101-3173.2022.v45n1.p139" ext-link-type="doi"/>',
            result["advice"],
        )

    def test_required_one_of(self):
        results = problems(validate("", article_type="reply"))
        self.assertEqual(1, len(results))
        self.assertEqual(
            "Line 2: <article-meta> has no <related-article> of the types letter, "
            "commentary, but documents of type reply require one of them",
            results[0]["message"],
        )

        results = validate(
            '<related-article related-article-type="commentary" id="ra1" '
            'xlink:href="10.1590/abc" ext-link-type="doi"/>',
            article_type="reply",
        )
        self.assertEqual([], problems(results))
        self.assertEqual("Required related articles", results[0]["title"])

    def test_required_in_translation(self):
        results = problems(
            validate(
                VALID,
                sub_articles=(
                    '<sub-article article-type="translation" id="s1" xml:lang="pt">'
                    "<front-stub/></sub-article>"
                ),
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("/article/sub-article/front-stub", results[0]["xpath"])
        self.assertEqual("sub-article", results[0]["parent"])
        self.assertEqual("s1", results[0]["parent_id"])
        self.assertEqual("translation", results[0]["parent_article_type"])
        self.assertEqual("pt", results[0]["parent_lang"])

    def test_not_required_in_other_sub_articles(self):
        results = problems(
            validate(
                "",
                article_type="research-article",
                sub_articles=(
                    '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
                    "<front-stub/></sub-article>"
                ),
            )
        )
        self.assertEqual([], results)


class SubArticleTest(unittest.TestCase):
    def test_sub_article_uses_its_own_article_type(self):
        results = validate(
            "",
            article_type="research-article",
            sub_articles=(
                '<sub-article article-type="reviewer-report" id="s1" xml:lang="en"><front-stub>'
                '<related-article related-article-type="reviewed-article" id="ra2" '
                'xlink:href="10.1590/abc" ext-link-type="doi"/>'
                "</front-stub></sub-article>"
            ),
        )
        self.assertEqual([], problems(results))
        self.assertEqual(
            {"/article/sub-article/front-stub/related-article"},
            {r["xpath"] for r in results},
        )

    def test_nested_sub_article_counted_once(self):
        results = validate(
            "",
            article_type="research-article",
            sub_articles=(
                '<sub-article article-type="reviewer-report" id="s1" xml:lang="en"><front-stub/>'
                '<sub-article article-type="translation" id="s2" xml:lang="pt"><front-stub>'
                '<related-article related-article-type="reviewed-article" id="ra3" '
                'xlink:href="10.1590/abc" ext-link-type="doi"/>'
                "</front-stub></sub-article></sub-article>"
            ),
        )
        ids = [r["title"] for r in results if r["title"] == "@id"]
        self.assertEqual(1, len(ids))
        self.assertEqual([], problems(results))
        self.assertEqual("s2", results[0]["parent_id"])


class AttribOrderTest(unittest.TestCase):
    RULES = {
        "attrib_order": [
            "related-article-type",
            "id",
            "{http://www.w3.org/1999/xlink}href",
            "ext-link-type",
        ],
    }

    def test_correct_order(self):
        results = validate(VALID, rules=self.RULES)
        self.assertEqual([], problems(results))
        self.assertIn("Related article attribute order", [r["title"] for r in results])

    def test_wrong_order(self):
        results = problems(
            validate(
                '<related-article ext-link-type="doi" id="ra1" '
                'related-article-type="corrected-article" xlink:href="10.1590/abc"/>',
                rules=self.RULES,
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["attrib_order_error_level"], results[0]["response"])
        self.assertEqual(
            "Write the attributes of <related-article ext-link-type=\"doi\" id=\"ra1\" "
            'related-article-type="corrected-article" xlink:href="10.1590/abc"> in this '
            "order: related-article-type, id, xlink:href, ext-link-type",
            results[0]["advice"],
        )


class XMLValidationsTest(unittest.TestCase):
    def test_default_rules(self):
        xml = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="correction" '
            'xml:lang="en"><front><article-meta>'
            f"{VALID}"
            "</article-meta></front></article>"
        )
        params = all_rules()
        before = dict(params["related_article_rules"])
        results = list(validate_related_articles(etree.fromstring(xml), params))
        self.assertEqual([], problems(results))
        self.assertEqual(before, params["related_article_rules"])


if __name__ == "__main__":
    unittest.main()
