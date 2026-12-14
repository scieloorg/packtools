import unittest

from lxml import etree

from packtools.sps.validation.graphic import XMLGraphicValidation
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("graphic")


def validate(body, sub_articles="", rules=None):
    xml = (
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="en">\n'
        f"<body>\n{body}</body>\n{sub_articles}</article>"
    )
    return list(XMLGraphicValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


class GraphicTest(unittest.TestCase):
    def test_valid(self):
        results = validate('<fig id="f1"><graphic xlink:href="a.jpg"/></fig>\n')
        self.assertEqual(["OK"], [r["response"] for r in results])
        self.assertEqual("/article/body/fig/graphic", results[0]["xpath"])
        self.assertEqual(3, results[0]["line"])

    def test_id_is_not_required(self):
        results = validate('<graphic xlink:href="a.png"/><inline-graphic xlink:href="b.png"/>')
        self.assertEqual([], problems(results))
        self.assertNotIn("@id", [r["title"] for r in results])

    def test_missing_xlink_href(self):
        for tag in ("graphic", "inline-graphic"):
            with self.subTest(tag=tag):
                result = validate(f"<p><{tag}/></p>\n")[0]
                self.assertEqual(RULES["xlink_href_error_level"], result["response"])
                self.assertEqual(f"Line 3: <{tag}> does not have the attribute @xlink:href", result["message"])
                self.assertIn(f'<{tag} xlink:href="image.jpg"/>', result["advice"])

    def test_extensions(self):
        for href, expected in (
            ("a.jpg", "OK"), ("a.JPEG", "OK"), ("a.png", "OK"), ("a.tif", "OK"),
            ("a.tiff", "OK"), ("a.gif", RULES["xlink_href_error_level"]), ("a", RULES["xlink_href_error_level"]),
        ):
            with self.subTest(href=href):
                result = validate(f'<graphic xlink:href="{href}"/>')[0]
                self.assertEqual(expected, result["response"])

    def test_extensions_from_rules(self):
        rules = {**RULES, "valid_extension": ["gif"]}
        result = validate('<graphic xlink:href="a.jpg"/>', rules=rules)[0]
        self.assertIn("(gif)", result["advice"])


class SvgTest(unittest.TestCase):
    def test_svg_in_alternatives(self):
        results = validate(
            '<fig id="f1"><alternatives><graphic xlink:href="a.svg"/>'
            '<graphic xlink:href="a.png"/></alternatives></fig>'
        )
        svg = [r for r in results if r["title"] == "SVG in alternatives"]
        self.assertEqual(["OK"], [r["response"] for r in svg])

    def test_svg_outside_alternatives(self):
        results = validate('<fig id="f1">\n<graphic xlink:href="a.SVG"/></fig>')
        result = [r for r in results if r["title"] == "SVG in alternatives"][0]
        self.assertEqual(RULES["svg_error_level"], result["response"])
        self.assertEqual(4, result["line"])
        self.assertEqual([3], [r["line"] for r in result["related"]])
        self.assertEqual(
            'Line 4: <graphic xlink:href="a.SVG"> uses the SVG file "a.SVG", '
            "but SVG files are accepted only inside <alternatives>",
            result["message"],
        )
        self.assertEqual(
            '<graphic xlink:href="a.SVG"> inside <alternatives>, together with the same image '
            "in another format, or convert the file to one of these formats: jpg, jpeg, png, tif, tiff",
            result["advice"][len("Put "):],
        )

    def test_non_svg_has_no_svg_result(self):
        results = validate('<graphic xlink:href="a.png"/>')
        self.assertNotIn("SVG in alternatives", [r["title"] for r in results])


class ScopeTest(unittest.TestCase):
    def test_graphic_of_supplementary_material_validated_once(self):
        results = validate(
            '<supplementary-material id="s1"><graphic xlink:href="a.gif"/></supplementary-material>'
        )
        self.assertEqual(1, len(results))

    def test_sub_article_context(self):
        results = validate(
            "",
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="es">'
                '<body><sub-article article-type="reply" id="s2" xml:lang="es">'
                '<body><graphic xlink:href="a.gif"/></body></sub-article></body></sub-article>'
            ),
        )
        self.assertEqual(1, len(results))
        self.assertEqual("sub-article", results[0]["parent"])
        self.assertEqual("s2", results[0]["parent_id"])


if __name__ == "__main__":
    unittest.main()
