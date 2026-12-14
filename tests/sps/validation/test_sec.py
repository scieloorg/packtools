import unittest

from lxml import etree

from packtools.sps.validation.sec import XMLSecValidation
from packtools.sps.validation.xml_validations import validate_secs
from tests.sps.validation.rules_for_tests import all_rules, rules as rules_for

RULES = rules_for("sec")


def validate(body="", back="", front="", sub_articles="", rules=None):
    xml = (
        '<article article-type="research-article" xml:lang="en">\n'
        f"<front><article-meta>{front}</article-meta></front>\n"
        f"<body>{body}</body>\n"
        f"<back>{back}</back>\n"
        f"{sub_articles}"
        "</article>"
    )
    return list(XMLSecValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


def titled(results, title):
    return [r for r in results if r["title"] == title]


class SecTitleTest(unittest.TestCase):
    def test_valid_sec(self):
        results = validate('<sec sec-type="intro"><title>Introduction</title><p>Text.</p></sec>')
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["sec title", "sec type value", "sec content"], [r["title"] for r in results]
        )

    def test_title_with_mixed_content(self):
        results = validate("<sec><title><italic>In vitro</italic> tests</title><p>Text.</p></sec>")
        title = titled(results, "sec title")[0]
        self.assertEqual("OK", title["response"])
        self.assertEqual("In vitro tests", title["got_value"])
        self.assertEqual("/article/body/sec/title", title["xpath"])

    def test_missing_title(self):
        results = problems(validate("<sec id=\"s1\"><p>Text.</p></sec>"))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("sec title", result["title"])
        self.assertEqual(RULES["title_error_level"], result["response"])
        self.assertEqual("/article/body/sec", result["xpath"])
        self.assertEqual(3, result["line"])
        self.assertEqual(
            'Line 3: <sec id="s1"> does not have a title, which is required for accessibility',
            result["message"],
        )
        self.assertEqual(
            'Add the title of the section inside <sec id="s1">. Example: <title>Methods</title>',
            result["advice"],
        )

    def test_empty_title(self):
        results = problems(validate("<sec><title> </title><p>Text.</p></sec>"))
        self.assertEqual(["sec title"], [r["title"] for r in results])

    def test_abstract_sections_are_not_validated(self):
        results = validate(
            front="<abstract><sec><p>Objective.</p></sec></abstract>",
            body="<p>Text.</p>",
        )
        self.assertEqual([], results)


