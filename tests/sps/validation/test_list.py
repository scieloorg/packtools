import unittest

from lxml import etree

from packtools.sps.validation.list import ArticleListValidation
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("list")


def validate(body, sub_articles="", rules=None):
    xml = (
        '<article article-type="research-article" xml:lang="en">\n'
        f"<body>{body}</body>\n"
        f"{sub_articles}"
        "</article>"
    )
    return list(ArticleListValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


ITEMS = "<list-item><p>One</p></list-item><list-item><p>Two</p></list-item>"


class ListValidTest(unittest.TestCase):
    def test_valid_list(self):
        results = validate(f'<list list-type="bullet">{ITEMS}</list>')
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["@list-type value", "minimum list items", "no label in list-item", "list-item has content"],
            [r["title"] for r in results],
        )
        self.assertEqual("/article/body/list", results[0]["xpath"])
        self.assertEqual("article", results[0]["parent"])

    def test_no_title_recommendation(self):
        results = validate(f'<list list-type="bullet">{ITEMS}</list>')
        self.assertNotIn("list title recommendation", [r["title"] for r in results])


class ListTypeTest(unittest.TestCase):
    def test_missing(self):
        results = problems(validate(f"<list>{ITEMS}</list>"))
        self.assertEqual(1, len(results))
        self.assertEqual("@list-type presence", results[0]["title"])
        self.assertEqual(RULES["list_type_presence_error_level"], results[0]["response"])
        self.assertEqual("Line 2: <list> does not have the attribute @list-type", results[0]["message"])
        self.assertEqual(
            "Add the attribute @list-type to <list> with one of the values: order, bullet, "
            "alpha-lower, alpha-upper, roman-lower, roman-upper, simple. "
            'Example: <list list-type="order">',
            results[0]["advice"],
        )

    def test_empty(self):
        results = problems(validate(f'<list list-type="">{ITEMS}</list>'))
        self.assertEqual(["@list-type presence"], [r["title"] for r in results])

    def test_invalid(self):
        results = problems(validate(f'<list list-type="numbered">{ITEMS}</list>'))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["list_type_presence_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 2: In <list list-type="numbered">, the value "numbered" of @list-type is not allowed',
            results[0]["message"],
        )
        self.assertEqual(
            'Replace "numbered" with one of the allowed values: order, bullet, '
            "alpha-lower, alpha-upper, roman-lower, roman-upper, simple",
            results[0]["advice"],
        )

    def test_allowed_values_from_rules(self):
        rules = {"allowed_list_types": ["order", "bullet"]}
        results = problems(validate(ITEMS.join(["<list>", "</list>"]), rules=rules))
        self.assertEqual(
            "Add the attribute @list-type to <list> with one of the values: order, bullet. "
            'Example: <list list-type="order">',
            results[0]["advice"],
        )
        results = problems(validate(f'<list list-type="simple">{ITEMS}</list>', rules=rules))
        self.assertEqual(
            'Replace "simple" with one of the allowed values: order, bullet', results[0]["advice"]
        )

    def test_all_allowed(self):
        for list_type in ("order", "bullet", "alpha-lower", "alpha-upper", "roman-lower", "roman-upper", "simple"):
            with self.subTest(list_type=list_type):
                self.assertEqual([], problems(validate(f'<list list-type="{list_type}">{ITEMS}</list>')))


class ListItemsTest(unittest.TestCase):
    def test_one_item(self):
        results = problems(validate('<list list-type="bullet"><list-item><p>One</p></list-item></list>'))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["min_list_items_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 2: <list list-type="bullet"> has 1 <list-item>, but a list must have at least 2',
            results[0]["message"],
        )
        self.assertEqual(
            'Put each item of the list in its own <list-item>, inside <list list-type="bullet">. '
            "If the content is not a list, remove <list> and keep the content in a paragraph (<p>)",
            results[0]["advice"],
        )

    def test_min_items_from_rules(self):
        results = problems(validate(f'<list list-type="bullet">{ITEMS}</list>', rules={"min_list_items": 3}))
        self.assertEqual(["minimum list items"], [r["title"] for r in results])

    def test_label_in_list_item(self):
        results = problems(
            validate(
                '<list list-type="order">\n'
                "<list-item><label>1.</label><p>One</p></list-item>\n"
                "<list-item><label>2.</label><p>Two</p></list-item>\n"
                "</list>"
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["label_in_list_item_error_level"], result["response"])
        self.assertEqual("/article/body/list/list-item[1]/label", result["xpath"])
        self.assertEqual(3, result["line"])
        self.assertEqual("/article/body/list/list-item[2]/label", result["related"][0]["xpath"])
        self.assertEqual(
            "Line 3: <label> is not used in <list-item>: the numbers, letters or bullets "
            "of the list are generated from @list-type",
            result["message"],
        )
        self.assertEqual(
            'Remove <label> from each <list-item> and indicate the type of marker in @list-type '
            'of <list list-type="order"> (order, bullet, alpha-lower, alpha-upper, roman-lower, '
            "roman-upper, simple)",
            result["advice"],
        )

    def test_empty_list_item(self):
        results = problems(
            validate(
                '<list list-type="bullet">\n'
                "<list-item><p>One</p></list-item>\n"
                "<list-item><p/></list-item>\n"
                "<list-item/>\n"
                "</list>"
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("/article/body/list/list-item[2]", result["xpath"])
        self.assertEqual(4, result["line"])
        self.assertEqual("/article/body/list/list-item[3]", result["related"][0]["xpath"])
        self.assertEqual("Line 4: <list-item> is empty", result["message"])
        self.assertEqual(
            "Write the content of the item in <p>, inside <list-item>, or remove the empty <list-item>",
            result["advice"],
        )

    def test_nested_list_items_are_not_counted_in_outer_list(self):
        results = problems(
            validate(
                '<list list-type="order"><list-item><p>One</p>'
                f'<list list-type="bullet">{ITEMS}</list></list-item>'
                "<list-item><p>Two</p></list-item></list>"
            )
        )
        self.assertEqual([], results)


class ContextTest(unittest.TestCase):
    def test_sub_article_without_article_type_and_nested_counted_once(self):
        results = validate(
            "<p/>",
            sub_articles=(
                '<sub-article id="s1" xml:lang="pt"><body>'
                f"<list>{ITEMS}</list></body>"
                '<sub-article article-type="translation" id="s2" xml:lang="es"><body>'
                f"<list>{ITEMS}</list></body></sub-article>"
                "</sub-article>"
            ),
        )
        missing = problems(results)
        self.assertEqual(2, len(missing))
        self.assertEqual(
            [("sub-article", "s1", None), ("sub-article", "s2", "translation")],
            [(r["parent"], r["parent_id"], r["parent_article_type"]) for r in missing],
        )
        self.assertEqual("/article/sub-article/sub-article/body/list", missing[1]["xpath"])

    def test_rules_are_not_changed(self):
        rules = {"min_list_items": 3}
        validate(f'<list list-type="bullet">{ITEMS}</list>', rules=rules)
        self.assertEqual({"min_list_items": 3}, rules)


if __name__ == "__main__":
    unittest.main()
