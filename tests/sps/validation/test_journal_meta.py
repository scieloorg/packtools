import unittest
from contextvars import Context

from lxml import etree

from packtools.sps import i18n
from packtools.sps.validation.journal_meta import XMLJournalMetaValidation
from packtools.sps.validation.xml_validations import validate_journal_meta
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("journal")

JOURNAL_META = """<journal-meta>
<journal-id journal-id-type="publisher-id">rsp</journal-id>
<journal-id journal-id-type="nlm-ta">Rev Saude Publica</journal-id>
<journal-title-group>
<journal-title>Revista de Saúde Pública</journal-title>
<abbrev-journal-title abbrev-type="publisher">Rev. Saúde Pública</abbrev-journal-title>
</journal-title-group>
<issn pub-type="ppub">0034-8910</issn>
<issn pub-type="epub">1518-8787</issn>
<publisher>
<publisher-name>Faculdade de Saúde Pública da Universidade de São Paulo</publisher-name>
</publisher>
</journal-meta>
"""

JOURNAL_DATA = {
    "journal_title": "Revista de Saúde Pública",
    "journal_acron": "rsp",
    "issn_epub": "1518-8787",
    "issn_ppub": "0034-8910",
    "abbrev_journal_title": "Rev. Saúde Pública",
    "publisher_name_list": ["Faculdade de Saúde Pública da Universidade de São Paulo"],
    "nlm_journal_title": "Rev Saude Publica",
}


def validate(journal_meta=JOURNAL_META, journal_data=None, rules=None, sub_articles=""):
    xml = (
        '<article article-type="research-article" xml:lang="en">\n'
        f"<front>\n{journal_meta}</front>\n{sub_articles}</article>"
    )
    return list(
        XMLJournalMetaValidation(
            etree.fromstring(xml), {**RULES, **(rules or {})}, journal_data
        ).validate()
    )


def problems(results):
    return [r for r in results if r["response"] != "OK"]


def by_title(results, title):
    return [r for r in results if r["title"] == title]


class JournalMetaTest(unittest.TestCase):
    def test_valid(self):
        results = validate(journal_data=JOURNAL_DATA)
        self.assertEqual([], problems(results))
        self.assertIn("publisher-name value", [r["title"] for r in results])
        self.assertEqual("article", results[0]["parent"])

    def test_without_journal_data_only_structure_is_validated(self):
        titles = [r["title"] for r in validate()]
        self.assertNotIn("abbrev-journal-title value", titles)
        self.assertNotIn("publisher-name value", titles)
        self.assertNotIn("nlm-ta value", titles)
        self.assertNotIn("journal-title value", titles)
        self.assertNotIn("publisher-id value", titles)
        self.assertNotIn("ISSN value", titles)

    def test_missing_journal_meta(self):
        results = validate("")
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["journal_meta_error_level"], results[0]["response"])
        self.assertEqual("Line 2: <front> does not have <journal-meta>", results[0]["message"])
        self.assertEqual("/article/front", results[0]["xpath"])

    def test_more_than_one_journal_meta(self):
        results = validate(JOURNAL_META + "<journal-meta/>\n")
        result = by_title(results, "<journal-meta> occurrence")[0]
        self.assertEqual(RULES["journal_meta_error_level"], result["response"])
        self.assertEqual("/article/front/journal-meta[2]", result["xpath"])
        self.assertEqual([3], [r["line"] for r in result["related"]])

    def test_missing_children(self):
        results = validate("<journal-meta>\n<journal-title-group><journal-title> </journal-title></journal-title-group>\n</journal-meta>\n")
        self.assertEqual(
            [
                'Line 3: <journal-meta> does not have <journal-id journal-id-type="publisher-id">',
                "Line 3: <journal-meta> does not have <journal-title>",
                'Line 3: <journal-meta> does not have <abbrev-journal-title abbrev-type="publisher">',
                "Line 3: <journal-meta> does not have <issn>",
                "Line 3: <journal-meta> does not have <publisher-name>",
            ],
            [r["message"] for r in problems(results)],
        )
        self.assertEqual(
            [
                RULES["publisher_id_error_level"],
                RULES["journal_title_error_level"],
                RULES["abbrev_journal_title_presence_error_level"],
                RULES["issn_error_level"],
                RULES["publisher_name_presence_error_level"],
            ],
            [r["response"] for r in problems(results)],
        )
        self.assertEqual(
            '<issn pub-type="epub">1234-5678</issn> (electronic) or '
            '<issn pub-type="ppub">1234-5678</issn> (print)',
            problems(results)[3]["advice"][len("Add "):-len(" inside <journal-meta>")],
        )

    def test_missing_children_advice_uses_journal_data(self):
        results = validate("<journal-meta/>\n", journal_data=JOURNAL_DATA)
        advice = {r["title"]: r["advice"] for r in problems(results)}
        self.assertIn(
            '<abbrev-journal-title abbrev-type="publisher">Rev. Saúde Pública</abbrev-journal-title>',
            advice["abbrev-journal-title"],
        )
        self.assertIn(
            "<publisher-name>Faculdade de Saúde Pública da Universidade de São Paulo</publisher-name>",
            advice["publisher-name"],
        )
        # a ausência não é informada de novo pela comparação
        self.assertNotIn("abbrev-journal-title value", advice)
        self.assertNotIn("publisher-name value", advice)