class SecTypeTest(unittest.TestCase):
    def test_invalid_value(self):
        results = problems(validate('<sec sec-type="method"><title>M</title><p>T</p></sec>'))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["sec_type_value_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: In <sec sec-type="method">, the value "method" of @sec-type is not allowed',
            results[0]["message"],
        )
        self.assertEqual(
            'Replace "method" with one of the allowed values: cases, conclusions, '
            "data-availability, discussion, intro, materials, methods, results, subjects, "
            'supplementary-material, transcript. To combine types, separate them with "|", '
            'for example sec-type="materials|methods"',
            results[0]["advice"],
        )

    def test_combined_with_pipe(self):
        results = validate('<sec sec-type="materials|methods"><title>M</title><p>T</p></sec>')
        self.assertEqual([], problems(results))

    def test_combined_with_wrong_separator(self):
        results = problems(validate('<sec sec-type="materials, methods"><title>M</title><p>T</p></sec>'))
        self.assertEqual(["sec type combined format"], [r["title"] for r in results])
        self.assertEqual(RULES["combined_format_error_level"], results[0]["response"])
        self.assertEqual(
            'Separate the types with "|", without spaces: sec-type="materials|methods"',
            results[0]["advice"],
        )

    def test_non_combinable(self):
        results = problems(
            validate('<sec sec-type="data-availability|methods"><title>D</title><p>T</p></sec>')
        )
        self.assertEqual(["sec type non-combinable"], [r["title"] for r in results])
        self.assertEqual(
            'Line 3: In <sec sec-type="data-availability|methods">, the type "data-availability" '
            "is combined with other types, but it must be used alone",
            results[0]["message"],
        )

    def test_transcript_without_id(self):
        results = problems(validate('<sec sec-type="transcript"><title>T</title><p>T</p></sec>'))
        self.assertEqual(["transcript id"], [r["title"] for r in results])
        self.assertEqual(RULES["transcript_id_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: <sec sec-type="transcript"> is a transcript and does not have the attribute '
            "@id, which allows <xref> to refer to it",
            results[0]["message"],
        )

    def test_transcript_with_id(self):
        results = validate('<sec sec-type="transcript" id="s1"><title>T</title><p>T</p></sec>')
        self.assertEqual([], problems(results))
        self.assertIn("transcript id", [r["title"] for r in results])


class SecContentTest(unittest.TestCase):
    """Seções comuns: ao menos um <p> ou uma subseção <sec> (#1497)."""

    def test_sec_without_p_or_subsection(self):
        results = problems(validate('<sec sec-type="results"><title>Results</title><fig id="f1"/></sec>'))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("sec content", result["title"])
        self.assertEqual(RULES["content_error_level"], result["response"])
        self.assertEqual(3, result["line"])
        self.assertEqual("/article/body/sec", result["xpath"])
        self.assertEqual(
            'Line 3: The section <sec sec-type="results"> has 0 paragraphs <p> and 0 subsections <sec>;'
            " expected at least one paragraph or one subsection",
            result["message"],
        )
        self.assertEqual(
            "Mark the section text with paragraphs <p>, or divide the section into subsections <sec>",
            result["advice"],
        )
        self.assertEqual("at least one paragraph <p> or one subsection <sec>", result["expected_value"])
        self.assertEqual("0 <p>, 0 <sec>", result["got_value"])

    def test_sec_with_only_list(self):
        results = problems(
            validate(
                "<sec><title>Highlights</title>"
                '<list list-type="bullet"><list-item><p>Item.</p></list-item></list></sec>'
            )
        )
        self.assertEqual(["sec content"], [r["title"] for r in results])

    def test_sec_with_paragraph(self):
        results = titled(validate("<sec><title>Intro</title><p>Text.</p></sec>"), "sec content")
        self.assertEqual(1, len(results))
        self.assertEqual("OK", results[0]["response"])
        self.assertEqual(
            "Line 3: Got 1 <p>, 0 <sec>, expected at least one paragraph <p> or one subsection <sec>",
            results[0]["message"],
        )
        self.assertIsNone(results[0]["advice"])

    def test_sec_with_subsections_only(self):
        results = validate(
            '<sec sec-type="methods"><title>Methodology</title>'
            "<sec><title>Methodology in Science</title><p>Text.</p></sec></sec>"
        )
        self.assertEqual([], problems(results))
        content = titled(results, "sec content")
        self.assertEqual(
            ["/article/body/sec", "/article/body/sec/sec"], [r["xpath"] for r in content]
        )
        self.assertEqual("0 <p>, 1 <sec>", content[0]["got_value"])

    def test_sec_with_only_supplementary_material_is_not_supplementary_section(self):
        # <supplementary-material> fora de sec-type="supplementary-material"
        # não substitui <p> nem <sec>
        results = validate(
            back=(
                "<sec><title>Appendix</title>"
                '<supplementary-material id="suppl1"><label>PDF</label></supplementary-material>'
                "</sec>"
            )
        )
        self.assertEqual(["sec content"], [r["title"] for r in problems(results)])
        self.assertEqual([], titled(results, "supplementary material sec content"))


class SecSupplementaryMaterialContentTest(unittest.TestCase):
    """<sec sec-type="supplementary-material">: um item para cada material (#1497)."""

    def test_section_with_item_and_without_p(self):
        results = validate(
            back=(
                '<sec sec-type="supplementary-material"><title>Supplementary Materials</title>'
                '<supplementary-material id="suppl1"><label>PDF File</label></supplementary-material>'
                "</sec>"
            )
        )
        self.assertEqual([], problems(results))
        content = titled(results, "supplementary material sec content")
        self.assertEqual(1, len(content))
        self.assertEqual(
            "Line 4: Got 1 <supplementary-material>, expected one <supplementary-material> for each supplementary item",
            content[0]["message"],
        )
        self.assertEqual([], titled(results, "sec content"))

    def test_item_inside_paragraph_is_counted(self):
        results = validate(
            back=(
                '<sec sec-type="supplementary-material"><title>Supplementary Material</title>'
                "<p>Supplementary material accompanies this paper.</p>"
                '<p><supplementary-material id="suppl1"><label>Figure S1</label></supplementary-material></p>'
                "</sec>"
            )
        )
        self.assertEqual([], problems(results))
        content = titled(results, "supplementary material sec content")
        self.assertEqual("1 <supplementary-material>", content[0]["got_value"])

    def test_section_with_only_paragraph(self):
        results = problems(
            validate(
                back=(
                    '<sec sec-type="supplementary-material"><title>Supplementary Material</title>'
                    "<p>Available at https://www.scielo.br/.</p></sec>"
                )
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("supplementary material sec content", result["title"])
        self.assertEqual(RULES["content_error_level"], result["response"])
        self.assertEqual(4, result["line"])
        self.assertEqual("/article/back/sec", result["xpath"])
        self.assertEqual(
            'Line 4: The supplementary material section <sec sec-type="supplementary-material"> has 0'
            " <supplementary-material>; expected one for each supplementary item",
            result["message"],
        )
        self.assertEqual(
            "Mark each supplementary item with <supplementary-material> inside this section",
            result["advice"],
        )
        self.assertEqual("one <supplementary-material> for each supplementary item", result["expected_value"])
        self.assertEqual("0 <supplementary-material>", result["got_value"])

    def test_section_with_title_only(self):
        results = problems(
            validate(back='<sec sec-type="supplementary-material"><title>Supplementary Materials</title></sec>')
        )
        self.assertEqual(["supplementary material sec content"], [r["title"] for r in results])
        self.assertEqual(4, results[0]["line"])
        self.assertEqual(
            'Line 4: The supplementary material section <sec sec-type="supplementary-material"> has 0'
            " <supplementary-material>; expected one for each supplementary item",
            results[0]["message"],
        )
        self.assertEqual(
            "Mark each supplementary item with <supplementary-material> inside this section",
            results[0]["advice"],
        )

    def test_review_1583_examples(self):
        # casos da revisão do #1583: seção de material suplementar só com <p>,
        # só com título, e seção comum só com título
        xml = (
            '<article article-type="research-article" xml:lang="pt">\n'
            "<body>\n"
            "<sec><title>Resultados</title></sec>\n"
            "</body>\n"
            "<back>\n"
            '<sec sec-type="supplementary-material">\n'
            "  <title>Material suplementar</title>\n"
            "  <p>Ver apêndice.</p>\n"
            "</sec>\n"
            '<sec sec-type="supplementary-material"><title>Material suplementar</title></sec>\n'
            "</back>\n"
            "</article>"
        )
        results = problems(XMLSecValidation(etree.fromstring(xml), RULES).validate())
        self.assertEqual(
            [
                ("sec content", RULES["content_error_level"], 3, "/article/body/sec"),
                ("supplementary material sec content", RULES["content_error_level"], 6, "/article/back/sec[1]"),
                ("supplementary material sec content", RULES["content_error_level"], 10, "/article/back/sec[2]"),
            ],
            [(r["title"], r["response"], r["line"], r["xpath"]) for r in results],
        )
        self.assertEqual(
            [
                (
                    "Line 3: The section <sec> has 0 paragraphs <p> and 0 subsections <sec>;"
                    " expected at least one paragraph or one subsection",
                    "Mark the section text with paragraphs <p>, or divide the section into subsections <sec>",
                ),
                (
                    'Line 6: The supplementary material section <sec sec-type="supplementary-material"> has 0'
                    " <supplementary-material>; expected one for each supplementary item",
                    "Mark each supplementary item with <supplementary-material> inside this section",
                ),
                (
                    'Line 10: The supplementary material section <sec sec-type="supplementary-material"> has 0'
                    " <supplementary-material>; expected one for each supplementary item",
                    "Mark each supplementary item with <supplementary-material> inside this section",
                ),
            ],
            [(r["message"], r["advice"]) for r in results],
        )


class SecInSubArticlesTest(unittest.TestCase):
    def test_context_and_nested_sub_article_counted_once(self):
        results = problems(
            validate(
                "<sec><title>Intro</title><p>Text.</p></sec>",
                sub_articles=(
                    '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
                    "<body><sec><title>Report</title><p>Text.</p></sec></body>\n"
                    '<sub-article article-type="translation" id="s2" xml:lang="pt">'
                    "<body><sec><p>Texto.</p></sec></body>"
                    "</sub-article></sub-article>"
                ),
            )
        )
        self.assertEqual(1, len(problems(results)))
        result = results[0]
        self.assertEqual("s2", result["parent_id"])
        self.assertEqual("sub-article", result["parent"])
        self.assertEqual("pt", result["parent_lang"])
        self.assertEqual("/article/sub-article/sub-article/body/sec", result["xpath"])
        self.assertEqual(6, result["line"])


class ValidateSecsTest(unittest.TestCase):
    def test_data_availability_presence_is_not_validated_here(self):
        # validada por article_data_availability.py
        xml = etree.fromstring(
            '<article article-type="research-article"><body>'
            '<sec sec-type="methods"><title>Methods</title><p>Text.</p></sec>'
            "</body></article>"
        )
        results = list(validate_secs(xml, all_rules()))
        self.assertEqual([], problems(results))
        self.assertNotIn("data availability section", [r["title"] for r in results])

    def test_rules_received_are_not_changed(self):
        rules = {"title_error_level": "WARNING"}
        validator = XMLSecValidation(etree.fromstring("<article/>"), rules)
        self.assertEqual({"title_error_level": "WARNING"}, rules)
        self.assertEqual("WARNING", validator.params["title_error_level"])


if __name__ == "__main__":
    unittest.main()
