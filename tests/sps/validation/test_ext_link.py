import unittest

from lxml import etree

from packtools.sps.validation.ext_link import ExtLinkValidation, is_generic
from packtools.sps.validation.xml_validations import validate_ext_links
from tests.sps.validation.rules_for_tests import all_rules, rules as rules_for

RULES = rules_for("ext_link")


def validate(body, sub_articles="", rules=None):
    xml = (
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="pt">\n'
        f"<body><p>{body}</p></body>\n"
        f"{sub_articles}"
        "</article>"
    )
    return list(ExtLinkValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


class ValidExtLinkTest(unittest.TestCase):
    def test_valid(self):
        results = validate(
            '<ext-link ext-link-type="uri" xlink:href="https://www.scielo.br/">SciELO Brasil</ext-link>'
        )
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["@ext-link-type", "@xlink:href URL format"], [r["title"] for r in results]
        )
        for r in results:
            self.assertEqual("/article/body/p/ext-link", r["xpath"])
            self.assertEqual(2, r["line"])
            self.assertEqual("article", r["parent"])
            self.assertEqual("pt", r["parent_lang"])
            self.assertEqual("research-article", r["parent_article_type"])

    def test_rules_are_not_changed(self):
        rules = {"xlink_href_error_level": "WARNING"}
        validate('<ext-link ext-link-type="uri" xlink:href="https://a.org">A</ext-link>', rules=rules)
        self.assertEqual({"xlink_href_error_level": "WARNING"}, rules)


class ExtLinkTypeTest(unittest.TestCase):
    def test_missing(self):
        results = problems(validate('<ext-link xlink:href="https://a.org">A org</ext-link>'))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["ext_link_type_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 2: <ext-link xlink:href="https://a.org"> does not have the attribute @ext-link-type',
            results[0]["message"],
        )
        self.assertEqual(
            'Add the attribute @ext-link-type to <ext-link xlink:href="https://a.org">. '
            'Example: <ext-link ext-link-type="uri">',
            results[0]["advice"],
        )

    def test_invalid(self):
        results = problems(
            validate('<ext-link ext-link-type="url" xlink:href="https://a.org">A org</ext-link>')
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["ext_link_type_value_error_level"], results[0]["response"])
        self.assertEqual(
            'Replace "url" with one of the allowed values: uri, doi, pmid, pmcid, clinical-trial',
            results[0]["advice"],
        )

    def test_allowed_values(self):
        for value in ("uri", "doi", "pmid", "pmcid", "clinical-trial"):
            with self.subTest(value=value):
                results = validate(
                    f'<ext-link ext-link-type="{value}" xlink:href="https://a.org">A org</ext-link>'
                )
                self.assertEqual([], problems(results))


class XlinkHrefTest(unittest.TestCase):
    def test_missing(self):
        results = problems(validate('<ext-link ext-link-type="uri">A org</ext-link>'))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["xlink_href_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 2: <ext-link ext-link-type="uri"> does not have the attribute @xlink:href',
            results[0]["message"],
        )

    def test_invalid_format(self):
        results = problems(
            validate('<ext-link ext-link-type="uri" xlink:href="www.scielo.br">SciELO</ext-link>')
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["xlink_href_format_error_level"], results[0]["response"])
        self.assertEqual("format", results[0]["validation_type"])
        self.assertEqual(
            'Line 2: In <ext-link ext-link-type="uri" xlink:href="www.scielo.br">, the URL '
            '"www.scielo.br" does not start with http:// or https://',
            results[0]["message"],
        )
        self.assertEqual(
            "Write the complete URL in @xlink:href, starting with http:// or https://. "
            "Example: https://www.scielo.br/",
            results[0]["advice"],
        )

    def test_uppercase_scheme(self):
        results = validate('<ext-link ext-link-type="uri" xlink:href="HTTPS://a.org">A org</ext-link>')
        self.assertEqual([], problems(results))


