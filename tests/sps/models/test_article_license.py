from unittest import TestCase

from lxml import etree

from packtools.sps.models.article_license import ArticleLicense, License, license_code

XML = """
<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="en">
<front>
<article-meta>
    <permissions>
        <license license-type="open-access"
        xlink:href="http://creativecommons.org/licenses/by/4.0/"
        xml:lang="en">
            <license-p><bold>This is an article</bold> published in open access.</license-p>
        </license>
        <license license-type="open-access"
        xlink:href="https://creativecommons.org/licenses/by-nc-sa/3.0/"
        xml:lang="pt">
            <license-p>Este é um artigo <italic>em acesso aberto</italic>.</license-p>
        </license>
    </permissions>
</article-meta>
</front>
</article>
"""

PARENT = {
    "parent": "article",
    "parent_id": None,
    "parent_lang": "en",
    "parent_article_type": "research-article",
    "original_article_type": "research-article",
}


class LicenseCodeTest(TestCase):
    def test_license_code(self):
        cases = {
            "http://creativecommons.org/licenses/by/4.0/": "by",
            "https://creativecommons.org/licenses/by-nc-sa/4.0/": "by-nc-sa",
            "https://www.creativecommons.org/licenses/by-nc/3.0/deed.pt": "by-nc",
            "https://creativecommons.org/licenses/by-4.0": "by",
            "https://creativecommons.org/licenses/": "",
            "https://creativecommons.org/publicdomain/zero/1.0/": "",
            "https://example.org/licenses/by/4.0/": "",
            "": "",
            None: "",
        }
        for link, expected in cases.items():
            with self.subTest(link):
                self.assertEqual(expected, license_code(link))


class LicenseTest(TestCase):
    def test_data(self):
        node = etree.fromstring(XML).find(".//license")
        self.assertEqual("by", License(node).code)
        self.assertEqual(
            {
                "type": "open-access",
                "lang": "en",
                "link": "http://creativecommons.org/licenses/by/4.0/",
                "code": "by",
                "license_p": "This is an article published in open access.",
            },
            License(node).data,
        )

    def test_data_without_attributes(self):
        self.assertEqual(
            {"type": "", "lang": "", "link": "", "code": "", "license_p": ""},
            License(etree.fromstring("<license/>")).data,
        )


class ArticleLicenseTest(TestCase):
    def setUp(self):
        self.article_license = ArticleLicense(etree.fromstring(XML))

    def test_licenses(self):
        expected = [
            {
                "type": "open-access",
                "lang": "en",
                "link": "http://creativecommons.org/licenses/by/4.0/",
                "code": "by",
                "license_p": "This is an article published in open access.",
                **PARENT,
            },
            {
                "type": "open-access",
                "lang": "pt",
                "link": "https://creativecommons.org/licenses/by-nc-sa/3.0/",
                "code": "by-nc-sa",
                "license_p": "Este é um artigo em acesso aberto.",
                **PARENT,
            },
        ]
        self.assertEqual(expected, list(self.article_license.licenses))

    def test_licenses_apps(self):
        """core usa link; scielo-tools e spsvalidator usam code."""
        licenses = ArticleLicense(xmltree=etree.fromstring(XML)).licenses
        self.assertEqual(
            "http://creativecommons.org/licenses/by/4.0/",
            next(item.get("link") for item in licenses if item.get("link")),
        )
        self.assertEqual("by", next(item.get("code") for item in licenses if item.get("code")))

    def test_licenses_by_lang(self):
        data = self.article_license.licenses_by_lang
        self.assertEqual(["en", "pt"], list(data))
        self.assertEqual("by-nc-sa", data["pt"]["code"])

    def test_without_licenses(self):
        self.assertEqual([], list(ArticleLicense(etree.fromstring("<article/>")).licenses))
