import unittest
from contextvars import Context

from lxml import etree

from packtools.sps import i18n
from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result


XML = """<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">
<body>
<fig fig-type="photo"><label>Fig 1</label></fig>
<p><xref ref-type="fig" rid="f9">1</xref></p>
<fig id="f1"><graphic xlink:href="a.jpg"/></fig>
<fig id="f1" fig-type="chart"/>
</body>
<back><fn-group/><fn-group/></back>
</article>
"""

RESULT_KEYS = {
    "title", "parent", "parent_id", "parent_article_type", "parent_lang",
    "item", "sub_item", "validation_type", "response", "expected_value",
    "got_value", "message", "msg_text", "msg_params", "advice", "adv_text",
    "adv_params", "data", "xpath", "line", "xml", "related",
}


def render(text, params):
    return text.format(**params)


class BaseTest(unittest.TestCase):
    def setUp(self):
        self.root = etree.fromstring(XML)
        self.figs = self.root.findall(".//fig")

    def assertMessages(self, response, message, advice):
        self.assertEqual(message, response["message"])
        self.assertEqual(advice, response["advice"])
        # o modelo traduzido, formatado, reproduz as mensagens
        self.assertEqual(message, render(response["msg_text"], response["msg_params"]))
        self.assertEqual(advice, render(response["adv_text"], response["adv_params"]))


class ResultTest(BaseTest):
    def test_keys(self):
        response = checks.required_attribute(self.figs[0], "id", "CRITICAL")
        self.assertEqual(RESULT_KEYS, set(response))

    def test_location_and_context(self):
        response = checks.required_attribute(self.figs[0], "id", "CRITICAL")
        self.assertEqual("/article/body/fig[1]", response["xpath"])
        self.assertEqual(3, response["line"])
        self.assertEqual('<fig fig-type="photo">', response["xml"])
        self.assertEqual("article", response["parent"])
        self.assertEqual("research-article", response["parent_article_type"])
        self.assertEqual("pt", response["parent_lang"])

    def test_valid_result_has_no_advice(self):
        response = checks.required_attribute(self.figs[1], "id", "CRITICAL")
        self.assertEqual("OK", response["response"])
        self.assertEqual("Line 5: Got f1, expected @id", response["message"])
        self.assertIsNone(response["advice"])
        self.assertIsNone(response["adv_text"])
        self.assertIsNone(response["adv_params"])

    def test_custom_messages(self):
        response = result(
            self.figs[0],
            title="t",
            item="fig",
            validation_type="exist",
            is_valid=False,
            error_level="ERROR",
            problem=N_("{element} has a problem with {thing}"),
            advice=N_("Fix {thing}"),
            params={"thing": "x"},
        )
        self.assertMessages(
            response,
            'Line 3: <fig fig-type="photo"> has a problem with x',
            "Fix x",
        )

    def test_translated_messages(self):
        def run():
            i18n.set_locale("pt_BR")
            return checks.required_attribute(
                self.figs[0], "id", "CRITICAL", example='<fig id="f1">'
            )

        response = Context().run(run)
        self.assertEqual(
            'Linha 3: <fig fig-type="photo"> não tem o atributo @id',
            render(response["msg_text"], response["msg_params"]),
        )
        self.assertEqual(
            'Acrescente o atributo @id em <fig fig-type="photo">. Exemplo: <fig id="f1">',
            render(response["adv_text"], response["adv_params"]),
        )
        # message e advice ficam sempre em inglês
        self.assertTrue(response["message"].startswith("Line 3:"))


class PresenceTest(BaseTest):
    def test_required_attribute(self):
        response = checks.required_attribute(
            self.figs[0], "id", "CRITICAL", example='<fig id="f1">'
        )
        self.assertEqual("CRITICAL", response["response"])
        self.assertMessages(
            response,
            'Line 3: <fig fig-type="photo"> does not have the attribute @id',
            'Add the attribute @id to <fig fig-type="photo">. Example: <fig id="f1">',
        )

    def test_required_attribute_with_prefix(self):
        graphic = self.root.find(".//graphic")
        response = checks.required_attribute(graphic, "xlink:href", "CRITICAL")
        self.assertEqual("OK", response["response"])
        self.assertEqual("a.jpg", response["got_value"])

    def test_required_element_missing_points_to_container(self):
        response = checks.required_element(
            self.figs[0], "graphic", "CRITICAL",
            example='<graphic xlink:href="image.jpg"/>',
        )
        self.assertEqual("/article/body/fig[1]", response["xpath"])
        self.assertMessages(
            response,
            'Line 3: <fig fig-type="photo"> does not have <graphic>',
            'Add <graphic xlink:href="image.jpg"/> inside <fig fig-type="photo">',
        )

    def test_required_element_found_points_to_child(self):
        response = checks.required_element(self.figs[1], "graphic", "CRITICAL")
        self.assertEqual("OK", response["response"])
        self.assertEqual("/article/body/fig[2]/graphic", response["xpath"])


