import unittest

from lxml import etree

from packtools.sps.validation.fig import ArticleFigValidation


RULES = {
    "article_types_requires": ["research-article"],
    "absent_error_level": "WARNING",
    "id_error_level": "CRITICAL",
    "graphic_error_level": "CRITICAL",
    "fig_type_error_level": "ERROR",
    "xml_lang_in_fig_group_error_level": "ERROR",
    "allowed_fig_types": ["graphic", "chart", "diagram", "drawing", "illustration", "map"],
}


def validate(body, article_type="research-article", rules=None, sub_articles=""):
    xml = (
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'article-type="{article_type}" xml:lang="pt">\n'
        f"<body>{body}</body>\n"
        f"{sub_articles}"
        "</article>"
    )
    return list(ArticleFigValidation(etree.fromstring(xml), rules or RULES).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


class FigPresenceTest(unittest.TestCase):
    def test_no_fig_when_required(self):
        results = validate("<p>Text without figures.</p>")
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("fig presence", result["title"])
        self.assertEqual("fig", result["item"])
        self.assertEqual("WARNING", result["response"])
        self.assertEqual("/article", result["xpath"])
        self.assertEqual(
            'Line 1: <article article-type="research-article" xml:lang="pt"> has no <fig>, '
            "but documents of type research-article usually have figures",
            result["message"],
        )
        self.assertEqual(
            "If the document has figures, identify each one with <fig>. "
            'If it has none, check whether article-type="research-article" is correct',
            result["advice"],
        )

    def test_no_fig_when_not_required(self):
        self.assertEqual([], validate("<p>Text.</p>", article_type="editorial"))

    def test_fig_only_in_sub_article_satisfies_presence(self):
        results = validate(
            "<p>Text.</p>",
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="en">'
                '<body><fig id="f1"><graphic xlink:href="a.jpg"/></fig></body>'
                "</sub-article>"
            ),
        )
        self.assertNotIn("fig presence", [r["title"] for r in results])


class FigTest(unittest.TestCase):
    def test_valid_fig(self):
        results = validate(
            '<fig id="f01" fig-type="chart"><label>Figure 1</label>'
            '<graphic xlink:href="image.jpg"/></fig>'
        )
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["@id", "<graphic>", "@fig-type"], [r["title"] for r in results]
        )

    def test_does_not_validate_graphic_content_or_accessibility(self):
        # validados por graphic.py e accessibility_data.py
        results = validate('<fig id="f01"><graphic xlink:href="image.svg"/></fig>')
        self.assertEqual([], problems(results))

    def test_missing_id(self):
        results = problems(validate('<fig><graphic xlink:href="image.jpg"/></fig>'))
        self.assertEqual(1, len(results))
        self.assertEqual("CRITICAL", results[0]["response"])
        self.assertEqual("/article/body/fig", results[0]["xpath"])
        self.assertEqual("Line 2: <fig> does not have the attribute @id", results[0]["message"])
        self.assertEqual(
            'Add the attribute @id to <fig>. Example: <fig id="f1">', results[0]["advice"]
        )

    def test_missing_graphic(self):
        results = problems(validate('<fig id="f1"><label>Figure 1</label></fig>'))
        self.assertEqual(1, len(results))
        self.assertEqual("CRITICAL", results[0]["response"])
        self.assertEqual('Line 2: <fig id="f1"> does not have <graphic>', results[0]["message"])
        self.assertEqual(
            'Add <graphic xlink:href="image.jpg"/> inside <fig id="f1">',
            results[0]["advice"],
        )

    def test_graphic_inside_alternatives(self):
        results = validate(
            '<fig id="f1"><alternatives><graphic xlink:href="a.svg"/>'
            '<graphic xlink:href="a.png"/></alternatives></fig>'
        )
        self.assertEqual([], problems(results))

    def test_invalid_fig_type(self):
        results = problems(
            validate('<fig id="f1" fig-type="photo"><graphic xlink:href="a.jpg"/></fig>')
        )
        self.assertEqual(1, len(results))
        self.assertEqual("ERROR", results[0]["response"])
        self.assertEqual(
            'Line 2: In <fig id="f1" fig-type="photo">, the value "photo" of @fig-type is not allowed',
            results[0]["message"],
        )
        self.assertEqual(
            'Replace "photo" with one of the allowed values: '
            "graphic, chart, diagram, drawing, illustration, map",
            results[0]["advice"],
        )

    def test_valid_fig_types(self):
        for fig_type in RULES["allowed_fig_types"]:
            with self.subTest(fig_type=fig_type):
                results = validate(
                    f'<fig id="f1" fig-type="{fig_type}"><graphic xlink:href="a.jpg"/></fig>'
                )
                self.assertEqual([], problems(results))

    def test_missing_xml_lang_in_fig_group(self):
        results = problems(
            validate(
                '<fig-group id="fg1">'
                '<fig id="f1" xml:lang="pt"><graphic xlink:href="a.jpg"/></fig>'
                '<fig id="f2"><graphic xlink:href="b.jpg"/></fig>'
                "</fig-group>"
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("@xml:lang in fig-group", results[0]["title"])
        self.assertEqual("/article/body/fig-group/fig[2]", results[0]["xpath"])
        self.assertEqual(
            'Line 2: <fig id="f2"> is inside <fig-group> and does not have the attribute '
            "@xml:lang, which identifies the language of each version of the figure",
            results[0]["message"],
        )
        self.assertEqual(
            'Add the attribute @xml:lang to <fig id="f2">. Example: <fig xml:lang="en">',
            results[0]["advice"],
        )

    def test_xml_lang_not_required_outside_fig_group(self):
        results = validate('<fig id="f1"><graphic xlink:href="a.jpg"/></fig>')
        self.assertNotIn("@xml:lang in fig-group", [r["title"] for r in results])


class FigInSubArticlesTest(unittest.TestCase):
    def test_context_and_location_of_fig_in_sub_article(self):
        results = problems(
            validate(
                '<fig id="f1"><graphic xlink:href="a.jpg"/></fig>',
                sub_articles=(
                    '<sub-article article-type="translation" id="s1" xml:lang="en">\n'
                    "<body>\n"
                    '<fig><graphic xlink:href="a.jpg"/></fig>\n'
                    "</body>\n"
                    "</sub-article>\n"
                ),
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(5, result["line"])
        self.assertEqual("/article/sub-article/body/fig", result["xpath"])
        self.assertEqual("sub-article", result["parent"])
        self.assertEqual("s1", result["parent_id"])
        self.assertEqual("translation", result["parent_article_type"])
        self.assertEqual("en", result["parent_lang"])

    def test_fig_in_nested_sub_article_is_validated_once(self):
        results = validate(
            '<fig id="f1"><graphic xlink:href="a.jpg"/></fig>',
            sub_articles=(
                '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
                "<body><p/></body>"
                '<sub-article article-type="translation" id="s2" xml:lang="pt">'
                '<body><fig><graphic xlink:href="a.jpg"/></fig></body>'
                "</sub-article>"
                "</sub-article>"
            ),
        )
        self.assertEqual(1, len(problems(results)))
        self.assertEqual("s2", problems(results)[0]["parent_id"])


if __name__ == "__main__":
    unittest.main()
