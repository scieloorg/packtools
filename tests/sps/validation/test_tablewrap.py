import unittest

from lxml import etree

from packtools.sps.validation.tablewrap import ArticleTableWrapValidation
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("tablewrap", "table_wrap_rules")

TABLE = (
    "<table><thead><tr><th>A</th></tr></thead>"
    "<tbody><tr><td>1</td></tr></tbody></table>"
)
VALID = f'<table-wrap id="t1"><label>Table 1</label>{TABLE}</table-wrap>'


def validate(body, article_type="research-article", rules=None, sub_articles=""):
    xml = (
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'article-type="{article_type}" xml:lang="en">\n'
        f"<body>\n{body}</body>\n{sub_articles}</article>"
    )
    rules = {**RULES, **(rules or {})}
    return list(ArticleTableWrapValidation(etree.fromstring(xml), rules).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


def titles(results):
    return [r["title"] for r in results]


class PresenceTest(unittest.TestCase):
    def test_absent_is_not_reported_when_not_required(self):
        self.assertEqual([], validate("<p>Text</p>", rules={"article_types_requires": []}))

    def test_absent_when_required(self):
        result = validate("<p>Text</p>", rules={"article_types_requires": ["research-article"]})[0]
        self.assertEqual(RULES["absent_error_level"], result["response"])
        self.assertEqual("table-wrap presence", result["title"])
        self.assertIn("documents of type research-article usually have tables", result["message"])


class TableWrapTest(unittest.TestCase):
    def test_valid(self):
        results = validate(VALID)
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["@id", "label or caption", "<table>", "table structure", "th in thead",
             "td in tbody", "<tbody>"],
            titles(results),
        )

    def test_missing_id(self):
        result = problems(validate(f"<table-wrap><label>T</label>{TABLE}</table-wrap>"))[0]
        self.assertEqual("Line 3: <table-wrap> does not have the attribute @id", result["message"])
        self.assertEqual(
            'Add the attribute @id to <table-wrap>. Example: <table-wrap id="t1">', result["advice"]
        )

    def test_label_or_caption(self):
        for content, expected in (
            ("<label>Table 1</label>", "OK"),
            ("<caption><title>Title</title></caption>", "OK"),
            ("<caption><title/></caption>", "OK"),
            ("<label> </label>", RULES["label_or_caption_error_level"]),
            ("<caption><p>No title</p></caption>", RULES["label_or_caption_error_level"]),
            ("", RULES["label_or_caption_error_level"]),
        ):
            with self.subTest(content=content):
                results = validate(f'<table-wrap id="t1">{content}{TABLE}</table-wrap>')
                result = [r for r in results if r["title"] == "label or caption"][0]
                self.assertEqual(expected, result["response"])

    def test_label_or_caption_message(self):
        result = problems(validate(f'<table-wrap id="t1">{TABLE}</table-wrap>'))[0]
        self.assertEqual(
            'Line 3: <table-wrap id="t1"> does not have <label> nor <caption> with <title>',
            result["message"],
        )

    def test_missing_table(self):
        results = validate('<table-wrap id="t1"><label>T</label><graphic xlink:href="t.jpg"/></table-wrap>')
        self.assertEqual(["<table>"], titles(problems(results)))
        self.assertEqual(
            'Add the table coded as <table> (with <thead> and <tbody>) inside <table-wrap id="t1">',
            problems(results)[0]["advice"],
        )
        self.assertNotIn("<tbody>", titles(results))

    def test_table_and_graphic_without_alternatives(self):
        results = validate(
            '<table-wrap id="t1"><label>T</label>\n<graphic xlink:href="t.jpg"/>\n'
            f"{TABLE}</table-wrap>"
        )
        result = problems(results)[0]
        self.assertEqual("alternatives", result["title"])
        self.assertEqual(4, result["line"])
        self.assertEqual([3, 5], [r["line"] for r in result["related"]])
        self.assertEqual(
            'Put <table> and <graphic xlink:href="t.jpg"> inside <alternatives>, in <table-wrap>',
            result["advice"],
        )

    def test_table_and_graphic_in_alternatives(self):
        results = validate(
            '<table-wrap id="t1"><label>T</label><alternatives>'
            f'<graphic xlink:href="t.jpg"/>{TABLE}</alternatives></table-wrap>'
        )
        self.assertEqual([], problems(results))
        self.assertNotIn("alternatives", titles(results))

    def test_table_wrap_foot_is_accepted(self):
        results = validate(
            f'<table-wrap id="t1"><label>T</label>{TABLE}'
            "<table-wrap-foot><fn><p>Note</p></fn></table-wrap-foot></table-wrap>"
        )
        self.assertEqual([], problems(results))


class TableStructureTest(unittest.TestCase):
    def test_rows_directly_in_table(self):
        results = problems(
            validate(
                '<table-wrap id="t1"><label>T</label><table>\n'
                "<tr><th>A</th></tr>\n<tr><td>1</td></tr>\n</table></table-wrap>"
            )
        )
        self.assertEqual(
            ["table structure", "th in thead", "td in tbody", "<tbody>"], titles(results)
        )
        tr, th, td, tbody = results
        self.assertEqual("/article/body/table-wrap/table/tr[1]", tr["xpath"])
        self.assertEqual(4, tr["line"])
        self.assertEqual([5], [r["line"] for r in tr["related"]])
        self.assertEqual(
            "Line 4: <tr> is directly inside <table>, outside <thead> and <tbody>", tr["message"]
        )
        self.assertEqual("Line 4: <th> is outside <thead>", th["message"])
        self.assertEqual("Line 5: <td> is outside <tbody>", td["message"])
        self.assertEqual(RULES["tbody_error_level"], tbody["response"])

    def test_th_in_tbody(self):
        results = problems(
            validate(
                '<table-wrap id="t1"><label>T</label><table><tbody>'
                "<tr><th>A</th><td>1</td></tr></tbody></table></table-wrap>"
            )
        )
        self.assertEqual(["th in thead"], titles(results))

    def test_every_table_is_checked(self):
        results = validate(
            f'<table-wrap id="t1"><label>T</label>{TABLE}'
            "<table><tbody><tr><th>A</th></tr></tbody></table></table-wrap>"
        )
        self.assertEqual(["th in thead"], titles(problems(results)))


class ScopeTest(unittest.TestCase):
    def test_nested_sub_article_counted_once(self):
        results = validate(
            VALID,
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="es"><body>'
                '<sub-article article-type="reply" id="s2" xml:lang="es"><body>'
                f"{VALID}</body></sub-article></body></sub-article>"
            ),
        )
        ids = [r for r in results if r["title"] == "@id"]
        self.assertEqual(["article", "sub-article"], [r["parent"] for r in ids])
        self.assertEqual("s2", ids[1]["parent_id"])


if __name__ == "__main__":
    unittest.main()
