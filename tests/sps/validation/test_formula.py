import unittest

from lxml import etree

from packtools.sps.validation.formula import (
    ArticleDispFormulaValidation,
    ArticleInlineFormulaValidation,
)
from tests.sps.validation.rules_for_tests import rules as rules_for

DISP_RULES = rules_for("formula", "disp_formula_rules")
INLINE_RULES = rules_for("formula", "inline_formula_rules")
RULES = {
    ArticleDispFormulaValidation: DISP_RULES,
    ArticleInlineFormulaValidation: INLINE_RULES,
}

MML = '<mml:math id="m1"><mml:mi>x</mml:mi></mml:math>'
VALID_DISP = f'<disp-formula id="e1"><label>(1)</label>{MML}</disp-formula>'
VALID_INLINE = f'<p><inline-formula id="e3">{MML}</inline-formula></p>'


def validate(body, validation=ArticleDispFormulaValidation, rules=None, sub_articles=""):
    xml = (
        '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="en">\n'
        f"<body>\n{body}</body>\n{sub_articles}</article>"
    )
    rules = {**RULES[validation], **(rules or {})}
    return list(validation(etree.fromstring(xml), rules).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


def titles(results):
    return [r["title"] for r in results]


def by_title(results, title):
    return [r for r in results if r["title"] == title][0]


class PresenceTest(unittest.TestCase):
    def test_absent_is_not_reported_when_not_required(self):
        rules = {"article_types_requires": []}
        self.assertEqual([], validate("<p>x</p>", rules=rules))
        self.assertEqual([], validate("<p>x</p>", ArticleInlineFormulaValidation, rules=rules))

    def test_absent_when_required(self):
        result = validate("<p>x</p>", rules={"article_types_requires": ["research-article"]})[0]
        self.assertEqual(DISP_RULES["absent_error_level"], result["response"])
        self.assertIn("has no <disp-formula>", result["message"])


class DispFormulaTest(unittest.TestCase):
    def test_valid(self):
        results = validate(VALID_DISP)
        self.assertEqual([], problems(results))
        self.assertEqual(
            [
                "@id",
                "@id prefix",
                "<label>",
                "mml:math or tex-math",
                "mml:math @id",
                "mml:math @id prefix",
            ],
            titles(results),
        )

    def test_missing_id(self):
        result = problems(validate(f"<disp-formula><label>(1)</label>{MML}</disp-formula>"))[0]
        self.assertEqual("Line 3: <disp-formula> does not have the attribute @id", result["message"])
        self.assertTrue(result["advice"].endswith('Example: <disp-formula id="e1">'))

    def test_id_prefix(self):
        xml = f'<disp-formula id="f1"><label>(1)</label>{MML}</disp-formula>'
        result = problems(validate(xml))[0]
        self.assertEqual(DISP_RULES["id_prefix_error_level"], result["response"])
        self.assertEqual(
            'Line 3: In <disp-formula id="f1">, the id "f1" does not start with "e"',
            result["message"],
        )
        self.assertEqual(
            'Change the id to start with "e", for example "e1". '
            "If an <xref> refers to this id, update its rid too",
            result["advice"],
        )

    def test_missing_label(self):
        result = problems(validate(f'<disp-formula id="e1">{MML}</disp-formula>'))[0]
        self.assertEqual(DISP_RULES["label_error_level"], result["response"])
        self.assertEqual('Add <label>(1)</label> inside <disp-formula id="e1">', result["advice"])

    def test_without_codification(self):
        result = problems(
            validate('<disp-formula id="e1"><label>(1)</label><graphic xlink:href="f.png"/></disp-formula>')
        )[0]
        self.assertEqual(DISP_RULES["codification_error_level"], result["response"])
        self.assertEqual(
            'Line 3: <disp-formula id="e1"> does not have the formula coded in <mml:math> or <tex-math>',
            result["message"],
        )

    def test_mml_math_id(self):
        result = problems(
            validate('<disp-formula id="e1"><label>(1)</label>\n<mml:math/></disp-formula>')
        )[0]
        self.assertEqual("mml:math @id", result["title"])
        self.assertEqual(4, result["line"])
        self.assertEqual("/article/body/disp-formula/mml:math", result["xpath"])

    def test_mml_math_id_prefix(self):
        result = problems(
            validate(
                '<disp-formula id="e1"><label>(1)</label><mml:math id="x1"/></disp-formula>'
            )
        )[0]
        self.assertEqual("mml:math @id prefix", result["title"])
        self.assertIn('does not start with "m"', result["message"])


class MathMLRecommendationTest(unittest.TestCase):
    def test_only_tex(self):
        results = validate(
            '<disp-formula id="e1"><label>(1)</label>\n<tex-math>x</tex-math></disp-formula>'
        )
        result = by_title(results, "MathML recommendation")
        self.assertEqual(DISP_RULES["mathml_error_level"], result["response"])
        self.assertEqual(4, result["line"])
        self.assertEqual(
            'Line 4: <disp-formula id="e1"> has the formula only in LaTeX (<tex-math>), '
            "which screen readers cannot read",
            result["message"],
        )

    def test_tex_and_mml(self):
        results = validate(
            f'<disp-formula id="e1"><label>(1)</label><alternatives>{MML}'
            "<tex-math>x</tex-math></alternatives></disp-formula>"
        )
        self.assertEqual("OK", by_title(results, "MathML recommendation")["response"])
        self.assertEqual([], problems(results))

    def test_only_mml_has_no_recommendation(self):
        self.assertNotIn("MathML recommendation", titles(validate(VALID_DISP)))


class AlternativesTest(unittest.TestCase):
    def test_versions_outside_alternatives(self):
        results = validate(
            '<disp-formula id="e1"><label>(1)</label>\n'
            f'{MML}\n<graphic xlink:href="f.png"/></disp-formula>'
        )
        result = by_title(results, "alternatives")
        self.assertEqual(DISP_RULES["alternatives_error_level"], result["response"])
        self.assertEqual(5, result["line"])
        self.assertEqual([3, 4], [r["line"] for r in result["related"]])
        self.assertEqual(
            'Line 5: <disp-formula id="e1"> has 2 versions of the same formula '
            "(<mml:math>, <graphic>) outside <alternatives>",
            result["message"],
        )
        self.assertEqual(
            'Put <mml:math>, <graphic> inside <alternatives>, in <disp-formula id="e1">',
            result["advice"],
        )

    def test_versions_in_alternatives(self):
        results = validate(
            f'<disp-formula id="e1"><label>(1)</label><alternatives>{MML}'
            '<graphic xlink:href="f.png"/></alternatives></disp-formula>'
        )
        self.assertEqual([], problems(results))
        self.assertNotIn("alternatives", titles(results))


class InlineFormulaTest(unittest.TestCase):
    def test_valid(self):
        results = validate(VALID_INLINE, ArticleInlineFormulaValidation)
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["@id", "@id prefix", "mml:math or tex-math", "mml:math @id", "mml:math @id prefix"],
            titles(results),
        )

    def test_no_label(self):
        results = validate(VALID_INLINE, ArticleInlineFormulaValidation)
        self.assertNotIn("<label>", titles(results))

    def test_id_prefix(self):
        """Mesmo prefixo "e" de <disp-formula> (SPS, "Sugestão de Atribuição de @id")."""
        (result,) = problems(
            validate(
                f'<p><inline-formula id="ieq4">{MML}</inline-formula></p>',
                ArticleInlineFormulaValidation,
            )
        )
        self.assertEqual(INLINE_RULES["id_prefix_error_level"], result["response"])
        self.assertEqual("@id prefix", result["title"])
        self.assertEqual(3, result["line"])
        self.assertEqual("/article/body/p/inline-formula", result["xpath"])
        self.assertEqual(
            'Line 3: In <inline-formula id="ieq4">, the id "ieq4" does not start with "e"',
            result["message"],
        )
        self.assertEqual(
            'Change the id to start with "e", for example "e1". '
            "If an <xref> refers to this id, update its rid too",
            result["advice"],
        )

    def test_id_prefix_error_level_is_configurable(self):
        (result,) = problems(
            validate(
                f'<p><inline-formula id="ieq4">{MML}</inline-formula></p>',
                ArticleInlineFormulaValidation,
                rules={"id_prefix_error_level": "WARNING"},
            )
        )
        self.assertEqual("WARNING", result["response"])

    def test_missing_id_and_codification(self):
        results = problems(validate("<p><inline-formula/></p>", ArticleInlineFormulaValidation))
        self.assertEqual(["@id", "mml:math or tex-math"], titles(results))
        self.assertTrue(results[0]["advice"].endswith('Example: <inline-formula id="e1">'))


class ScopeTest(unittest.TestCase):
    def test_nested_sub_article_counted_once(self):
        results = validate(
            VALID_DISP,
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="es"><body>'
                '<sub-article article-type="reply" id="s2" xml:lang="es"><body>'
                f"{VALID_DISP}</body></sub-article></body></sub-article>"
            ),
        )
        ids = [r for r in results if r["title"] == "@id"]
        self.assertEqual(["article", "sub-article"], [r["parent"] for r in ids])
        self.assertEqual("s2", ids[1]["parent_id"])


if __name__ == "__main__":
    unittest.main()
