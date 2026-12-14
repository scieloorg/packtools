import unittest

from lxml import etree

from packtools.sps.validation.aff import FulltextAffiliationsValidation
from packtools.sps.validation.xml_validations import validate_affiliations
from tests.sps.validation.rules_for_tests import rules as rules_for

AFF = """<aff id="aff1">
<label>1</label>
<institution content-type="original">Faculdade de Medicina, Universidade de São Paulo, São Paulo, SP, Brasil</institution>
<institution content-type="orgname">Universidade de São Paulo</institution>
<institution content-type="orgdiv1">Faculdade de Medicina</institution>
<addr-line><state>SP</state><city>São Paulo</city></addr-line>
<country country="BR">Brasil</country>
</aff>
"""

RULES = rules_for("aff", country_codes_list=["BR", "PT"])
# nas traduções valem as regras de translation_aff_rules
TRANSLATION_RULES = {**RULES, **RULES["translation_aff_rules"]}


def article(affs, sub_articles=""):
    return etree.fromstring(
        '<article article-type="research-article" xml:lang="pt">\n'
        f"<front>\n<article-meta>\n{affs}</article-meta>\n</front>\n{sub_articles}</article>"
    )


def validate(affs=AFF, sub_articles="", rules=None):
    xml = article(affs, sub_articles)
    return list(FulltextAffiliationsValidation(xml, {**RULES, **(rules or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


def by_title(results, title):
    return [r for r in results if r["title"] == title]


class PresenceTest(unittest.TestCase):
    def test_valid(self):
        results = validate()
        self.assertEqual(
            [("orgdiv2", RULES["orgdiv2_error_level"])],
            [(r["title"], r["response"]) for r in problems(results)],
        )
        self.assertEqual("article", results[0]["parent"])
        self.assertEqual("/article/front/article-meta/aff", results[0]["xpath"])

    def test_missing_components(self):
        results = problems(validate('<aff>\n<institution content-type="original">Universidade X, Brasil</institution>\n</aff>\n'))
        self.assertEqual(
            ["@id", "<label>", "orgname", "orgdiv1", "orgdiv2", "country", "state", "city"],
            [r["title"] for r in results[:8]],
        )
        self.assertEqual("Line 4: <aff> does not have the attribute @id", results[0]["message"])
        self.assertEqual(
            'Line 4: <aff> does not have <institution content-type="orgname">',
            results[2]["message"],
        )
        self.assertEqual(
            'Add <institution content-type="orgname">name of the institution</institution> inside <aff>',
            results[2]["advice"],
        )
        self.assertEqual("Add <addr-line><city>city</city></addr-line> inside <aff>", results[7]["advice"])
        self.assertEqual(
            [
                RULES[f"{name}_error_level"]
                for name in ("id", "label", "orgname", "orgdiv1", "orgdiv2", "country", "state", "city")
            ],
            [r["response"] for r in results[:8]],
        )

    def test_empty_component_is_missing(self):
        results = validate(AFF.replace("<city>São Paulo</city>", "<city> </city>"))
        self.assertEqual(RULES["city_error_level"], by_title(results, "city")[0]["response"])

    def test_named_content_city_and_state(self):
        results = validate(
            AFF.replace(
                "<state>SP</state><city>São Paulo</city>",
                '<named-content content-type="state">SP</named-content>'
                '<named-content content-type="city">São Paulo</named-content>',
            )
        )
        self.assertEqual(["orgdiv2"], [r["title"] for r in problems(results)])

    def test_autonomous_researcher_does_not_require_orgname(self):
        results = validate(
            '<aff id="aff1"><label>1</label>'
            '<institution content-type="original">Pesquisador Autônomo, Brasil</institution>'
            '<country country="BR">Brasil</country></aff>'
        )
        self.assertNotIn("orgname", [r["title"] for r in results])

    def test_rules_are_not_changed(self):
        rules = {"orgdiv2_error_level": "WARNING", "country_codes_list": ["BR"]}
        validate(rules=rules)
        self.assertEqual({"orgdiv2_error_level": "WARNING", "country_codes_list": ["BR"]}, rules)


class CountryCodeTest(unittest.TestCase):
    def test_invalid_code(self):
        result = by_title(validate(AFF.replace('country="BR"', 'country="Brasil"')), "country code")[0]
        self.assertEqual(RULES["country_code_error_level"], result["response"])
        self.assertEqual(
            'Line 10: In <country country="Brasil">, "Brasil" is not a valid country code',
            result["message"],
        )
        self.assertNotIn("PT", result["advice"])
        self.assertIn('<country country="BR">Brasil</country>', result["advice"])

    def test_missing_code(self):
        result = by_title(validate(AFF.replace(' country="BR"', "")), "country code")[0]
        self.assertEqual("Line 10: <country> does not have the attribute @country", result["message"])

    def test_without_country_no_code_result(self):
        results = validate(AFF.replace('<country country="BR">Brasil</country>', ""))
        self.assertEqual([], by_title(results, "country code"))
        self.assertEqual(RULES["country_error_level"], by_title(results, "country")[0]["response"])

    def test_without_codes_list_checks_format(self):
        rules = {"country_codes_list": None}
        self.assertEqual("OK", by_title(validate(rules=rules), "country code")[0]["response"])
        results = validate(AFF.replace('country="BR"', 'country="br"'), rules=rules)
        self.assertEqual(
            RULES["country_code_error_level"], by_title(results, "country code")[0]["response"]
        )


class EmailTest(unittest.TestCase):
    def test_email_in_original(self):
        aff = AFF.replace("Brasil</institution>", "Brasil. a@b.br</institution>").replace(
            "</aff>", "<email>a@b.br</email>\n</aff>"
        )
        self.assertEqual("OK", by_title(validate(aff), "email in original")[0]["response"])

    def test_email_not_in_original(self):
        aff = AFF.replace("</aff>", "<email>a@b.br</email>\n</aff>")
        result = by_title(validate(aff), "email in original")[0]
        self.assertEqual(RULES["email_in_original_error_level"], result["response"])
        self.assertEqual(11, result["line"])
        self.assertEqual([6], [r["line"] for r in result["related"]])
        self.assertEqual(
            'Line 11: <email> has "a@b.br", which is not in the original affiliation '
            '(<institution content-type="original">)',
            result["message"],
        )

    def test_no_email_no_result(self):
        self.assertEqual([], by_title(validate(), "email in original"))


class ComponentsInOriginalTest(unittest.TestCase):
    def test_components_found(self):
        results = by_title(validate(), "aff component in original")
        self.assertEqual(5, len(results))
        self.assertEqual({"OK"}, {r["response"] for r in results})

    def test_whitespace_is_normalized(self):
        aff = AFF.replace("Universidade de São Paulo</institution>", "Universidade de\n  São Paulo</institution>")
        results = by_title(validate(aff), "aff component in original")
        self.assertEqual({"OK"}, {r["response"] for r in results})

    def test_component_different_from_original(self):
        aff = AFF.replace(
            '"orgname">Universidade de São Paulo', '"orgname">USP'
        )
        results = problems(by_title(validate(aff), "aff component in original"))
        self.assertEqual(1, len(results))
        self.assertEqual(7, results[0]["line"])
        self.assertEqual([6], [r["line"] for r in results[0]["related"]])
        self.assertEqual(
            'Line 7: <institution content-type="orgname"> has "USP", which is not in the original '
            'affiliation: "Faculdade de Medicina, Universidade de São Paulo, São Paulo, SP, Brasil"',
            results[0]["message"],
        )

    def test_text_not_identified(self):
        aff = AFF.replace(
            "Faculdade de Medicina, Universidade",
            "Departamento de Pediatria, Faculdade de Medicina, Universidade",
        )
        results = problems(by_title(validate(aff), "aff component in original"))
        self.assertEqual(1, len(results))
        self.assertEqual(6, results[0]["line"])
        self.assertEqual(
            'Line 6: <institution content-type="original"> has text that is not identified '
            'by the other elements of <aff>: "Departamento de Pediatria"',
            results[0]["message"],
        )
        self.assertEqual(
            'If "Departamento de Pediatria" is part of the affiliation, identify it in <aff> '
            'with <institution content-type="orgdiv2">, using the same text as in the original',
            results[0]["advice"],
        )

    def test_without_original_no_result(self):
        aff = AFF.replace(
            '<institution content-type="original">Faculdade de Medicina, Universidade de São Paulo, São Paulo, SP, Brasil</institution>\n',
            "",
        )
        results = validate(aff)
        self.assertEqual([], by_title(results, "aff component in original"))
        self.assertEqual(RULES["original_error_level"], by_title(results, "original")[0]["response"])


TRANSLATION_AFF = AFF.replace("Brasil</institution>", "Brazil</institution>").replace(
    ">Brasil</country>", ">Brazil</country>"
)


def translation(affs, lang="en", id_="s1"):
    return (
        f'<sub-article article-type="translation" id="{id_}" xml:lang="{lang}">\n'
        f"<front-stub>\n{affs}</front-stub>\n</sub-article>\n"
    )


class TranslationTest(unittest.TestCase):
    def test_translation_uses_translation_rules(self):
        results = validate(sub_articles=translation('<aff id="aff10"><label>1</label></aff>'))
        sub = [r for r in results if r["parent"] == "sub-article"]
        self.assertEqual("s1", sub[0]["parent_id"])
        levels = {r["title"]: r["response"] for r in sub}
        self.assertEqual(TRANSLATION_RULES["original_error_level"], levels["original"])
        self.assertEqual(TRANSLATION_RULES["orgname_error_level"], levels["orgname"])
        self.assertEqual(TRANSLATION_RULES["city_error_level"], levels["city"])

    def test_corresponding_translation(self):
        results = validate(sub_articles=translation(TRANSLATION_AFF.replace("aff1", "aff10")))
        self.assertEqual([], by_title(results, "low similarity"))
        self.assertEqual([], by_title(results, "translation count mismatch"))

    def test_count_mismatch(self):
        results = validate(AFF + AFF.replace("aff1", "aff2"), sub_articles=translation(TRANSLATION_AFF))
        result = by_title(results, "translation count mismatch")[0]
        self.assertEqual(TRANSLATION_RULES["translation_qty_error_level"], result["response"])
        self.assertEqual("/article/sub-article", result["xpath"])
        self.assertEqual([4, 12], [r["line"] for r in result["related"]])
        self.assertEqual(
            'Line 22: <sub-article article-type="translation" id="s1" xml:lang="en"> has 1 <aff>, '
            "but the translated document has 2",
            result["message"],
        )
        self.assertIn("(lines 4, 12)", result["advice"])

    def test_low_similarity_without_id(self):
        other = TRANSLATION_AFF.replace(' id="aff1"', "").replace(
            "Universidade de São Paulo", "Universidade Estadual de Campinas"
        )
        result = by_title(validate(sub_articles=translation(other)), "low similarity")[0]
        self.assertEqual(TRANSLATION_RULES["translation_similarity_error_level"], result["response"])
        self.assertEqual([4], [r["line"] for r in result["related"]])
        self.assertTrue(
            result["message"].startswith(
                'Line 16: <aff> does not seem to be the translation of <aff id="aff1"> (line 4). Different: '
                '<institution content-type="orgname"> "Universidade de São Paulo" / "Universidade Estadual de Campinas"'
            ),
            result["message"],
        )
        self.assertNotIn("{", result["advice"])

    def test_empty_translation_field_is_not_compared(self):
        other = TRANSLATION_AFF.replace('<institution content-type="orgdiv1">Faculdade de Medicina</institution>', "")
        self.assertEqual([], by_title(validate(sub_articles=translation(other)), "low similarity"))


class ScopeTest(unittest.TestCase):
    def test_sub_article_and_response(self):
        sub = (
            '<sub-article article-type="reply" id="s1" xml:lang="pt"><front-stub>'
            f"{AFF}</front-stub>"
            '<sub-article article-type="reply" id="s2" xml:lang="pt"><front-stub>'
            f'{AFF}</front-stub></sub-article></sub-article>'
            f'<response id="r1"><front-stub>{AFF}</front-stub></response>'
        )
        results = by_title(validate("", sub_articles=sub), "@id")
        self.assertEqual(
            [("sub-article", "s1"), ("sub-article", "s2"), ("response", "r1")],
            [(r["parent"], r["parent_id"]) for r in results],
        )

    def test_aff_outside_front_is_not_validated(self):
        xml = etree.fromstring(f"<article><front/><back>{AFF}</back></article>")
        self.assertEqual([], list(FulltextAffiliationsValidation(xml, RULES).validate()))


class XMLValidationsTest(unittest.TestCase):
    def test_validate_affiliations_does_not_change_params(self):
        params = {
            "aff_rules": {"orgdiv2_error_level": "WARNING"},
            "country_codes_list": ["BR"],
        }
        results = list(validate_affiliations(article(AFF), params))
        self.assertEqual([("orgdiv2", "WARNING")], [(r["title"], r["response"]) for r in problems(results)])
        self.assertEqual({"orgdiv2_error_level": "WARNING"}, params["aff_rules"])


if __name__ == "__main__":
    unittest.main()