class AttributesTest(unittest.TestCase):
    def test_journal_id_type(self):
        results = validate(
            JOURNAL_META.replace('journal-id-type="nlm-ta"', 'journal-id-type="nlm"')
        )
        result = problems(results)[0]
        self.assertEqual(RULES["journal_id_type_error_level"], result["response"])
        self.assertEqual(
            'Line 5: In <journal-id journal-id-type="nlm">, the value "nlm" of @journal-id-type is not allowed',
            result["message"],
        )
        self.assertEqual('Replace "nlm" with one of the allowed values: publisher-id, nlm-ta', result["advice"])

    def test_issn_pub_type(self):
        result = problems(validate(JOURNAL_META.replace('pub-type="ppub"', 'pub-type="print"')))[0]
        self.assertEqual(RULES["issn_pub_type_error_level"], result["response"])
        self.assertEqual(10, result["line"])
        self.assertEqual('Replace "print" with one of the allowed values: epub, ppub', result["advice"])

    def test_issn_without_pub_type(self):
        result = problems(validate(JOURNAL_META.replace(' pub-type="ppub"', "")))[0]
        self.assertEqual("Line 10: <issn> does not have the attribute @pub-type", result["message"])

    def test_issn_format(self):
        invalid = RULES["issn_format_error_level"]
        for value, expected in (
            ("0034-8910", "OK"), ("1234-567X", "OK"), ("1234-567x", invalid),
            ("12345678", invalid), ("1234-56789", invalid),
        ):
            with self.subTest(value=value):
                results = validate(JOURNAL_META.replace("0034-8910", value))
                result = by_title(results, "ISSN format")[0]
                self.assertEqual(expected, result["response"])
        result = by_title(validate(JOURNAL_META.replace("0034-8910", "12345678")), "ISSN format")[0]
        self.assertEqual(
            'Line 10: The content "12345678" of <issn pub-type="ppub"> does not follow the format NNNN-NNNC',
            result["message"],
        )
        self.assertIn("for example 1234-567X", result["advice"])

    def test_repeated_issn_pub_type(self):
        results = validate(JOURNAL_META.replace('pub-type="ppub"', 'pub-type="epub"'))
        repeated = by_title(results, "unique ISSN @pub-type")
        self.assertEqual(
            [RULES["issn_pub_type_uniqueness_error_level"]] * 2, [r["response"] for r in repeated]
        )
        self.assertEqual([10, 11], [r["line"] for r in repeated])
        self.assertEqual([11], [r["line"] for r in repeated[0]["related"]])
        self.assertTrue(repeated[0]["advice"].startswith('Keep only one <issn pub-type="epub">'))