class LinkTextTest(unittest.TestCase):
    def test_generic_text_without_title(self):
        results = problems(
            validate(
                '<ext-link ext-link-type="uri" xlink:href="https://a.org">Clique aqui.</ext-link>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("descriptive link text", results[0]["title"])
        self.assertEqual(RULES["descriptive_text_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 2: The text "Clique aqui." of <ext-link ext-link-type="uri" '
            'xlink:href="https://a.org"> is generic and does not say where the link leads',
            results[0]["message"],
        )
        self.assertEqual(
            'Replace "Clique aqui." with a text that describes the destination of the link, '
            'or describe it in @xlink:title. Example: <ext-link ext-link-type="uri" '
            'xlink:href="https://a.org" xlink:title="description of the link destination">Clique aqui.</ext-link>',
            results[0]["advice"],
        )

    def test_generic_text_with_title(self):
        results = validate(
            '<ext-link ext-link-type="uri" xlink:href="https://a.org" '
            'xlink:title="Portal A">read more</ext-link>'
        )
        self.assertEqual([], problems(results))
        self.assertIn("descriptive link text", [r["title"] for r in results])

    def test_generic_phrase_inside_descriptive_text(self):
        # antes, "acesse" dentro do texto bastava para considerá-lo genérico
        results = validate(
            '<ext-link ext-link-type="uri" xlink:href="https://a.org">'
            "Acesse o portal de periódicos da SciELO</ext-link>"
        )
        self.assertEqual([], problems(results))
        self.assertNotIn("descriptive link text", [r["title"] for r in results])

    def test_is_generic(self):
        self.assertTrue(is_generic("  LEIA   MAIS... ", ["leia mais"]))
        self.assertFalse(is_generic("Leia mais sobre a SciELO", ["leia mais"]))

    def test_url_as_text_is_not_checked(self):
        # @xlink:title é opcional no SPS; texto igual à URL não é cobrado (#1506)
        results = validate('<ext-link ext-link-type="uri" xlink:href="https://a.org">https://a.org</ext-link>')
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["@ext-link-type", "@xlink:href URL format"], [r["title"] for r in results]
        )

    def test_url_as_text_in_ref_from_review(self):
        # exemplo "hyperlink text doi" do SPS, citado na revisão do #1577
        xml = etree.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" xml:lang="pt">\n'
            "<back><ref-list><ref id=\"B1\"><mixed-citation>Autor. Título. 2025.\n"
            '<ext-link ext-link-type="doi" '
            'xlink:href="https://doi.org/10.1590/1806-9584-2025v33n1103677">'
            "https://doi.org/10.1590/1806-9584-2025v33n1103677</ext-link>"
            "</mixed-citation></ref></ref-list></back></article>"
        )
        results = list(ExtLinkValidation(xml).validate())
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["@ext-link-type", "@xlink:href URL format"], [r["title"] for r in results]
        )
        self.assertEqual([3, 3], [r["line"] for r in results])

    def test_xlink_title_rule_is_gone(self):
        self.assertNotIn("xlink_title_error_level", rules_for("ext_link"))


class SubArticleTest(unittest.TestCase):
    def test_sub_article_and_nested_counted_once(self):
        results = validate(
            "",
            sub_articles=(
                '<sub-article article-type="reviewer-report" id="s1" xml:lang="en"><body><p>'
                '<ext-link ext-link-type="uri" xlink:href="a.org">A org</ext-link></p></body>'
                '<sub-article article-type="translation" id="s2" xml:lang="pt"><body><p>'
                '<ext-link ext-link-type="uri" xlink:href="b.org">B org</ext-link></p></body>'
                "</sub-article></sub-article>"
            ),
        )
        errors = problems(results)
        self.assertEqual(2, len(errors))
        self.assertEqual(
            ["/article/sub-article/body/p/ext-link", "/article/sub-article/sub-article/body/p/ext-link"],
            [r["xpath"] for r in errors],
        )
        self.assertEqual(["s1", "s2"], [r["parent_id"] for r in errors])
        self.assertEqual(["en", "pt"], [r["parent_lang"] for r in errors])


class XMLValidationsTest(unittest.TestCase):
    def test_default_rules(self):
        xml = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink"><body><p>'
            '<ext-link ext-link-type="uri" xlink:href="ftp://a.org">Leia mais</ext-link>'
            "</p></body></article>"
        )
        params = all_rules()
        before = dict(params["ext_link_rules"])
        results = problems(validate_ext_links(etree.fromstring(xml), params))
        self.assertEqual(
            ["@xlink:href URL format", "descriptive link text"], [r["title"] for r in results]
        )
        self.assertEqual(before, params["ext_link_rules"])


if __name__ == "__main__":
    unittest.main()
