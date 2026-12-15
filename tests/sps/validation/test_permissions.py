import unittest

from lxml import etree

from packtools.sps.validation.permissions import PermissionsValidation, license_code
from tests.sps.validation.rules_for_tests import permissions_rules

RULES = permissions_rules()


LICENSE_EN = (
    '<license license-type="open-access" '
    'xlink:href="https://creativecommons.org/licenses/by/4.0/" xml:lang="en">'
    "<license-p>Open access.</license-p></license>"
)


def validate(article_meta, sub_articles="", rules=None):
    xml = (
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="en">\n'
        f"<front><article-meta>\n{article_meta}\n</article-meta></front>\n"
        f"{sub_articles}"
        "</article>"
    )
    rules = {"journal_license_code": "by"} if rules is None else rules
    return list(PermissionsValidation(etree.fromstring(xml), {**RULES, **rules}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


def by_title(results, title):
    return [r for r in results if r["title"] == title]


class LicenseCodeTest(unittest.TestCase):
    def test_license_code(self):
        self.assertEqual("by", license_code("https://creativecommons.org/licenses/by/4.0/"))
        self.assertEqual("by-nc-sa", license_code("http://creativecommons.org/licenses/by-nc-sa/3.0/deed.pt"))
        self.assertEqual("by", license_code("https://www.creativecommons.org/licenses/by"))
        self.assertIsNone(license_code("http://creativecommons.org"))
        self.assertIsNone(license_code("license.pdf"))
        self.assertIsNone(license_code(None))


class PermissionsOccurrenceTest(unittest.TestCase):
    def test_valid_permissions(self):
        results = validate(f"<permissions>{LICENSE_EN}</permissions>", rules={"journal_license_code": "by"})
        self.assertEqual([], problems(results))
        self.assertEqual(
            [
                "<permissions>",
                "<permissions> occurrence",
                "<license>",
                "@license-type",
                "@xlink:href",
                "@xml:lang",
                "<license-p>",
                "license URL",
                "license code",
            ],
            [r["title"] for r in results],
        )

    def test_missing_permissions(self):
        results = problems(validate("<title-group/>"))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["permissions_presence_error_level"], result["response"])
        self.assertEqual("/article/front/article-meta", result["xpath"])
        self.assertEqual(2, result["line"])
        self.assertEqual("Line 2: <article-meta> does not have <permissions>", result["message"])
        self.assertTrue(result["advice"].startswith("Add <permissions><license license-type="))
        self.assertTrue(result["advice"].endswith("inside <article-meta>"))

    def test_uniqueness_ok_is_reported(self):
        results = by_title(validate(f"<permissions>{LICENSE_EN}</permissions>"), "<permissions> occurrence")
        self.assertEqual(1, len(results))
        self.assertEqual("OK", results[0]["response"])

    def test_duplicated_permissions(self):
        results = problems(
            validate(f"<permissions>{LICENSE_EN}</permissions>\n<permissions>{LICENSE_EN}</permissions>")
        )
        results = by_title(results, "<permissions> occurrence")
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["permissions_uniqueness_error_level"], result["response"])
        self.assertEqual("/article/front/article-meta/permissions[2]", result["xpath"])
        self.assertEqual("Line 4: <article-meta> has 2 <permissions>, but only one is allowed", result["message"])
        self.assertEqual("/article/front/article-meta/permissions[1]", result["related"][0]["xpath"])

    def test_missing_license(self):
        results = problems(validate("<permissions/>"))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["license_presence_error_level"], results[0]["response"])
        self.assertEqual("Line 3: <permissions> does not have <license>", results[0]["message"])