class JournalDataTest(unittest.TestCase):
    def test_abbrev_journal_title_differs(self):
        data = {**JOURNAL_DATA, "abbrev_journal_title": "Rev Saude Publ"}
        result = problems(validate(journal_data=data))[0]
        self.assertEqual(RULES["abbrev_journal_title_error_level"], result["response"])
        self.assertEqual(
            'Line 8: <abbrev-journal-title abbrev-type="publisher"> has "Rev. Saúde Pública", '
            'but the journal is registered with "Rev Saude Publ"',
            result["message"],
        )
        self.assertEqual('Replace "Rev. Saúde Pública" with "Rev Saude Publ"', result["advice"])

    def test_empty_expected_values_are_ignored(self):
        data = {
            "abbrev_journal_title": None, "publisher_name_list": [], "nlm_journal_title": "",
            "journal_title": "", "journal_acron": None, "issn_epub": "", "issn_ppub": None,
        }
        results = validate(journal_data=data)
        self.assertEqual([], problems(results))
        titles = [r["title"] for r in results]
        for title in ("abbrev-journal-title value", "journal-title value", "publisher-id value", "ISSN value"):
            self.assertNotIn(title, titles)

    def test_nlm_ta_differs(self):
        data = {**JOURNAL_DATA, "nlm_journal_title": "Rev Saude"}
        result = problems(validate(journal_data=data))[0]
        self.assertEqual(5, result["line"])
        self.assertEqual("nlm-ta value", result["title"])

    def test_nlm_ta_missing(self):
        journal_meta = JOURNAL_META.replace(
            '<journal-id journal-id-type="nlm-ta">Rev Saude Publica</journal-id>\n', ""
        )
        result = problems(validate(journal_meta, journal_data=JOURNAL_DATA))[0]
        self.assertEqual(
            'Line 3: <journal-meta> does not have <journal-id journal-id-type="nlm-ta">, '
            'but the journal is registered with the NLM title "Rev Saude Publica"',
            result["message"],
        )
        self.assertEqual(
            'Add <journal-id journal-id-type="nlm-ta">Rev Saude Publica</journal-id> inside <journal-meta>',
            result["advice"],
        )

    def test_publishers_in_any_order(self):
        journal_meta = JOURNAL_META.replace(
            "<publisher-name>Faculdade",
            "<publisher-name>Editora B</publisher-name>\n<publisher-name>Faculdade",
        )
        data = {**JOURNAL_DATA, "publisher_name_list": [*JOURNAL_DATA["publisher_name_list"], "Editora B"]}
        results = by_title(validate(journal_meta, journal_data=data), "publisher-name value")
        self.assertEqual(["OK", "OK"], [r["response"] for r in results])

    def test_publisher_not_registered_and_missing(self):
        journal_meta = JOURNAL_META.replace("Faculdade de Saúde Pública", "FSP")
        results = problems(validate(journal_meta, journal_data=JOURNAL_DATA))
        self.assertEqual(2, len(results))
        self.assertEqual(
            'Line 13: <publisher-name> has "FSP da Universidade de São Paulo", which is not a '
            "publisher registered for the journal (Faculdade de Saúde Pública da Universidade de São Paulo)",
            results[0]["message"],
        )
        self.assertEqual(
            'Line 12: <publisher> does not have the publisher "Faculdade de Saúde Pública da '
            'Universidade de São Paulo", registered for the journal',
            results[1]["message"],
        )
        self.assertEqual([13], [r["line"] for r in results[1]["related"]])
        self.assertEqual(
            "Add <publisher-name>Faculdade de Saúde Pública da Universidade de São Paulo"
            "</publisher-name> inside <publisher>",
            results[1]["advice"],
        )

    def test_publisher_name_list_as_string(self):
        data = {**JOURNAL_DATA, "publisher_name_list": JOURNAL_DATA["publisher_name_list"][0]}
        self.assertEqual([], problems(validate(journal_data=data)))