class ValueTest(BaseTest):
    def test_allowed_value(self):
        response = checks.allowed_value(
            self.figs[0], "fig-type", ["graphic", "chart"], "ERROR"
        )
        self.assertEqual("ERROR", response["response"])
        self.assertMessages(
            response,
            'Line 3: In <fig fig-type="photo">, the value "photo" of @fig-type is not allowed',
            'Replace "photo" with one of the allowed values: graphic, chart',
        )

    def test_allowed_value_ok(self):
        response = checks.allowed_value(
            self.figs[2], "fig-type", ["graphic", "chart"], "ERROR"
        )
        self.assertEqual("OK", response["response"])

    def test_allowed_value_absent_and_optional(self):
        self.assertIsNone(
            checks.allowed_value(self.figs[1], "fig-type", ["chart"], "ERROR", required=False)
        )

    def test_allowed_value_absent_and_required(self):
        response = checks.allowed_value(self.figs[1], "fig-type", ["chart"], "ERROR")
        self.assertEqual(
            'Line 5: <fig id="f1"> does not have the attribute @fig-type',
            response["message"],
        )

    def test_allowed_text(self):
        label = self.root.find(".//label")
        response = checks.allowed_value(label, None, ["Figure 1"], "ERROR")
        self.assertMessages(
            response,
            'Line 3: The content "Fig 1" of <label> is not allowed',
            'Replace "Fig 1" with one of the allowed values: Figure 1',
        )

    def test_valid_format(self):
        graphic = self.root.find(".//graphic")
        response = checks.valid_format(
            graphic, "xlink:href", lambda v: v.endswith(".png"), "ERROR",
            expected_format="name.png", example="image.png",
        )
        self.assertMessages(
            response,
            'Line 5: In <graphic xlink:href="a.jpg">, the value "a.jpg" of @xlink:href does not follow the format name.png',
            'Correct "a.jpg" following the format name.png. Example: image.png',
        )

    def test_valid_format_without_value(self):
        self.assertIsNone(
            checks.valid_format(
                self.figs[0], "id", bool, "ERROR", expected_format="x"
            )
        )


class RelationsTest(BaseTest):
    def test_unique(self):
        responses = list(
            checks.unique(self.figs, lambda n: n.get("id"), "ERROR", label="id")
        )
        self.assertEqual([5, 6], [r["line"] for r in responses])
        self.assertEqual([[6], [5]], [[x["line"] for x in r["related"]] for r in responses])
        self.assertMessages(
            responses[0],
            'Line 5: <fig id="f1"> uses the id "f1", which is also used in line(s) 6',
            'Each id must be used only once. Change "f1" so that it is different in each element',
        )

    def test_reference_exists(self):
        xref = self.root.find(".//xref")
        response = checks.reference_exists(xref, "f9", {"f1": self.figs[1]}, "ERROR")
        self.assertEqual([], response["related"])
        self.assertMessages(
            response,
            'Line 4: <xref ref-type="fig" rid="f9"> refers to "f9", but there is no element with id="f9"',
            'Check that "f9" is spelled exactly like the id of the referenced element. '
            'If that element is missing, add it with id="f9"',
        )

    def test_reference_exists_ok_points_to_target(self):
        xref = self.root.find(".//xref")
        response = checks.reference_exists(xref, "f1", {"f1": self.figs[1]}, "ERROR")
        self.assertEqual("OK", response["response"])
        self.assertEqual([5], [x["line"] for x in response["related"]])

    def test_at_most_one(self):
        back = self.root.find("back")
        responses = list(checks.at_most_one(back, "fn-group", "ERROR"))
        self.assertEqual(1, len(responses))
        self.assertEqual("/article/back/fn-group[2]", responses[0]["xpath"])
        self.assertMessages(
            responses[0],
            "Line 8: <back> has 2 <fn-group>, but only one is allowed",
            "Keep only one <fn-group> in <back> (lines 8, 8): join the contents or remove the extra ones",
        )

    def test_forbidden(self):
        responses = list(checks.forbidden(self.figs[0], "label", "ERROR"))
        self.assertMessages(
            responses[0],
            'Line 3: <label> is not allowed in <fig fig-type="photo">',
            'Remove <label> from <fig fig-type="photo">',
        )

    def test_overrides(self):
        response = checks.required_attribute(
            self.figs[0], "id", "CRITICAL",
            title="fig id",
            advice=N_("Identify {element} with {attribute}, e.g. {example}"),
            params={"example": '<fig id="f2">'},
        )
        self.assertEqual("fig id", response["title"])
        self.assertEqual(
            'Identify <fig fig-type="photo"> with @id, e.g. <fig id="f2">',
            response["advice"],
        )


class LineOfTheOriginalFileTest(unittest.TestCase):
    def test_line_counts_declaration_and_doctype(self):
        from packtools.sps.pid_provider.xml_sps_lib import get_xml_with_pre

        xml_with_pre = get_xml_with_pre(
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) Journal Publishing DTD v1.1 20151215//EN"\n'
            '  "https://jats.nlm.nih.gov/publishing/1.1/JATS-journalpublishing1.dtd">\n'
            "<article>\n"
            "<body>\n"
            '<fig fig-type="photo"/>\n'
            "</body>\n"
            "</article>"
        )
        fig = xml_with_pre.xmltree.find(".//fig")
        response = checks.required_attribute(fig, "id", "CRITICAL")
        self.assertEqual(6, response["line"])
        self.assertTrue(response["message"].startswith("Line 6: "))


if __name__ == "__main__":
    unittest.main()
