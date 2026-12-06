import unittest

from lxml import etree

from packtools.sps.models.formula import ArticleFormulas, Formula

XML = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML" '
    'article-type="research-article" xml:lang="pt">'
    "<body>"
    '<disp-formula id="e1"><label>(1)</label><alternatives>'
    '<mml:math id="m1"><mml:mi>x</mml:mi></mml:math><tex-math id="tx1">x</tex-math>'
    '<graphic xlink:href=" e1.jpg "/></alternatives></disp-formula>'
    '<p>Texto <inline-formula id="i1"><tex-math>y</tex-math></inline-formula></p>'
    "</body>"
    '<sub-article article-type="translation" id="s1" xml:lang="en">'
    '<body><disp-formula id="e2"><graphic xlink:href="e2.jpg"/></disp-formula>'
    '<p><inline-formula id="i2"><mml:math><mml:mi>z</mml:mi></mml:math></inline-formula></p></body>'
    "</sub-article>"
    "</article>"
)


class FormulaTest(unittest.TestCase):
    def setUp(self):
        self.xmltree = etree.fromstring(XML)

    def test_disp_formula_data(self):
        self.assertEqual(
            Formula(self.xmltree.find(".//disp-formula")).data,
            {
                "alternative_parent": "disp-formula",
                "id": "e1",
                "label": "(1)",
                "alternative_elements": [
                    "{http://www.w3.org/1998/Math/MathML}math",
                    "tex-math",
                    "graphic",
                ],
                "mml_math": "x",
                "mml_math_id": "m1",
                "tex_math": "x",
                "graphic": ["e1.jpg"],
            },
        )

    def test_inline_formula_data(self):
        self.assertEqual(
            Formula(self.xmltree.find(".//inline-formula")).data,
            {
                "alternative_parent": "inline-formula",
                "id": "i1",
                "label": None,
                "alternative_elements": [],
                "mml_math": None,
                "mml_math_id": None,
                "tex_math": "y",
                "graphic": [],
            },
        )

    def test_disp_formula_items(self):
        # contrato (core): propriedades iteráveis; lê parent_lang
        items = list(ArticleFormulas(self.xmltree).disp_formula_items)
        self.assertEqual(
            [(i["id"], i["parent"], i["parent_id"], i["parent_lang"]) for i in items],
            [("e1", "article", None, "pt"), ("e2", "sub-article", "s1", "en")],
        )

    def test_inline_formula_items(self):
        items = list(ArticleFormulas(self.xmltree).inline_formula_items)
        self.assertEqual(
            [(i["id"], i["parent"], i["parent_lang"], i["mml_math"]) for i in items],
            [("i1", "article", "pt", None), ("i2", "sub-article", "en", "z")],
        )


if __name__ == "__main__":
    unittest.main()
