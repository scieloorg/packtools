import unittest

from lxml import etree

from packtools.sps.validation.supplementary_material import XmlSupplementaryMaterialValidation
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("supplementary_material", "supplementary_materials_rules")

SUPP = (
    '<supplementary-material id="s1"><label>Material 1</label>'
    '<media xlink:href="d.pdf" mimetype="application" mime-subtype="pdf"/>'
    "</supplementary-material>"
)


def validate(body, back="", sub_articles=""):
    xml = (
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="en">\n'
        f"<body>\n{body}</body>\n<back>{back}</back>\n{sub_articles}</article>"
    )
    return list(XmlSupplementaryMaterialValidation(etree.fromstring(xml), RULES).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


class SupplementaryMaterialTest(unittest.TestCase):
    def test_valid(self):
        results = validate(f'<sec sec-type="supplementary-material">{SUPP}</sec>')
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["@id", "media or graphic", "<label>", "@sec-type", "Position of supplementary materials"],
            [r["title"] for r in results],
        )

    def test_media_and_graphic_content_is_not_validated_here(self):
        results = validate(
            '<supplementary-material id="s1"><label>1</label>'
            '<media xlink:href="x.exe"/></supplementary-material>'
        )
        self.assertEqual([], problems(results))

    def test_missing_id_label_and_file(self):
        results = problems(validate("<p><supplementary-material/></p>\n"))
        self.assertEqual(["@id", "media or graphic", "<label>"], [r["title"] for r in results])
        self.assertEqual([3, 3, 3], [r["line"] for r in results])
        self.assertEqual(
            "Line 3: <supplementary-material> does not have <media> or <graphic> "
            "to indicate the file of the material",
            results[1]["message"],
        )
        self.assertEqual(
            'Add <graphic xlink:href="image.jpg"/> (for images) or <media xlink:href="file.pdf"/> '
            "(for other files) inside <supplementary-material>",
            results[1]["advice"],
        )

    def test_empty_label(self):
        results = problems(
            validate(
                '<supplementary-material id="s1">\n<label/>\n'
                '<media mimetype="application" mime-subtype="pdf" xlink:href="a-s1.pdf"/>'
                "</supplementary-material>\n"
            )
        )
        self.assertEqual(["<label>"], [r["title"] for r in results])
        self.assertEqual(RULES["label_error_level"], results[0]["response"])
        self.assertEqual(4, results[0]["line"])
        self.assertEqual("Line 4: <label> is empty", results[0]["message"])
        self.assertEqual(
            "Write the content of <label>. Example: <label>Supplementary Material 1</label>",
            results[0]["advice"],
        )

    def test_id_with_no_value(self):
        results = problems(
            validate(
                '<supplementary-material id=""><label>1</label>'
                '<media mimetype="application" mime-subtype="pdf" xlink:href="a-s1.pdf"/>'
                "</supplementary-material>\n"
            )
        )
        self.assertEqual(["@id"], [r["title"] for r in results])
        self.assertEqual(
            'Line 3: <supplementary-material id=""> has the attribute @id with no value',
            results[0]["message"],
        )

    def test_sec_type(self):
        result = problems(validate(f'<sec sec-type="methods">\n{SUPP}</sec>'))[0]
        self.assertEqual("@sec-type", result["title"])
        self.assertEqual("/article/body/sec", result["xpath"])
        self.assertEqual([4], [r["line"] for r in result["related"]])
        self.assertEqual(
            'Line 3: <sec sec-type="methods"> contains <supplementary-material>, '
            'but its sec-type is "methods"',
            result["message"],
        )
        self.assertEqual(
            'Use sec-type="supplementary-material" in <sec sec-type="methods">',
            result["advice"],
        )

    def test_sec_without_sec_type(self):
        result = problems(validate(f"<sec>{SUPP}</sec>"))[0]
        self.assertEqual("Line 3: <sec> does not have the attribute @sec-type", result["message"])

    def test_inside_app(self):
        results = problems(validate("", back=f"<app-group><app>{SUPP}</app></app-group>"))
        self.assertEqual(1, len(results))
        self.assertEqual("app", results[0]["sub_item"])
        self.assertEqual(["/article/back/app-group/app"], [r["xpath"] for r in results[0]["related"]])
        self.assertTrue(results[0]["message"].endswith("is inside <app>, where it is not allowed"))

    def test_position(self):
        results = validate(
            f'<sec sec-type="supplementary-material">{SUPP}</sec>\n<sec><title>Last</title></sec>'
        )
        result = problems(results)[0]
        self.assertEqual("Position of supplementary materials", result["title"])
        self.assertEqual(3, result["line"])
        self.assertEqual(
            'Move <sec sec-type="supplementary-material"> to the end of <body>, '
            "after the other sections, or into <back>",
            result["advice"],
        )

    def test_position_in_back(self):
        results = validate("<sec/>", back=f'<sec sec-type="supplementary-material">{SUPP}</sec>')
        self.assertEqual([], problems(results))

    def test_inline_supplementary_material(self):
        results = problems(
            validate(
                "<p><inline-supplementary-material>S1</inline-supplementary-material></p>\n"
                "<p><inline-supplementary-material>S2</inline-supplementary-material></p>"
            )
        )
        self.assertEqual([3, 4], [r["line"] for r in results])
        self.assertEqual(
            "Line 3: <inline-supplementary-material> is not allowed", results[0]["message"]
        )

    def test_nested_sub_article_counted_once(self):
        results = validate(
            "",
            sub_articles=(
                '<sub-article article-type="translation" id="t1" xml:lang="es"><body>'
                '<sub-article article-type="reply" id="r1" xml:lang="es"><body>'
                f'<sec sec-type="supplementary-material">{SUPP}</sec>'
                "</body></sub-article></body></sub-article>"
            ),
        )
        self.assertEqual(1, len([r for r in results if r["title"] == "@id"]))
        self.assertEqual("r1", results[0]["parent_id"])


if __name__ == "__main__":
    unittest.main()
