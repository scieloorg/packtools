import unittest

from lxml import etree

from packtools.sps.validation.alternatives import XMLAlternativesValidation
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("alternatives")

TABLE_ALT = '<alternatives><graphic xlink:href="t.svg"/><table/></alternatives>'
FORMULA_ALT = (
    '<alternatives><mml:math id="m1"/><graphic xlink:href="e.svg"/></alternatives>'
)


def validate(body, rules=None):
    xml = (
        '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="en">\n'
        f"<body>\n{body}</body></article>"
    )
    return list(XMLAlternativesValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


def titles(results):
    return [r["title"] for r in results]


class AlternativesTest(unittest.TestCase):
    def test_without_alternatives(self):
        self.assertEqual([], validate('<table-wrap id="t1"><table/></table-wrap>'))

    def test_valid_table_wrap(self):
        results = validate(f'<table-wrap id="t1">{TABLE_ALT}</table-wrap>')
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["Alternatives validation", "Both versions in alternatives", "SVG format in alternatives"],
            titles(results),
        )
        self.assertEqual(
            "Line 3: Got <graphic>, <table>, expected <graphic>, <table>", results[0]["message"]
        )

    def test_valid_formulas(self):
        for tag in ("disp-formula", "inline-formula"):
            with self.subTest(tag=tag):
                self.assertEqual([], problems(validate(f'<p><{tag} id="e1">{FORMULA_ALT}</{tag}></p>')))

    def test_tex_math_is_a_coded_version(self):
        results = validate(
            '<disp-formula id="e1"><alternatives><tex-math>x</tex-math>'
            '<graphic xlink:href="e.svg"/></alternatives></disp-formula>'
        )
        self.assertEqual([], problems(results))

    def test_unknown_parent_is_ignored(self):
        self.assertEqual([], validate('<p><alternatives><graphic xlink:href="a.jpg"/></alternatives></p>'))