class RegisteredJournalDataTest(unittest.TestCase):
    """Título, acrônimo e ISSN comparados com journal_data."""

    def test_equal_values_are_ok(self):
        results = validate(journal_data=JOURNAL_DATA)
        self.assertEqual(
            [("journal-title value", 7), ("publisher-id value", 4), ("ISSN value", 11), ("ISSN value", 10)],
            [
                (r["title"], r["line"]) for r in results
                if r["title"] in ("journal-title value", "publisher-id value", "ISSN value")
            ],
        )
        self.assertEqual([], problems(results))

    def test_only_the_provided_data_is_compared(self):
        results = validate(journal_data={"issn_ppub": "0034-8910"})
        self.assertEqual(
            [("ISSN value", "OK", "0034-8910")],
            [
                (r["title"], r["response"], r["got_value"]) for r in results
                if r["title"] in ("journal-title value", "publisher-id value", "ISSN value")
            ],
        )

    def test_journal_title_differs(self):
        data = {"journal_title": "Revista de Saude Publica"}
        result = problems(validate(journal_data=data))[0]
        self.assertEqual(RULES["registered_journal_title_error_level"], result["response"])
        self.assertEqual("journal-title value", result["title"])
        self.assertEqual("/article/front/journal-meta/journal-title-group/journal-title", result["xpath"])
        self.assertEqual(
            'Line 7: <journal-title> has "Revista de Saúde Pública", '
            'but the journal is registered with "Revista de Saude Publica"',
            result["message"],
        )
        self.assertEqual(
            'Replace "Revista de Saúde Pública" with "Revista de Saude Publica"', result["advice"]
        )

    def test_journal_acron_differs(self):
        result = problems(validate(journal_data={"journal_acron": "rsap"}))[0]
        self.assertEqual(RULES["registered_journal_acron_error_level"], result["response"])
        self.assertEqual("publisher-id value", result["title"])
        self.assertEqual(
            'Line 4: <journal-id journal-id-type="publisher-id"> has "rsp", '
            'but the journal is registered with "rsap"',
            result["message"],
        )
        self.assertEqual('Replace "rsp" with "rsap"', result["advice"])

    def test_journal_acron_ignores_case(self):
        results = by_title(validate(journal_data={"journal_acron": "RSP"}), "publisher-id value")
        self.assertEqual(["OK"], [r["response"] for r in results])

    def test_issn_differs(self):
        data = {"issn_epub": "1518-878X", "issn_ppub": "0034-8910"}
        results = by_title(validate(journal_data=data), "ISSN value")
        self.assertEqual(
            [RULES["registered_issn_epub_error_level"], "OK"], [r["response"] for r in results]
        )
        self.assertEqual(
            'Line 11: <issn pub-type="epub"> has "1518-8787", '
            'but the journal is registered with "1518-878X"',
            results[0]["message"],
        )
        self.assertEqual('Replace "1518-8787" with "1518-878X"', results[0]["advice"])

    def test_issn_ignores_case_of_x(self):
        journal_meta = JOURNAL_META.replace("1518-8787", "1518-878x")
        results = by_title(validate(journal_meta, journal_data={"issn_epub": "1518-878X"}), "ISSN value")
        self.assertEqual(["OK"], [r["response"] for r in results])

    def test_registered_issn_missing_in_xml(self):
        journal_meta = JOURNAL_META.replace('<issn pub-type="epub">1518-8787</issn>\n', "")
        results = problems(validate(journal_meta, journal_data={"issn_epub": "1518-8787"}))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["registered_issn_epub_error_level"], results[0]["response"])
        self.assertEqual("/article/front/journal-meta", results[0]["xpath"])
        self.assertEqual(
            'Line 3: <journal-meta> does not have <issn pub-type="epub">, '
            'but the journal is registered with the ISSN "1518-8787"',
            results[0]["message"],
        )
        self.assertEqual(
            'Add <issn pub-type="epub">1518-8787</issn> inside <journal-meta>', results[0]["advice"]
        )

    def test_empty_issn_counts_as_missing(self):
        journal_meta = JOURNAL_META.replace(">1518-8787<", "><")
        results = by_title(validate(journal_meta, journal_data={"issn_epub": "1518-8787"}), "ISSN value")
        self.assertEqual([RULES["registered_issn_epub_error_level"]], [r["response"] for r in results])
        self.assertEqual(3, results[0]["line"])

    def test_issn_in_xml_without_registered_issn_is_not_compared(self):
        results = by_title(validate(journal_data={"issn_ppub": "0034-8910"}), "ISSN value")
        self.assertEqual([10], [r["line"] for r in results])

    def test_configured_levels(self):
        data = {
            "journal_title": "Outro título", "journal_acron": "xyz",
            "issn_epub": "1111-1111", "issn_ppub": "2222-2222",
        }
        rules = {
            "registered_journal_title_error_level": "WARNING",
            "registered_journal_acron_error_level": "WARNING",
            "registered_issn_epub_error_level": "WARNING",
            "registered_issn_ppub_error_level": "ERROR",
        }
        results = problems(validate(journal_data=data, rules=rules))
        self.assertEqual(
            [
                ("journal-title value", "WARNING"),
                ("publisher-id value", "WARNING"),
                ("ISSN value", "WARNING"),
                ("ISSN value", "ERROR"),
            ],
            [(r["title"], r["response"]) for r in results],
        )

    def test_translated_messages(self):
        journal_meta = JOURNAL_META.replace('<issn pub-type="ppub">0034-8910</issn>\n', "")

        def run(locale):
            i18n.set_locale(locale)
            return problems(validate(journal_meta, journal_data={"issn_ppub": "0034-8910"}))[0]

        pt_br = Context().run(run, "pt_BR")
        self.assertEqual(
            'Linha 3: <journal-meta> não tem <issn pub-type="ppub">, '
            'mas o periódico está registrado com o ISSN "0034-8910"',
            pt_br["message"],
        )
        self.assertEqual(
            'Adicione <issn pub-type="ppub">0034-8910</issn> dentro de <journal-meta>', pt_br["advice"]
        )
        es = Context().run(run, "es")
        self.assertEqual(
            'Línea 3: <journal-meta> no tiene <issn pub-type="ppub">, '
            'pero la revista está registrada con el ISSN "0034-8910"',
            es["message"],
        )
        self.assertEqual(
            'Agregue <issn pub-type="ppub">0034-8910</issn> dentro de <journal-meta>', es["advice"]
        )


