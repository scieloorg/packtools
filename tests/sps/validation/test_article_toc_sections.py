import unittest

from lxml import etree

from packtools.sps.validation.article_toc_sections import XMLTocSectionsValidation


TOC = {"en": ["Health Sciences", "Original Article"], "pt": ["Ciências da Saúde"]}

HEADING = '<subj-group subj-group-type="heading"><subject>{}</subject></subj-group>'


def categories(*subj_groups):
    return f"<article-categories>{''.join(subj_groups)}</article-categories>"


def build(meta, sub_articles="", lang="en"):
    return etree.fromstring(
        f'<article article-type="research-article" xml:lang="{lang}">\n'
        f"<front><article-meta>\n{meta}\n</article-meta></front>\n"
        f"{sub_articles}"
        "</article>"
    )


def validate(meta, sub_articles="", params=None, lang="en"):
    params = {"toc_sections": TOC} if params is None else params
    return list(XMLTocSectionsValidation(build(meta, sub_articles, lang), params).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


TITLE = "<title-group><article-title>Effects of exercise on sleep</article-title></title-group>"


class ValidSectionTest(unittest.TestCase):
    def test_valid(self):
        results = validate(categories(HEADING.format("Health Sciences")) + TITLE)
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["@subj-group-type", "table of contents section", "registered table of contents section",
             "document title must be meaningful"],
            [r["title"] for r in results],
        )
        section = results[2]
        self.assertEqual("Health Sciences", section["got_value"])
        self.assertEqual(
            "/article/front/article-meta/article-categories/subj-group/subject",
            section["xpath"],
        )

    def test_translation(self):
        results = validate(
            categories(HEADING.format("Health Sciences")) + TITLE,
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="pt">'
                "<front-stub>" + categories(HEADING.format("Ciências da Saúde"))
                + "<title-group><article-title>Efeitos do exercício</article-title></title-group>"
                "</front-stub></sub-article>"
            ),
        )
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["article"] * 4 + ["sub-article"] * 4, [r["parent"] for r in results]
        )
        self.assertEqual("s1", results[-1]["parent_id"])