class LicenseAttributesTest(unittest.TestCase):
    def test_missing_attributes_and_license_p(self):
        results = problems(validate("<permissions><license/></permissions>"))
        self.assertEqual(
            ["@license-type", "@xlink:href", "@xml:lang", "<license-p>"],
            [r["title"] for r in results],
        )
        self.assertEqual(
            "Line 3: <license> does not have the attribute @license-type", results[0]["message"]
        )
        self.assertEqual(
            'Add the attribute @license-type to <license>. Example: <license license-type="open-access">',
            results[0]["advice"],
        )
        self.assertTrue(all(r["xpath"] == "/article/front/article-meta/permissions/license" for r in results))

    def test_invalid_license_type(self):
        results = problems(
            validate(f"<permissions>{LICENSE_EN.replace('open-access', 'closed')}</permissions>")
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["license_type_error_level"], results[0]["response"])
        self.assertIn('the value "closed" of @license-type is not allowed', results[0]["message"])
        self.assertEqual(
            'Replace "closed" with one of the allowed values: open-access', results[0]["advice"]
        )


class LicenseURLTest(unittest.TestCase):
    def license(self, href, lang="en"):
        return (
            f'<permissions><license license-type="open-access" xlink:href="{href}" '
            f'xml:lang="{lang}"><license-p>Text.</license-p></license></permissions>'
        )

    def test_not_creative_commons(self):
        results = problems(validate(self.license("http://example.org/license.pdf")))
        self.assertEqual(["license URL"], [r["title"] for r in results])
        self.assertEqual("ERROR", results[0]["response"])
        self.assertEqual(
            'Line 3: The address "http://example.org/license.pdf" of <license license-type="open-access" '
            'xlink:href="http://example.org/license.pdf" xml:lang="en"> is not the address of an accepted '
            "Creative Commons license",
            results[0]["message"],
        )
        self.assertEqual(
            "Replace it with the address of the license adopted by the journal. "
            "Example: https://creativecommons.org/licenses/by/4.0/",
            results[0]["advice"],
        )

    def test_old_version(self):
        results = problems(validate(self.license("https://creativecommons.org/licenses/by/3.0/")))
        self.assertEqual(["license URL"], [r["title"] for r in results])

    def test_url_without_trailing_slash_is_valid(self):
        for href in (
            "https://creativecommons.org/licenses/by/4.0",
            "http://creativecommons.org/licenses/by-nc/4.0",
        ):
            with self.subTest(href):
                results = validate(self.license(href))
                self.assertEqual("OK", by_title(results, "license URL")[0]["response"])

    def test_url_with_other_text_after_version_is_invalid(self):
        for href in (
            "https://creativecommons.org/licenses/by/4.0,/",
            "https://creativecommons.org/licenses/by/4.0.",
            "https://creativecommons.org/licenses/by/3.0",
        ):
            with self.subTest(href):
                results = problems(validate(self.license(href)))
                self.assertEqual(["license URL"], [r["title"] for r in results])

    def test_other_creative_commons_license_is_valid_url(self):
        results = validate(self.license("https://creativecommons.org/licenses/by-nc/4.0/"))
        self.assertEqual("OK", by_title(results, "license URL")[0]["response"])

    def test_lang_and_deed(self):
        results = problems(validate(self.license("https://creativecommons.org/licenses/by/4.0/deed.es", "pt")))
        self.assertEqual(["license language and URL"], [r["title"] for r in results])
        self.assertIn('is in the language "pt", but its address', results[0]["message"])
        self.assertEqual(
            'Use the address ending with "deed.pt" (example: '
            "https://creativecommons.org/licenses/by/4.0/deed.pt) or remove the language suffix from the address",
            results[0]["advice"],
        )

    def test_without_deed_any_lang(self):
        results = validate(self.license("https://creativecommons.org/licenses/by/4.0/", "pt"))
        self.assertEqual([], by_title(results, "license language and URL"))


