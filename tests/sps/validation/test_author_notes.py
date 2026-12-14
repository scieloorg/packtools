import unittest

from lxml import etree

from packtools.sps.validation.author_notes import XMLAuthorNotesValidation
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("author_notes")


def validate(author_notes, sub_articles="", rules=None, dtd="1.3"):
    xml = (
        f'<article article-type="research-article" dtd-version="{dtd}" xml:lang="en">\n'
        "<front><article-meta>\n"
        f"{author_notes}\n"
        "</article-meta></front>\n"
        f"{sub_articles}"
        "</article>"
    )
    return list(XMLAuthorNotesValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


class AuthorNotesFnTest(unittest.TestCase):
    def test_valid_fn(self):
        results = validate(
            '<author-notes><fn fn-type="equal"><label>*</label><p>Equal contribution.</p></fn></author-notes>'
        )
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["@fn-type attribute presence", "fn-type value", "label"],
            [r["title"] for r in results],
        )

    def test_missing_fn_type(self):
        results = problems(
            validate("<author-notes><fn><label>*</label><p>Note.</p></fn></author-notes>")
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["fn_type_presence_error_level"], results[0]["response"])
        self.assertEqual("/article/front/article-meta/author-notes/fn", results[0]["xpath"])
        self.assertEqual(
            "Line 3: <fn> is inside <author-notes> and does not have the attribute @fn-type, "
            "which identifies the type of the note",
            results[0]["message"],
        )
        self.assertEqual(
            'Add the attribute @fn-type to <fn>. Example: <fn fn-type="other">',
            results[0]["advice"],
        )

    def test_fn_type_not_allowed_in_author_notes(self):
        results = problems(
            validate(
                '<author-notes><fn fn-type="supported-by"><label>*</label><p>N</p></fn></author-notes>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("fn-type value", results[0]["title"])
        self.assertEqual(
            'Replace "supported-by" with one of the allowed values: abbr, coi-statement, '
            "conflict, deceased, edited-by, equal, on-leave, other, participating-researchers, "
            "present-address, presented-by, previously-at, study-group-members",
            results[0]["advice"],
        )

    def test_allowed_values_come_from_rules(self):
        results = validate(
            '<author-notes><fn fn-type="supported-by"><label>*</label><p>N</p></fn></author-notes>',
            rules={"fn_type_expected_values": ["supported-by"]},
        )
        self.assertEqual([], problems(results))

    def test_fn_type_corresp(self):
        results = problems(
            validate('<author-notes><fn fn-type="corresp"><label>*</label><p>a@b.org</p></fn></author-notes>')
        )
        # um só resultado: "corresp" não é aceito e não é informado duas vezes
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("unexpected corresp", result["title"])
        self.assertEqual(RULES["corresp_fn_type_error_level"], result["response"])
        self.assertEqual(
            'Line 3: <fn fn-type="corresp"> identifies the corresponding author with a note, '
            "but this information is identified with <corresp>",
            result["message"],
        )
        self.assertEqual(
            'Replace <fn fn-type="corresp"> with <corresp> inside <author-notes>. Example: '
            '<corresp id="c1"><label>*</label>Correspondence: <email>name@example.org</email></corresp>',
            result["advice"],
        )

    def test_deprecated_fn_types(self):
        for fn_type, level_key in (("current-aff", "current-aff_error_level"), ("con", "con_error_level")):
            with self.subTest(fn_type=fn_type):
                results = problems(
                    validate(
                        f'<author-notes><fn fn-type="{fn_type}"><label>*</label><p>N</p></fn></author-notes>',
                    )
                )
                self.assertEqual(1, len(results))
                self.assertEqual(f"unexpected {fn_type}", results[0]["title"])
                self.assertEqual(RULES[level_key], results[0]["response"])
                self.assertEqual(
                    f'Line 3: <fn fn-type="{fn_type}"> uses fn-type="{fn_type}", which is no longer used',
                    results[0]["message"],
                )

    def test_conflict_in_author_notes_follows_dtd_version(self):
        fn = '<author-notes><fn fn-type="conflict"><label>*</label><p>None</p></fn></author-notes>'
        results = problems(validate(fn))
        self.assertEqual(["conflict of interest declaration"], [r["title"] for r in results])
        self.assertEqual([], problems(validate(fn, dtd="1.1")))

    def test_bold_used_as_label(self):
        results = problems(
            validate('<author-notes><fn fn-type="equal"><bold>*</bold><p>N</p></fn></author-notes>')
        )
        self.assertEqual(["unexpected bold element"], [r["title"] for r in results])
        self.assertEqual(
            "/article/front/article-meta/author-notes/fn/bold", results[0]["xpath"]
        )


class CorrespTest(unittest.TestCase):
    def test_corresp_without_label_is_valid(self):
        results = validate(
            '<author-notes><corresp id="c1">Correspondence: <email>a@b.org</email></corresp></author-notes>'
        )
        self.assertEqual([], results)

    def test_every_corresp_is_validated(self):
        results = problems(
            validate(
                "<author-notes>"
                '<corresp id="c1"><label>*</label>a@b.org</corresp>\n'
                '<corresp id="c2"><bold>Correspondence:</bold> c@d.org</corresp>'
                "</author-notes>"
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("unexpected bold element", result["title"])
        self.assertEqual("corresp", result["item"])
        self.assertEqual(RULES["corresp_bold_error_level"], result["response"])
        self.assertEqual(4, result["line"])
        self.assertEqual("/article/front/article-meta/author-notes/corresp[2]/bold", result["xpath"])
        self.assertEqual(
            "/article/front/article-meta/author-notes/corresp[2]", result["related"][0]["xpath"]
        )
        self.assertEqual(
            'Line 4: <corresp id="c2"> uses <bold> to identify its label, but note labels '
            "are identified with <label>",
            result["message"],
        )
        self.assertEqual(
            'If <bold> marks the label of <corresp>, such as "Corresponding author:", replace '
            "<corresp><bold> with <corresp><label>. SPS 1.10 does not allow <bold> to "
            "identify note labels",
            result["advice"],
        )

    def test_bold_with_label_is_highlight(self):
        results = validate(
            '<author-notes><corresp id="c1"><label>*</label><bold>Ana</bold> a@b.org</corresp></author-notes>'
        )
        self.assertEqual([], results)

    def test_empty_label_does_not_count_as_label(self):
        # revisão do #1581: <label/> vazio não torna o <bold> mero destaque
        results = problems(
            validate(
                '<author-notes>\n<corresp id="c1">\n<label/>\n'
                "<bold>Corresponding author:</bold>\n"
                "<email>autor@example.org</email>\n</corresp>\n</author-notes>"
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("unexpected bold element", result["title"])
        self.assertEqual(RULES["corresp_bold_error_level"], result["response"])
        self.assertEqual(6, result["line"])
        self.assertEqual("/article/front/article-meta/author-notes/corresp/bold", result["xpath"])
        self.assertEqual(
            'Line 6: <corresp id="c1"> uses <bold> to identify its label, but note labels '
            "are identified with <label>",
            result["message"],
        )
        self.assertEqual(
            'If <bold> marks the label of <corresp>, such as "Corresponding author:", replace '
            "<corresp><bold> with <corresp><label>. SPS 1.10 does not allow <bold> to "
            "identify note labels",
            result["advice"],
        )

    def test_only_first_bold_is_the_label(self):
        # revisão do #1581: 1519-0501-pboci-26-e230204.xml, linha 129
        results = problems(
            validate(
                '<author-notes>\n<corresp id="c1">\n'
                "<bold>Corresponding author:</bold> Nome do autor\n"
                "<bold>E-mail:</bold><email>autor@example.org</email>\n"
                "</corresp>\n</author-notes>"
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["corresp_bold_error_level"], result["response"])
        self.assertEqual(5, result["line"])
        self.assertEqual(
            "/article/front/article-meta/author-notes/corresp/bold[1]", result["xpath"]
        )
        self.assertEqual(
            'Line 5: <corresp id="c1"> uses <bold> to identify its label, but note labels '
            "are identified with <label>",
            result["message"],
        )

    def test_bold_in_the_middle_of_the_text_is_kept(self):
        # planilha nº 311: só o <bold> que abre a nota faz o papel de rótulo
        results = validate(
            '<author-notes><corresp id="c1">Correspondence: <bold>Ana Silva</bold> a@b.org</corresp></author-notes>'
        )
        self.assertEqual([], problems(results))

    def test_bold_after_another_element_is_kept(self):
        results = validate(
            '<author-notes><corresp id="c1"><email>a@b.org</email> <bold>Ana Silva</bold></corresp></author-notes>'
        )
        self.assertEqual([], problems(results))

    def test_second_bold_is_not_reported_after_label(self):
        results = validate(
            '<author-notes><corresp id="c1"><label>Corresponding author:</label> Nome '
            "<bold>E-mail:</bold><email>autor@example.org</email></corresp></author-notes>"
        )
        self.assertEqual([], results)

    def test_title_in_corresp(self):
        results = problems(
            validate('<author-notes><corresp id="c1"><title>Correspondence</title>a@b.org</corresp></author-notes>')
        )
        self.assertEqual(1, len(results))
        self.assertEqual("unexpected title element", results[0]["title"])
        self.assertEqual(
            "Replace <title> with <label>, keeping the text of the label: "
            "<label>Correspondence</label>",
            results[0]["advice"],
        )


class AuthorNotesOccurrenceTest(unittest.TestCase):
    def test_more_than_one_author_notes(self):
        results = problems(
            validate(
                '<author-notes><corresp id="c1">a@b.org</corresp></author-notes>\n'
                '<author-notes><corresp id="c2">c@d.org</corresp></author-notes>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("author-notes uniqueness", results[0]["title"])
        self.assertEqual(RULES["author_notes_occurrence_error_level"], results[0]["response"])
        self.assertEqual("/article/front/article-meta/author-notes[2]", results[0]["xpath"])
        self.assertEqual(4, results[0]["line"])
        self.assertEqual(
            "Keep only one <author-notes> in "
            '<article article-type="research-article" dtd-version="1.3" xml:lang="en"> '
            "(lines 3, 4): join the contents or remove the extra ones",
            results[0]["advice"],
        )

    def test_sub_articles_are_counted_separately(self):
        sub_fn = '<author-notes><fn fn-type="equal"><p>N</p></fn></author-notes>'
        results = validate(
            '<author-notes><fn fn-type="equal"><label>*</label><p>N</p></fn></author-notes>',
            sub_articles=(
                '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
                f"<front-stub>{sub_fn}</front-stub>\n"
                '<sub-article article-type="translation" id="s2" xml:lang="pt">'
                f"<front-stub>{sub_fn}</front-stub>"
                "</sub-article></sub-article>"
            ),
        )
        self.assertNotIn("author-notes uniqueness", [r["title"] for r in results])
        missing_label = problems(results)
        self.assertEqual(["s1", "s2"], [r["parent_id"] for r in missing_label])
        self.assertEqual(
            "/article/sub-article/sub-article/front-stub/author-notes/fn",
            missing_label[1]["xpath"],
        )
        self.assertEqual("pt", missing_label[1]["parent_lang"])


if __name__ == "__main__":
    unittest.main()