class MissingSectionTest(unittest.TestCase):
    def test_no_article_categories(self):
        results = validate(TITLE)
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("CRITICAL", result["response"])
        self.assertEqual("/article/front/article-meta", result["xpath"])
        self.assertEqual(
            "Line 2: <article-meta> does not have the table of contents section "
            '(<subj-group subj-group-type="heading">)',
            result["message"],
        )
        self.assertEqual(
            '<article-categories><subj-group subj-group-type="heading">'
            "<subject>Original Article</subject></subj-group></article-categories>",
            result["advice"].split("Add ")[1].split(" inside")[0],
        )

    def test_empty_subject(self):
        results = problems(validate(categories(HEADING.format(" ")) + TITLE))
        self.assertEqual(1, len(results))
        self.assertEqual(
            '<subj-group subj-group-type="heading"> does not have <subject>',
            results[0]["message"].split(": ", 1)[1],
        )

    def test_translation_without_front_stub(self):
        results = problems(
            validate(
                categories(HEADING.format("Health Sciences")) + TITLE,
                sub_articles='<sub-article article-type="translation" id="s1" xml:lang="pt"><body/></sub-article>',
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("/article/sub-article", results[0]["xpath"])

    def test_non_translation_sub_article_is_ignored(self):
        results = problems(
            validate(
                categories(HEADING.format("Health Sciences")) + TITLE,
                sub_articles='<sub-article article-type="reviewer-report" id="s1" xml:lang="en"><front-stub/></sub-article>',
            )
        )
        self.assertEqual([], results)


class SubjGroupTypeTest(unittest.TestCase):
    def test_missing_type(self):
        results = problems(
            validate(categories("<subj-group><subject>Health Sciences</subject></subj-group>"))
        )
        self.assertEqual(1, len(results))
        self.assertEqual(
            'Add the attribute @subj-group-type to <subj-group>. Example: <subj-group subj-group-type="heading">',
            results[0]["advice"],
        )

    def test_wrong_type(self):
        results = problems(
            validate(
                categories('<subj-group subj-group-type="discipline"><subject>Health Sciences</subject></subj-group>')
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(
            'Line 3: In <subj-group subj-group-type="discipline">, the value "discipline" '
            "of @subj-group-type is not allowed",
            results[0]["message"],
        )

    def test_unexpected_subj_group(self):
        results = problems(
            validate(
                categories(HEADING.format("Health Sciences"), HEADING.format("Original Article"))
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("unexpected subject-group", result["title"])
        self.assertEqual(
            "/article/front/article-meta/article-categories/subj-group[2]", result["xpath"]
        )
        self.assertEqual(
            "/article/front/article-meta/article-categories/subj-group[1]",
            result["related"][0]["xpath"],
        )
        self.assertEqual(
            "Each document has only one table of contents section. Keep only one <subj-group> "
            "in <article-categories> (lines 3, 3) and remove the others",
            result["advice"],
        )


class SubsectionTest(unittest.TestCase):
    def test_no_result_without_subsection(self):
        results = validate(categories(HEADING.format("Health Sciences")))
        self.assertNotIn(
            "table of contents section with subsection", [r["title"] for r in results]
        )

    def test_nested_subsection(self):
        results = problems(
            validate(
                categories(
                    '<subj-group subj-group-type="heading"><subject>Original Article</subject>'
                    "<subj-group><subject>Forest Management</subject></subj-group></subj-group>"
                )
            )
        )
        titles = [r["title"] for r in results]
        self.assertEqual(
            ["table of contents section with subsection", "registered table of contents section"], titles
        )
        result = results[0]
        self.assertEqual(
            "/article/front/article-meta/article-categories/subj-group/subj-group",
            result["xpath"],
        )
        self.assertEqual(
            'Line 3: <subj-group> marks the subsection "Forest Management" inside another '
            "<subj-group>, which is no longer used",
            result["message"],
        )
        self.assertIn(
            '<subj-group subj-group-type="heading"><subject>Original Article: '
            "Forest Management</subject></subj-group>",
            result["advice"],
        )
        # "Original Article: Forest Management" não está registrada
        self.assertEqual("Original Article: Forest Management", results[1]["got_value"])


class RegisteredSectionTest(unittest.TestCase):
    def test_not_registered(self):
        results = problems(validate(categories(HEADING.format("Health Science"))))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("registered table of contents section", result["title"])
        self.assertEqual("CRITICAL", result["response"])
        self.assertEqual(3, result["line"])
        self.assertEqual(
            "/article/front/article-meta/article-categories/subj-group/subject",
            result["xpath"],
        )
        self.assertEqual(
            'Line 3: "Health Science" is not a table of contents section of the journal '
            'in the language "en"',
            result["message"],
        )
        self.assertEqual(
            'Replace "Health Science" with one of the table of contents sections of the journal: '
            'Health Sciences; Original Article. If "Health Science" is correct, ask for it to be '
            "added to the sections of the journal",
            result["advice"],
        )
        self.assertNotIn("Ciências", result["advice"])

    def test_registered_section_has_its_own_error_level(self):
        # revisão do #1585 / #1534: o nível da seção não cadastrada é
        # configurado à parte dos problemas do XML (sem <subj-group>, <subject> vazio)
        params = {
            "toc_sections": TOC,
            "value_error_level": "ERROR",
            "registered_section_error_level": "WARNING",
        }
        not_registered = problems(validate(categories(HEADING.format("Health Science")), params=params))
        self.assertEqual(
            [("registered table of contents section", "WARNING")],
            [(r["title"], r["response"]) for r in not_registered],
        )
        without_subj_group = problems(validate(TITLE, params=params))
        self.assertEqual(
            [("table of contents section", "ERROR")],
            [(r["title"], r["response"]) for r in without_subj_group],
        )
        empty_subject = problems(validate(categories(HEADING.format(" ")), params=params))
        self.assertEqual(
            [("table of contents section", "ERROR")],
            [(r["title"], r["response"]) for r in empty_subject],
        )

    def test_registered_section_rule_in_json(self):
        from packtools.sps.validation.xml_validator_rules import get_default_rules

        rules = get_default_rules()["article_toc_section_rules"]
        self.assertEqual("CRITICAL", rules["registered_section_error_level"])

    def test_no_sections_for_language(self):
        results = problems(validate(categories(HEADING.format("Sección")), lang="es"))
        self.assertEqual(1, len(results))
        self.assertIn('no table of contents section in the language "es"', results[0]["advice"])

    def test_journal_sections_not_informed(self):
        results = validate(categories(HEADING.format("Anything")), params={})
        self.assertEqual([], problems(results))
        self.assertNotIn("registered table of contents section", [r["title"] for r in results])

    def test_sections_from_journal_data(self):
        results = problems(
            validate(
                categories(HEADING.format("Other")),
                params={"journal_data": {"toc_sections": TOC}},
            )
        )
        self.assertEqual(1, len(results))

    def test_subject_with_xref_is_compared_without_it(self):
        results = problems(
            validate(categories(HEADING.format('Health Sciences<xref ref-type="fn" rid="fn1">*</xref>')))
        )
        self.assertEqual([], results)


class TitleSimilarityTest(unittest.TestCase):
    def test_title_similar_to_section(self):
        results = problems(
            validate(
                categories(HEADING.format("Original Article"))
                + "<title-group><article-title>Original article</article-title></title-group>"
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("ERROR", result["response"])
        self.assertEqual(
            "/article/front/article-meta/title-group/article-title", result["xpath"]
        )
        self.assertEqual(
            "/article/front/article-meta/article-categories/subj-group/subject",
            result["related"][0]["xpath"],
        )
        self.assertEqual(
            'Line 3: The title "Original article" is almost the same as the table of '
            'contents section "Original Article"',
            result["message"],
        )

    def test_no_result_without_title(self):
        results = validate(categories(HEADING.format("Original Article")))
        self.assertNotIn(
            "document title must be meaningful", [r["title"] for r in results]
        )


class NestedSubArticleTest(unittest.TestCase):
    def test_translation_of_sub_article_not_validated(self):
        results = validate(
            categories(HEADING.format("Health Sciences")),
            sub_articles=(
                '<sub-article article-type="reviewer-report" id="s1" xml:lang="en"><front-stub/>'
                '<sub-article article-type="translation" id="s2" xml:lang="pt"><front-stub/>'
                "</sub-article></sub-article>"
            ),
        )
        self.assertEqual({"article"}, {r["parent"] for r in results})


if __name__ == "__main__":
    unittest.main()