class LicenseCodeValidationTest(unittest.TestCase):
    def test_code_differs_from_journal(self):
        xml = LICENSE_EN.replace("/by/", "/by-nc/")
        results = problems(validate(f"<permissions>{xml}</permissions>", rules={"journal_license_code": "by"}))
        self.assertEqual(["license code"], [r["title"] for r in results])
        self.assertEqual(RULES["license_code_error_level"], results[0]["response"])
        self.assertIn('indicates the license "by-nc", but the journal license is "by"', results[0]["message"])
        self.assertEqual(
            "Check which license applies to the document. If it is the journal license, "
            "replace the address with https://creativecommons.org/licenses/by/4.0/",
            results[0]["advice"],
        )

    def test_code_not_checked_without_journal_code(self):
        results = problems(
            validate(
                "<permissions>" + LICENSE_EN + "\n" + LICENSE_EN.replace('xml:lang="en"', 'xml:lang="pt"') + "</permissions>",
                rules={},
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("license code", result["title"])
        self.assertEqual(RULES["unchecked_license_code_error_level"], result["response"])
        self.assertIn(
            'indicates the license "by", which was not compared with the journal license because '
            "the journal license code was not provided",
            result["message"],
        )
        self.assertEqual('Check that "by" is the license adopted by the journal', result["advice"])
        self.assertEqual(
            ["/article/front/article-meta/permissions/license[2]"],
            [r["xpath"] for r in result["related"]],
        )

    def test_invalid_url_is_not_also_reported_as_code(self):
        xml = LICENSE_EN.replace("https://creativecommons.org/licenses/by/4.0/", "license.pdf")
        results = problems(validate(f"<permissions>{xml}</permissions>", rules={"journal_license_code": "by"}))
        self.assertEqual(["license URL"], [r["title"] for r in results])


class CopyrightTest(unittest.TestCase):
    def test_year_without_copyright_year(self):
        results = problems(
            validate(
                "<permissions><copyright-statement>Copyright © 2025, the authors</copyright-statement>"
                f"{LICENSE_EN}</permissions>"
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["copyright_structure_error_level"], result["response"])
        self.assertEqual("/article/front/article-meta/permissions/copyright-statement", result["xpath"])
        self.assertEqual(
            "Line 3: <copyright-statement> mentions the year 2025, but <permissions> does not have <copyright-year>",
            result["message"],
        )
        self.assertEqual("Add <copyright-year>2025</copyright-year> inside <permissions>", result["advice"])

    def test_with_copyright_year(self):
        results = problems(
            validate(
                "<permissions><copyright-statement>Copyright © 2025</copyright-statement>"
                f"<copyright-year>2025</copyright-year>{LICENSE_EN}</permissions>"
            )
        )
        self.assertEqual([], results)


class SubArticleTest(unittest.TestCase):
    def test_front_stub_without_permissions_is_valid(self):
        results = validate(
            f"<permissions>{LICENSE_EN}</permissions>",
            sub_articles='<sub-article article-type="translation" id="s1" xml:lang="pt"><front-stub/></sub-article>',
        )
        self.assertEqual([], problems(results))

    def test_license_in_front_stub_is_validated(self):
        results = problems(
            validate(
                f"<permissions>{LICENSE_EN}</permissions>",
                sub_articles=(
                    '<sub-article article-type="translation" id="s1" xml:lang="pt">\n'
                    "<front-stub><permissions><license/></permissions></front-stub>\n"
                    "</sub-article>"
                ),
                rules={"journal_license_code": "by"},
            )
        )
        self.assertEqual(4, len(results))
        result = results[0]
        self.assertEqual(6, result["line"])
        self.assertEqual("/article/sub-article/front-stub/permissions/license", result["xpath"])
        self.assertEqual("sub-article", result["parent"])
        self.assertEqual("s1", result["parent_id"])
        self.assertEqual("translation", result["parent_article_type"])
        self.assertEqual("pt", result["parent_lang"])

    def test_nested_sub_article_is_validated_once(self):
        results = problems(
            validate(
                f"<permissions>{LICENSE_EN}</permissions>",
                sub_articles=(
                    '<sub-article article-type="reviewer-report" id="s1" xml:lang="en"><front-stub/>'
                    '<sub-article article-type="translation" id="s2" xml:lang="pt">'
                    "<front-stub><permissions/></front-stub>"
                    "</sub-article></sub-article>"
                ),
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(["<license>"], [r["title"] for r in results])
        self.assertEqual("s2", results[0]["parent_id"])


if __name__ == "__main__":
    unittest.main()