class ScopeTest(unittest.TestCase):
    def test_sub_article_is_not_validated(self):
        results = validate(
            sub_articles='<sub-article article-type="translation" id="s1" xml:lang="es"><front-stub/></sub-article>'
        )
        self.assertEqual([], problems(results))
        self.assertEqual({"article"}, {r["parent"] for r in results})


class XMLValidationsTest(unittest.TestCase):
    def test_validate_journal_meta_does_not_change_params(self):
        xmltree = etree.fromstring(f"<article><front>{JOURNAL_META}</front></article>")
        params = {
            "journal_rules": {"abbrev_journal_title_error_level": "ERROR"},
            "journal_data": {"abbrev_journal_title": "X"},
        }
        results = list(validate_journal_meta(xmltree, params))
        self.assertEqual(["ERROR"], [r["response"] for r in problems(results)])
        self.assertEqual({"abbrev_journal_title_error_level": "ERROR"}, params["journal_rules"])

    def test_validate_journal_meta_uses_configured_registered_levels(self):
        xmltree = etree.fromstring(f"<article><front>{JOURNAL_META}</front></article>")
        params = {
            "journal_rules": {"registered_journal_acron_error_level": "WARNING"},
            "journal_data": {"journal_acron": "xyz"},
        }
        results = list(validate_journal_meta(xmltree, params))
        self.assertEqual(["WARNING"], [r["response"] for r in problems(results)])

    def test_validate_journal_meta_without_journal_data(self):
        xmltree = etree.fromstring(f"<article><front>{JOURNAL_META}</front></article>")
        results = list(validate_journal_meta(xmltree, {"journal_data": None}))
        self.assertEqual([], problems(results))


if __name__ == "__main__":
    unittest.main()
