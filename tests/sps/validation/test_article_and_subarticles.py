import unittest

from contextvars import Context

from lxml import etree

from packtools.sps import i18n
from packtools.sps.validation import xml_validations
from packtools.sps.validation.article_and_subarticles import (
    ArticleIdValidation,
    ArticleLangValidation,
    ArticleTypeValidation,
    JATSAndDTDVersionValidation,
    sps_version_number,
)
from packtools.sps.validation.xml_validator_rules import get_default_rules


def tree(attribs='article-type="research-article" xml:lang="en"', meta="", sub_articles=""):
    return etree.fromstring(
        f"<article {attribs}>\n"
        f"<front><article-meta>{meta}</article-meta></front>\n"
        f"{sub_articles}"
        "</article>"
    )


def problems(results):
    return [r for r in results if r["response"] != "OK"]


SUB_PT = '<sub-article article-type="translation" id="s1" xml:lang="pt"><front-stub/></sub-article>'


class ArticleLangValidationTest(unittest.TestCase):
    def validate(self, xmltree, params=None):
        return list(ArticleLangValidation(xmltree, params).validate_language())

    def test_valid(self):
        results = self.validate(tree(sub_articles=SUB_PT))
        self.assertEqual(["OK", "OK"], [r["response"] for r in results])
        self.assertEqual(["/article", "/article/sub-article"], [r["xpath"] for r in results])
        self.assertEqual("article language", results[0]["title"])
        self.assertEqual("sub-article language", results[1]["title"])

    def test_invalid_language(self):
        results = problems(self.validate(tree('article-type="research-article" xml:lang="xx"')))
        self.assertEqual(1, len(results))
        self.assertEqual("CRITICAL", results[0]["response"])
        self.assertEqual(
            'Line 1: In <article article-type="research-article" xml:lang="xx">, '
            'the value "xx" of @xml:lang is not allowed',
            results[0]["message"],
        )
        self.assertEqual(
            'Replace "xx" with one of the allowed values: pt, en, es', results[0]["advice"]
        )

    def test_missing_language(self):
        results = problems(self.validate(tree('article-type="research-article"')))
        self.assertEqual(1, len(results))
        self.assertEqual(
            'Add the attribute @xml:lang to <article article-type="research-article">. '
            'Example: <article xml:lang="pt">',
            results[0]["advice"],
        )

    def test_sub_article_language_and_nested_counted_once(self):
        results = problems(
            self.validate(
                tree(
                    sub_articles=(
                        '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
                        '<sub-article article-type="translation" id="s2" xml:lang="fr"/>'
                        "</sub-article>"
                    )
                ),
                {"language_codes_list": ["en", "pt"]},
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("/article/sub-article/sub-article", results[0]["xpath"])
        self.assertEqual("sub-article", results[0]["parent"])
        self.assertEqual("s2", results[0]["parent_id"])
        self.assertEqual("Replace \"fr\" with one of the allowed values: en, pt", results[0]["advice"])

    def test_response_is_not_validated_here(self):
        # <response> é validado em response.py
        results = self.validate(tree(sub_articles='<response xml:lang="xx"/>'))
        self.assertEqual(["/article"], [r["xpath"] for r in results])


class ArticleTypeValidationTest(unittest.TestCase):
    def validate(self, xmltree, params=None):
        return list(ArticleTypeValidation(xmltree, params).validate_article_type())

    def test_valid(self):
        results = self.validate(tree(sub_articles=SUB_PT))
        self.assertEqual(["OK", "OK"], [r["response"] for r in results])

    def test_invalid_article_type_shows_value(self):
        results = problems(self.validate(tree('article-type="paper" xml:lang="en"')))
        self.assertEqual(1, len(results))
        self.assertEqual("article article-type", results[0]["title"])
        self.assertEqual(
            'Line 1: In <article article-type="paper" xml:lang="en">, '
            'the value "paper" of @article-type is not allowed',
            results[0]["message"],
        )
        self.assertIn('Replace "paper" with one of the allowed values: research-article', results[0]["advice"])

    def test_invalid_sub_article_type(self):
        results = problems(
            self.validate(
                tree(sub_articles='<sub-article article-type="research-article" id="s1" xml:lang="pt"/>')
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("/article/sub-article", results[0]["xpath"])
        self.assertEqual("s1", results[0]["parent_id"])
        self.assertEqual(
            'Replace "research-article" with one of the allowed values: '
            "translation, reviewer-report, article-commentary, letter, reply",
            results[0]["advice"],
        )

    def test_missing_article_type_in_article(self):
        results = problems(self.validate(tree('xml:lang="en"')))
        self.assertEqual(1, len(results))
        self.assertEqual(
            'Add the attribute @article-type to <article xml:lang="en">. '
            'Example: <article article-type="research-article">',
            results[0]["advice"],
        )

    def test_custom_list(self):
        results = problems(
            self.validate(tree('article-type="editorial" xml:lang="en"'), {"article_type_list": ["letter"]})
        )
        self.assertEqual(1, len(results))


class ArticleTypeVsSubjectTest(unittest.TestCase):
    def validate(self, attribs, subject, sub_articles=""):
        meta = (
            '<article-categories><subj-group subj-group-type="heading">'
            f"<subject>{subject}</subject></subj-group></article-categories>"
        )
        return list(
            ArticleTypeValidation(
                tree(attribs, meta, sub_articles), None
            ).validate_article_type_vs_subject_similarity()
        )

    def test_matching(self):
        results = self.validate('article-type="editorial" xml:lang="en"', "Editorial")
        self.assertEqual(["OK"], [r["response"] for r in results])

    def test_mismatch(self):
        results = self.validate('article-type="research-article" xml:lang="en"', "Editorial")
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("ERROR", result["response"])
        self.assertEqual("/article", result["xpath"])
        self.assertEqual(
            "/article/front/article-meta/article-categories/subj-group/subject",
            result["related"][0]["xpath"],
        )
        self.assertEqual(
            'Line 1: The article-type "research-article" does not match the table of contents section "Editorial"',
            result["message"],
        )
        self.assertEqual(
            'Check whether article-type="research-article" and the section "Editorial" are correct. '
            "For this section, the expected article-type is one of: editorial",
            result["advice"],
        )

    def test_section_not_similar_to_any_type(self):
        self.assertEqual([], self.validate('article-type="research-article" xml:lang="en"', "Health Sciences"))

    def test_no_english_section(self):
        self.assertEqual([], self.validate('article-type="research-article" xml:lang="pt"', "Editorial"))

    def test_english_section_from_translation(self):
        results = self.validate(
            'article-type="research-article" xml:lang="pt"',
            "Editorial",
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="en"><front-stub>'
                '<article-categories><subj-group subj-group-type="heading">'
                "<subject>Editorial</subject></subj-group></article-categories>"
                "</front-stub></sub-article>"
            ),
        )
        self.assertEqual(["ERROR"], [r["response"] for r in results])
        self.assertEqual(
            "/article/sub-article/front-stub/article-categories/subj-group/subject",
            results[0]["related"][0]["xpath"],
        )


class ArticleIdValidationTest(unittest.TestCase):
    def validate(self, value, params=None):
        meta = f'<article-id pub-id-type="other">{value}</article-id>'
        return list(ArticleIdValidation(tree(meta=meta), params).validate_article_id_other())

    def test_valid(self):
        for value in ("1", "00012", "99999"):
            with self.subTest(value=value):
                self.assertEqual(["OK"], [r["response"] for r in self.validate(value)])

    def test_invalid(self):
        for value in ("0", "-1", "100000", "abc", "000001", "1²", "١٢"):
            with self.subTest(value=value):
                results = self.validate(value)
                self.assertEqual(["ERROR"], [r["response"] for r in results])

    def test_message(self):
        result = self.validate("abc")[0]
        self.assertEqual("/article/front/article-meta/article-id", result["xpath"])
        self.assertEqual(
            'Line 2: The content "abc" of <article-id pub-id-type="other"> is not a number '
            "from 1 to 99999, with up to 5 digits",
            result["message"],
        )
        self.assertEqual(
            'Correct "abc" with a number from 1 to 99999, with up to 5 digits. '
            'Example: <article-id pub-id-type="other">00012</article-id>',
            result["advice"],
        )

    def test_message_is_translated(self):
        # caso da revisão do #1586: a descrição do formato também é traduzida
        cases = (
            (
                "pt_BR",
                'Linha 2: O conteúdo "abc" de <article-id pub-id-type="other"> não é um '
                "número de 1 a 99999, com até 5 dígitos",
                'Corrija "abc" com um número de 1 a 99999, com até 5 dígitos. '
                'Exemplo: <article-id pub-id-type="other">00012</article-id>',
            ),
            (
                "es",
                'Línea 2: El contenido "abc" de <article-id pub-id-type="other"> no es un '
                "número de 1 a 99999, con hasta 5 dígitos",
                'Corrija "abc" con un número de 1 a 99999, con hasta 5 dígitos. '
                'Ejemplo: <article-id pub-id-type="other">00012</article-id>',
            ),
        )
        for locale, message, advice in cases:
            with self.subTest(locale=locale):
                def run():
                    i18n.set_locale(locale)
                    return self.validate("abc")[0]

                result = Context().run(run)
                self.assertEqual(message, result["message"])
                self.assertEqual(advice, result["advice"])

    def test_superscript_digit_is_format_error_and_doi_is_validated(self):
        # caso da revisão do #1586: "1²" (isdigit aceita "²", int não)
        xmltree = etree.fromstring(
            '<article article-type="research-article" xml:lang="en">\n'
            "  <front>\n"
            "    <article-meta>\n"
            '      <article-id pub-id-type="other">1²</article-id>\n'
            '      <article-id pub-id-type="doi">10.1590/0103-5053.20140192</article-id>\n'
            "    </article-meta>\n"
            "  </front>\n"
            "</article>"
        )
        results = list(xml_validations.validate_article_ids(xmltree, get_default_rules()))
        order = results[0]
        self.assertEqual("table of contents article order", order["title"])
        self.assertEqual("CRITICAL", order["response"])
        self.assertEqual(4, order["line"])
        self.assertEqual(
            'Line 4: The content "1²" of <article-id pub-id-type="other"> is not a number '
            "from 1 to 99999, with up to 5 digits",
            order["message"],
        )
        self.assertEqual(
            'Correct "1²" with a number from 1 to 99999, with up to 5 digits. '
            'Example: <article-id pub-id-type="other">00012</article-id>',
            order["advice"],
        )
        # o grupo segue para as checagens de DOI
        self.assertIn("DOI", [r["title"] for r in results[1:]])

    def test_absent(self):
        self.assertEqual([], list(ArticleIdValidation(tree(), None).validate_article_id_other()))

    def test_custom_error_level(self):
        results = self.validate("abc", {"id_other_error_level": "CRITICAL"})
        self.assertEqual(["CRITICAL"], [r["response"] for r in results])


class JATSAndDTDVersionValidationTest(unittest.TestCase):
    def validate(self, attribs, params=None):
        return list(JATSAndDTDVersionValidation(tree(attribs), params).validate())

    def test_valid(self):
        results = self.validate('specific-use="sps-1.10" dtd-version="1.3"')
        self.assertEqual(["OK"], [r["response"] for r in results])
        self.assertEqual("/article", results[0]["xpath"])

    def test_incompatible(self):
        result = self.validate('specific-use="sps-1.9" dtd-version="1.3"')[0]
        self.assertEqual("CRITICAL", result["response"])
        self.assertEqual(
            'Line 1: In <article specific-use="sps-1.9" dtd-version="1.3">, the JATS version '
            'dtd-version="1.3" is not compatible with the SPS version specific-use="sps-1.9"',
            result["message"],
        )
        self.assertEqual(
            'For specific-use="sps-1.9", use dtd-version with one of the values: 1.1',
            result["advice"],
        )

    def test_invalid_sps_version(self):
        result = self.validate('specific-use="sps-9.9" dtd-version="1.1"')[0]
        self.assertIn('"sps-9.9" is not a valid SPS version', result["message"])
        self.assertIn("sps-1.1, sps-1.2", result["advice"])
        self.assertNotIn("[", result["advice"])

    def test_missing_sps_version(self):
        result = self.validate('dtd-version="1.1"')[0]
        self.assertEqual(
            'Add the SPS version to <article dtd-version="1.1">. Example: <article specific-use="sps-1.10">',
            result["advice"],
        )

    def test_missing_jats_version(self):
        result = self.validate('specific-use="sps-1.10"')[0]
        self.assertEqual(
            'Add the JATS version to <article specific-use="sps-1.10">. For sps-1.10, use one of: '
            '1.1, 1.2, 1.3. Example: <article dtd-version="1.3">',
            result["advice"],
        )

    def test_custom_error_level(self):
        results = self.validate(
            'specific-use="sps-1.9" dtd-version="1.3"', {"jats_and_dtd_version_error_level": "ERROR"}
        )
        self.assertEqual(["ERROR"], [r["response"] for r in results])


class SPSVersionIsCurrentTest(unittest.TestCase):
    def validate(self, specific_use, params=None):
        return list(
            JATSAndDTDVersionValidation(
                tree(f'specific-use="{specific_use}" dtd-version="1.1"'), params
            ).validate_sps_version_is_current()
        )

    def test_current(self):
        self.assertEqual(["OK"], [r["response"] for r in self.validate("sps-1.10")])
        self.assertEqual(["OK"], [r["response"] for r in self.validate("sps-1.10.1")])

    def test_previous(self):
        result = self.validate("sps-1.9")[0]
        self.assertEqual("WARNING", result["response"])
        self.assertEqual(
            'Line 1: <article specific-use="sps-1.9" dtd-version="1.1"> uses sps-1.9, an earlier SPS version',
            result["message"],
        )

    def test_outdated(self):
        self.assertEqual(["ERROR"], [r["response"] for r in self.validate("sps-1.8")])

    def test_no_result_for_invalid_or_later(self):
        self.assertEqual([], self.validate("xxx"))
        self.assertEqual([], self.validate("sps-1.11"))

    def test_sps_version_number(self):
        self.assertEqual((1, 10), sps_version_number("sps-1.10"))
        self.assertEqual((1, 10), sps_version_number("sps-1.10.2"))
        self.assertIsNone(sps_version_number(None))


if __name__ == "__main__":
    unittest.main()
