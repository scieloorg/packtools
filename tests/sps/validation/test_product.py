import unittest

from lxml import etree

from packtools.sps.validation.product import ArticleProductValidation
from packtools.sps.validation.xml_validations import validate_products
from tests.sps.validation.rules_for_tests import all_rules, rules as rules_for

RULES = rules_for("product")

PRODUCT = (
    '<product product-type="book">'
    '<person-group person-group-type="author"><name><surname>Silva</surname>'
    "<given-names>Maria</given-names></name></person-group>"
    "<source>Livro <italic>resenhado</italic></source>"
    "<publisher-name>Editora</publisher-name><year>2023</year>"
    "</product>"
)


def validate(product, article_type="book-review", sub_articles="", rules=None):
    xml = (
        f'<article article-type="{article_type}" xml:lang="pt">\n'
        f"<front><article-meta>\n{product}\n</article-meta></front>\n"
        f"{sub_articles}"
        "</article>"
    )
    return list(ArticleProductValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


class ValidProductTest(unittest.TestCase):
    def test_valid(self):
        results = validate(PRODUCT)
        self.assertEqual([], problems(results))
        self.assertEqual(
            [
                "@product-type value",
                "source element",
                "author in product",
                "publisher-name in product",
                "year in product",
                "article-type consistency",
            ],
            [r["title"] for r in results],
        )
        self.assertEqual("/article/front/article-meta/product", results[0]["xpath"])
        self.assertEqual(3, results[0]["line"])
        self.assertEqual("article", results[0]["parent"])
        self.assertEqual("book-review", results[0]["parent_article_type"])
        self.assertEqual("pt", results[0]["parent_lang"])
        # o valor obtido é o elemento encontrado, e não "True"
        self.assertEqual("<year>", results[4]["got_value"])
        self.assertEqual("/article/front/article-meta/product/year", results[4]["xpath"])

    def test_rules_are_not_changed(self):
        rules = {"year_presence_error_level": "ERROR"}
        validate(PRODUCT, rules=rules)
        self.assertEqual({"year_presence_error_level": "ERROR"}, rules)

    def test_no_product(self):
        self.assertEqual([], validate(""))


class ProductTypeTest(unittest.TestCase):
    def test_missing(self):
        results = problems(validate(PRODUCT.replace(' product-type="book"', "")))
        self.assertEqual(1, len(results))
        self.assertEqual("@product-type attribute", results[0]["title"])
        self.assertEqual(RULES["product_type_presence_error_level"], results[0]["response"])
        self.assertEqual(
            "Line 3: <product> does not have the attribute @product-type",
            results[0]["message"],
        )
        self.assertEqual(
            'Add the attribute @product-type to <product>. Example: <product product-type="book">',
            results[0]["advice"],
        )

    def test_missing_advice_uses_configured_types(self):
        results = problems(
            validate(
                PRODUCT.replace(' product-type="book"', ""),
                rules={"product_type_list": ["software", "book"]},
            )
        )
        self.assertEqual(
            'Add the attribute @product-type to <product>. Example: <product product-type="software">',
            results[0]["advice"],
        )

    def test_invalid(self):
        results = problems(validate(PRODUCT.replace('"book"', '"film"')))
        self.assertEqual(1, len(results))
        self.assertEqual("@product-type value", results[0]["title"])
        self.assertEqual(RULES["product_type_value_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: In <product product-type="film">, the value "film" of @product-type is not allowed',
            results[0]["message"],
        )
        self.assertEqual(
            'Replace "film" with one of the allowed values: book', results[0]["advice"]
        )


class ChildrenTest(unittest.TestCase):
    def test_missing_source(self):
        # <source> vazio conta como ausente
        results = problems(
            validate(
                '<product product-type="book"><person-group person-group-type="author"/>'
                "<source> </source><publisher-name>E</publisher-name><year>2020</year></product>"
            )
        )
        self.assertEqual(["source element"], [r["title"] for r in results])
        self.assertEqual(RULES["source_presence_error_level"], results[0]["response"])
        self.assertEqual("/article/front/article-meta/product", results[0]["xpath"])
        self.assertEqual(
            'Line 3: <product product-type="book"> does not have <source>',
            results[0]["message"],
        )
        self.assertEqual(
            'Add <source>Book title</source> inside <product product-type="book">',
            results[0]["advice"],
        )

    def test_missing_recommended(self):
        results = problems(validate('<product product-type="book"><source>T</source></product>'))
        self.assertEqual(
            ["author in product", "publisher-name in product", "year in product"],
            [r["title"] for r in results],
        )
        self.assertEqual(
            [
                RULES["author_presence_error_level"],
                RULES["publisher_name_presence_error_level"],
                RULES["year_presence_error_level"],
            ],
            [r["response"] for r in results],
        )
        self.assertEqual(
            'Line 3: <product product-type="book"> does not have '
            '<person-group person-group-type="author">',
            results[0]["message"],
        )
        self.assertIsNone(results[0]["got_value"])
        self.assertEqual('<person-group person-group-type="author">', results[0]["expected_value"])

    def test_editor_is_not_author(self):
        results = problems(
            validate(PRODUCT.replace('person-group-type="author"', 'person-group-type="editor"'))
        )
        self.assertEqual(["author in product"], [r["title"] for r in results])


class ArticleTypeTest(unittest.TestCase):
    def test_not_book_review(self):
        results = problems(validate(PRODUCT, article_type="research-article"))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("article-type consistency", result["title"])
        self.assertEqual(RULES["article_type_consistency_error_level"], result["response"])
        self.assertEqual("/article", result["related"][0]["xpath"])
        self.assertEqual(
            'Line 3: <product product-type="book"> identifies a reviewed book, but the document '
            '<article article-type="research-article" xml:lang="pt"> is of type '
            "research-article, not book-review",
            result["message"],
        )
        self.assertEqual(
            'If the document is a book review, use article-type="book-review" in '
            '<article article-type="research-article" xml:lang="pt">. Otherwise, remove '
            '<product product-type="book">',
            result["advice"],
        )


class SubArticleTest(unittest.TestCase):
    def test_translation_and_nested_counted_once(self):
        results = validate(
            PRODUCT,
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="en">'
                f"<front-stub>{PRODUCT}</front-stub>"
                '<sub-article article-type="reviewer-report" id="s2" xml:lang="en">'
                f"<front-stub>{PRODUCT}</front-stub></sub-article>"
                "</sub-article>"
            ),
        )
        by_parent = {}
        for r in results:
            if r["title"] == "article-type consistency":
                by_parent[r["parent_id"]] = r
        self.assertEqual([None, "s1", "s2"], list(by_parent))
        # tradução: vale o tipo do documento traduzido
        self.assertEqual("OK", by_parent["s1"]["response"])
        self.assertEqual("/article/sub-article/front-stub/product", by_parent["s1"]["xpath"])
        self.assertEqual(RULES["article_type_consistency_error_level"], by_parent["s2"]["response"])
        self.assertEqual(
            "/article/sub-article/sub-article/front-stub/product", by_parent["s2"]["xpath"]
        )


class XMLValidationsTest(unittest.TestCase):
    def test_default_rules(self):
        xml = f'<article article-type="book-review"><front><article-meta>{PRODUCT}</article-meta></front></article>'
        params = all_rules()
        before = dict(params["product_rules"])
        results = list(validate_products(etree.fromstring(xml), params))
        self.assertEqual([], problems(results))
        self.assertEqual(before, params["product_rules"])


if __name__ == "__main__":
    unittest.main()
