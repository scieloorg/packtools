import unittest

from lxml import etree

from packtools.sps.validation.fn import DEFAULT_RULES, XMLFnGroupValidation, dtd_version
from packtools.sps.validation.xml_validations import (
    validate_fns,
    validate_open_science_actions,
)
from tests.sps.validation.rules_for_tests import all_rules, rules as rules_for

RULES = rules_for("fn")


def article(back="", front="", sub_articles="", dtd="1.3", article_type="research-article"):
    return etree.fromstring(
        f'<article article-type="{article_type}" dtd-version="{dtd}" xml:lang="en">\n'
        f"<front><article-meta>{front}</article-meta></front>\n"
        f"<back>{back}</back>\n"
        f"{sub_articles}"
        "</article>"
    )


def validate(back="", rules=None, **kwargs):
    return list(XMLFnGroupValidation(article(back, **kwargs), {**RULES, **(rules or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


class FnTest(unittest.TestCase):
    def test_valid_fn(self):
        results = validate(
            '<fn-group><fn id="fn1" fn-type="other"><label>1</label><p>Note.</p></fn></fn-group>'
        )
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["@fn-type attribute presence in fn-group", "fn-type value", "label"],
            [r["title"] for r in results],
        )

    def test_missing_fn_type(self):
        results = problems(
            validate('<fn-group><fn id="fn1"><label>1</label><p>Note.</p></fn></fn-group>')
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["fn_type_error_level"], result["response"])
        self.assertEqual("/article/back/fn-group/fn", result["xpath"])
        self.assertEqual(3, result["line"])
        self.assertEqual(
            'Line 3: <fn id="fn1"> is inside <fn-group> and does not have the attribute '
            "@fn-type, which identifies the type of the note",
            result["message"],
        )
        self.assertEqual(
            'Add the attribute @fn-type to <fn id="fn1">. Example: <fn fn-type="other">',
            result["advice"],
        )

    def test_invalid_fn_type(self):
        results = problems(
            validate(
                '<fn-group><fn fn-type="data availability"><label>1</label><p>N</p></fn></fn-group>',
                rules={"fn_type_expected_values": ["other", "data-availability"]},
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("fn-type value", results[0]["title"])
        self.assertEqual(RULES["fn_type_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: In <fn fn-type="data availability">, the value "data availability" '
            "of @fn-type is not allowed",
            results[0]["message"],
        )
        self.assertEqual(
            'Replace "data availability" with one of the allowed values: other, data-availability',
            results[0]["advice"],
        )

    def test_fn_type_data_availability_is_valid_with_default_rules(self):
        results = validate(
            '<fn-group><fn fn-type="data-availability" specific-use="data-available" id="fn1">'
            "<label>Data Availability Statement</label><p>Data.</p></fn></fn-group>"
        )
        self.assertEqual([], problems(results))

    def test_missing_label(self):
        results = problems(validate('<fn-group><fn fn-type="other"><p>Note.</p></fn></fn-group>'))
        self.assertEqual(1, len(results))
        self.assertEqual("label", results[0]["title"])
        self.assertEqual(RULES["fn_label_error_level"], results[0]["response"])
        self.assertEqual('Line 3: <fn fn-type="other"> does not have <label>', results[0]["message"])
        self.assertEqual(
            'Add <label>1</label> inside <fn fn-type="other">', results[0]["advice"]
        )

    def test_empty_label(self):
        # revisão do #1581: 2317-6385-eins-24-eAO1882.xml, linha 1780
        results = problems(
            validate(
                '<fn-group>\n<fn id="fn1" fn-type="other">\n<label/>\n'
                "<p>Text of the note.</p>\n</fn>\n</fn-group>"
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("label", results[0]["title"])
        self.assertEqual(RULES["fn_label_error_level"], results[0]["response"])
        self.assertEqual(5, results[0]["line"])
        self.assertEqual("/article/back/fn-group/fn/label", results[0]["xpath"])
        self.assertEqual("Line 5: <label> is empty", results[0]["message"])
        self.assertEqual(
            "Write the content of <label>. Example: <label>1</label>", results[0]["advice"]
        )

    def test_title_used_as_label(self):
        results = problems(
            validate('<fn-group><fn fn-type="other"><title>Note</title><p>Text.</p></fn></fn-group>')
        )
        # o rótulo ausente não é informado à parte: a orientação já o resolve
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("unexpected title element", result["title"])
        self.assertEqual(RULES["fn_title_error_level"], result["response"])
        self.assertEqual("/article/back/fn-group/fn/title", result["xpath"])
        self.assertEqual("/article/back/fn-group/fn", result["related"][0]["xpath"])
        self.assertEqual(
            'Line 3: <fn fn-type="other"> uses <title> to identify its label, '
            "but note labels are identified with <label>",
            result["message"],
        )
        self.assertEqual(
            "Replace <title> with <label>, keeping the text of the label: <label>Note</label>",
            result["advice"],
        )

    def test_bold_used_as_label(self):
        results = problems(
            validate(
                '<fn-group><fn fn-type="other"><bold>*</bold><p>Text.</p></fn></fn-group>',
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("unexpected bold element", results[0]["title"])
        self.assertEqual(RULES["fn_bold_error_level"], results[0]["response"])

    def test_bold_in_the_middle_of_the_text_is_kept(self):
        # só o <bold> que abre a nota faz o papel de rótulo
        results = problems(
            validate('<fn-group><fn fn-type="other"><label>1</label>See <bold>Note</bold>.</fn></fn-group>')
        )
        self.assertEqual([], results)

    def test_bold_after_label_is_kept(self):
        results = problems(
            validate('<fn-group><fn fn-type="other"><label>1</label><bold>Note</bold> text.</fn></fn-group>')
        )
        self.assertEqual([], results)

    def test_bold_after_text_without_label(self):
        # o <bold> no meio do texto não é rótulo: falta o <label>
        results = problems(
            validate('<fn-group><fn fn-type="other">See <bold>Note</bold>.</fn></fn-group>')
        )
        self.assertEqual(["label"], [r["title"] for r in results])

    def test_bold_inside_p_is_not_a_label(self):
        results = validate(
            '<fn-group><fn fn-type="other"><label>1</label><p><bold>Note</bold></p></fn></fn-group>'
        )
        self.assertEqual([], problems(results))

    def test_table_footnotes_do_not_require_fn_type(self):
        tree = etree.fromstring(
            '<article dtd-version="1.3"><body><table-wrap id="t1"><table-wrap-foot>'
            '<fn-group><fn id="tf1"><label>a</label><p>Table note.</p></fn></fn-group>'
            "</table-wrap-foot></table-wrap></body>"
            '<back><fn-group><fn fn-type="other"><label>1</label><p>N</p></fn></fn-group></back>'
            "</article>"
        )
        results = list(XMLFnGroupValidation(tree, RULES).validate())
        self.assertEqual([], problems(results))
        # o <fn-group> da tabela não conta como segundo <fn-group>
        self.assertNotIn("fn-group uniqueness", [r["title"] for r in results])


class ConflictTest(unittest.TestCase):
    def fn(self, fn_type, dtd):
        return validate(
            f'<fn-group><fn fn-type="{fn_type}"><label>1</label><p>N</p></fn></fn-group>',
            dtd=dtd,
        )

    def conflict(self, results):
        return [r for r in results if r["title"] == "conflict of interest declaration"]

    def test_coi_statement_from_1_3(self):
        results = self.conflict(self.fn("coi-statement", "1.3"))
        self.assertEqual("OK", results[0]["response"])

    def test_conflict_from_1_3(self):
        results = self.conflict(self.fn("conflict", "1.3"))
        self.assertEqual(RULES["conflict_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: <fn fn-type="conflict"> uses fn-type="conflict", but in documents with '
            'dtd-version="1.3" the conflict of interest statement is identified with '
            'fn-type="coi-statement"',
            results[0]["message"],
        )
        self.assertEqual(
            'Replace fn-type="conflict" with fn-type="coi-statement". Use fn-type="conflict" '
            'when dtd-version is lower than 1.3 and fn-type="coi-statement" from 1.3 on',
            results[0]["advice"],
        )

    def test_coi_statement_before_1_3_with_draft_version(self):
        results = self.conflict(self.fn("coi-statement", "1.1d3"))
        self.assertEqual(RULES["conflict_error_level"], results[0]["response"])
        self.assertIn('fn-type="conflict"', results[0]["message"])

    def test_without_dtd_version(self):
        tree = etree.fromstring(
            '<article><back><fn-group><fn fn-type="conflict"><label>1</label><p>N</p></fn>'
            "</fn-group></back></article>"
        )
        results = list(XMLFnGroupValidation(tree, RULES).validate())
        self.assertEqual([], self.conflict(results))

    def test_dtd_version(self):
        for value, expected in (("1.3", (1, 3)), ("1.1d3", (1, 1)), ("1.10", (1, 10)), ("x", None)):
            with self.subTest(value=value):
                self.assertEqual(expected, dtd_version(etree.fromstring(f'<article dtd-version="{value}"/>')))


class FnGroupOccurrenceTest(unittest.TestCase):
    def test_more_than_one_fn_group(self):
        results = problems(
            validate(
                '<fn-group><fn fn-type="other"><label>1</label><p>N</p></fn></fn-group>\n'
                '<fn-group><fn fn-type="other"><label>2</label><p>N</p></fn></fn-group>'
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("fn-group uniqueness", result["title"])
        self.assertEqual(RULES["fn_group_occurrence_error_level"], result["response"])
        self.assertEqual("/article/back/fn-group[2]", result["xpath"])
        self.assertEqual(4, result["line"])
        self.assertEqual("/article/back/fn-group[1]", result["related"][0]["xpath"])
        self.assertEqual(
            'Line 4: <article article-type="research-article" dtd-version="1.3" xml:lang="en"> '
            "has 2 <fn-group>, but only one is allowed",
            result["message"],
        )

    def test_fn_group_of_nested_sub_article_is_counted_once(self):
        fn_group = '<fn-group><fn fn-type="other"><label>1</label><p>N</p></fn></fn-group>'
        results = validate(
            fn_group,
            sub_articles=(
                '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
                f"<back>{fn_group}</back>"
                '<sub-article article-type="translation" id="s2" xml:lang="pt">'
                f'<back><fn-group><fn fn-type="other"><p>N</p></fn></fn-group></back>'
                "</sub-article></sub-article>"
            ),
        )
        self.assertNotIn("fn-group uniqueness", [r["title"] for r in results])
        self.assertEqual(
            [None, "s1", "s2"],
            [r["parent_id"] for r in results if r["title"] == "fn-type value"],
        )
        missing_label = problems(results)
        self.assertEqual(1, len(missing_label))
        self.assertEqual("s2", missing_label[0]["parent_id"])
        self.assertEqual("sub-article", missing_label[0]["parent"])
        self.assertEqual("pt", missing_label[0]["parent_lang"])
        self.assertEqual(
            "/article/sub-article/sub-article/back/fn-group/fn", missing_label[0]["xpath"]
        )


class EditedByTest(unittest.TestCase):
    def _validate(self, xml, rules=None):
        validator = XMLFnGroupValidation(etree.fromstring(xml), {**RULES, **(rules or {})})
        return list(validator.validate_edited_by())

    def test_required_article_types_without_edited_by(self):
        for article_type in RULES["edited_by_required_article_types"]:
            with self.subTest(article_type=article_type):
                results = self._validate(
                    f'<article article-type="{article_type}">\n<front><article-meta>\n'
                    '<author-notes><fn fn-type="coi-statement"><p>None</p></fn></author-notes>'
                    "</article-meta></front></article>"
                )
                self.assertEqual(1, len(results))
                result = results[0]
                self.assertEqual(RULES["edited_by_error_level"], result["response"])
                self.assertIsNone(result["got_value"])
                self.assertEqual("/article/front/article-meta/author-notes", result["xpath"])
                self.assertEqual(
                    "Line 3: <author-notes> does not have <fn fn-type=\"edited-by\">, which "
                    "identifies the editor responsible for the peer review and is required for "
                    f"documents of type {article_type}",
                    result["message"],
                )
                self.assertEqual(
                    "Add the editor responsible for the peer review to <author-notes> in "
                    '<article-meta>. Example: <author-notes><fn fn-type="edited-by">'
                    "<label>Editor:</label><p>Name of the editor</p></fn></author-notes>",
                    result["advice"],
                )

    def test_required_article_type_with_edited_by(self):
        results = self._validate(
            '<article article-type="research-article"><front><article-meta><author-notes>'
            '<fn fn-type="edited-by"><label>Editor:</label><p>Ana Silva</p></fn>'
            "</author-notes></article-meta></front></article>"
        )
        self.assertEqual(1, len(results))
        self.assertEqual("OK", results[0]["response"])
        self.assertEqual("/article/front/article-meta/author-notes/fn", results[0]["xpath"])

    def test_optional_article_types_have_no_result(self):
        for article_type in ("editorial", "letter", "correction", "reviewer-report"):
            with self.subTest(article_type=article_type):
                self.assertEqual([], self._validate(f'<article article-type="{article_type}"/>'))

    def test_edited_by_outside_author_notes_is_not_accepted(self):
        results = self._validate(
            '<article article-type="research-article"><back><fn-group>'
            '<fn fn-type="edited-by"><p>Ana Silva</p></fn></fn-group></back></article>'
        )
        self.assertEqual(RULES["edited_by_error_level"], results[0]["response"])
        self.assertEqual("/article", results[0]["xpath"])

    def test_edited_by_only_in_sub_article_is_not_accepted(self):
        results = self._validate(
            '<article article-type="research-article"><front><article-meta/></front>'
            '<sub-article article-type="translation" xml:lang="pt"><front-stub>'
            '<author-notes><fn fn-type="edited-by"><p>Ana Silva</p></fn></author-notes>'
            "</front-stub></sub-article></article>"
        )
        self.assertEqual(RULES["edited_by_error_level"], results[0]["response"])
        self.assertEqual("/article/front/article-meta", results[0]["xpath"])

    def test_default_rules_report_edited_by_once_in_open_science(self):
        params = all_rules()
        xml_tree = etree.fromstring('<article article-type="case-report"/>')
        open_science = [
            item for item in validate_open_science_actions(xml_tree, params)
            if item["title"] == "edited-by"
        ]
        fns = [item for item in validate_fns(xml_tree, params) if item["title"] == "edited-by"]
        self.assertEqual(1, len(open_science))
        self.assertEqual(params["fn_rules"]["edited_by_error_level"], open_science[0]["response"])
        self.assertEqual([], fns)


class RulesTest(unittest.TestCase):
    def test_rules_received_are_not_changed(self):
        rules = {"fn_type_error_level": "ERROR"}
        validator = XMLFnGroupValidation(article(), rules)
        self.assertEqual({"fn_type_error_level": "ERROR"}, rules)
        self.assertEqual("ERROR", validator.rules["fn_type_error_level"])
        # o que não foi informado vem de DEFAULT_RULES
        self.assertEqual(DEFAULT_RULES["fn_label_error_level"], validator.rules["fn_label_error_level"])


if __name__ == "__main__":
    unittest.main()