class ChildrenTest(unittest.TestCase):
    def test_child_not_allowed(self):
        results = problems(
            validate('<fig id="f1"><alternatives><graphic xlink:href="a.jpg"/>\n<table/></alternatives></fig>')
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(4, result["line"])
        self.assertEqual("/article/body/fig/alternatives/table", result["xpath"])
        self.assertEqual("Line 4: <table> is not allowed in <alternatives> of <fig>", result["message"])
        self.assertEqual(
            "In <alternatives> of <fig>, use only <graphic>, <media>. "
            "Remove <table> or move it out of <alternatives>",
            result["advice"],
        )

    def test_mathml_name_uses_prefix(self):
        result = problems(
            validate('<table-wrap id="t1"><alternatives><table/><mml:math/></alternatives></table-wrap>')
        )[0]
        self.assertEqual("mml:math", result["got_value"])
        self.assertNotIn("{http", result["message"])

    def test_single_child(self):
        results = problems(
            validate('<disp-formula id="e1"><alternatives><mml:math id="m1"/></alternatives></disp-formula>')
        )
        self.assertEqual(["alternatives with one child"], titles(results))
        self.assertEqual(
            "Line 3: <alternatives> has only one version (<mml:math>); <alternatives> is used "
            "only for two or more versions of the same content",
            results[0]["message"],
        )
        self.assertEqual(
            "Remove <alternatives> and keep <mml:math> directly in <disp-formula>, "
            "or add the other version of the content inside <alternatives>",
            results[0]["advice"],
        )


class CodedAndImageTest(unittest.TestCase):
    def test_missing_image(self):
        results = problems(
            validate('<disp-formula id="e1"><alternatives><mml:math id="m1"/><tex-math>x</tex-math></alternatives></disp-formula>')
        )
        self.assertEqual(["Both versions in alternatives"], titles(results))
        self.assertEqual(
            "Line 3: <alternatives> of <disp-formula> does not have <graphic>", results[0]["message"]
        )
        self.assertEqual(
            "In <alternatives> of <disp-formula>, put the coded version "
            "(<mml:math> or <tex-math>) and its image (<graphic>)",
            results[0]["advice"],
        )

    def test_missing_coded_version(self):
        results = problems(
            validate(
                '<table-wrap id="t1"><alternatives><graphic xlink:href="a.svg"/>'
                '<graphic xlink:href="b.svg"/></alternatives></table-wrap>'
            )
        )
        self.assertEqual(
            "Line 3: <alternatives> of <table-wrap> does not have <table>", results[0]["message"]
        )

    def test_fig_has_no_coded_version_checks(self):
        results = validate('<fig id="f1"><alternatives><graphic xlink:href="a.jpg"/><media xlink:href="a.mp4"/></alternatives></fig>')
        self.assertEqual(["Alternatives validation"], titles(results))

    def test_image_not_svg(self):
        results = problems(
            validate('<table-wrap id="t1"><alternatives>\n<graphic xlink:href="t.JPG"/><table/></alternatives></table-wrap>')
        )
        self.assertEqual(["SVG format in alternatives"], titles(results))
        self.assertEqual(4, results[0]["line"])
        self.assertEqual([3], [r["line"] for r in results[0]["related"]])

    def test_svg_uppercase(self):
        results = validate('<table-wrap id="t1"><alternatives><graphic xlink:href="t.SVG"/><table/></alternatives></table-wrap>')
        self.assertEqual([], problems(results))

    def test_alt_text_and_long_desc_not_needed(self):
        results = problems(
            validate(
                '<table-wrap id="t1"><alternatives><graphic xlink:href="t.svg">\n'
                "<alt-text>Table</alt-text>\n<long-desc>Long</long-desc></graphic>"
                "<table/></alternatives></table-wrap>"
            )
        )
        self.assertEqual(["No alt-text in alternatives", "No long-desc in alternatives"], titles(results))
        self.assertEqual([4, 5], [r["line"] for r in results])
        self.assertEqual(
            "Line 4: <alt-text> is not needed in the image of <alternatives>, "
            "because the coded version is already accessible",
            results[0]["message"],
        )
        self.assertEqual('Remove <alt-text> from <graphic xlink:href="t.svg">', results[0]["advice"])

    def test_alt_text_kept_when_coded_version_is_missing(self):
        # dois <graphic> sem <table>: aponta só a falta da versão codificada;
        # não pede para remover <alt-text>, que é a única descrição da tabela
        results = problems(
            validate(
                '<table-wrap id="t1"><alternatives>\n'
                '<graphic xlink:href="a.svg"><alt-text>Table</alt-text></graphic>\n'
                '<graphic xlink:href="b.svg"><long-desc>Long</long-desc></graphic>\n'
                "</alternatives></table-wrap>"
            )
        )
        self.assertEqual(["Both versions in alternatives"], titles(results))
        self.assertEqual(RULES["both_versions_error_level"], results[0]["response"])
        self.assertEqual(3, results[0]["line"])
        self.assertEqual(
            "Line 3: <alternatives> of <table-wrap> does not have <table>", results[0]["message"]
        )
        self.assertEqual(
            "In <alternatives> of <table-wrap>, put the coded version "
            "(<table>) and its image (<graphic>)",
            results[0]["advice"],
        )

    def test_alt_text_in_formula_without_coded_version(self):
        results = validate(
            '<disp-formula id="e1"><alternatives>'
            '<graphic xlink:href="a.svg"><alt-text>x</alt-text></graphic>'
            '<graphic xlink:href="b.svg"/></alternatives></disp-formula>'
        )
        self.assertEqual([], [t for t in titles(results) if t.startswith("No ")])

    def test_alt_text_not_needed_when_mathml_is_present(self):
        results = problems(
            validate(
                '<disp-formula id="e1"><alternatives><mml:math id="m1"/>\n'
                '<graphic xlink:href="e.svg"><alt-text>x</alt-text></graphic>'
                "</alternatives></disp-formula>"
            )
        )
        self.assertEqual(["No alt-text in alternatives"], titles(results))
        self.assertEqual(RULES["graphic_accessibility_error_level"], results[0]["response"])
        self.assertEqual(4, results[0]["line"])
        self.assertEqual(
            "Line 4: <alt-text> is not needed in the image of <alternatives>, "
            "because the coded version is already accessible",
            results[0]["message"],
        )
        self.assertEqual('Remove <alt-text> from <graphic xlink:href="e.svg">', results[0]["advice"])


if __name__ == "__main__":
    unittest.main()
