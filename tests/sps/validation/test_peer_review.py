import unittest

from lxml import etree

from packtools.sps.validation import xml_validations
from packtools.sps.validation.peer_review import (
    PeerReviewValidation,
    XMLPeerReviewValidation,
)
from packtools.sps.validation.xml_validator_rules import group_rules
from tests.sps.validation.rules_for_tests import all_rules, rules as rules_for

RULES = rules_for("peer_review")


def custom_meta(name="peer-review-recommendation", value="accept"):
    name = f"<meta-name>{name}</meta-name>" if name is not None else ""
    value = f"<meta-value>{value}</meta-value>" if value is not None else ""
    return f"<custom-meta-group>\n<custom-meta>{name}{value}</custom-meta>\n</custom-meta-group>"


def reviewer_report_article(meta):
    return etree.fromstring(
        '<article article-type="reviewer-report" xml:lang="en">\n'
        "<front>\n<article-meta>\n"
        f"{meta}\n"
        "</article-meta>\n</front>\n</article>"
    )


def article_with_reports(sub_articles):
    return etree.fromstring(
        '<article article-type="research-article" xml:lang="pt">\n'
        f"<front><article-meta>{custom_meta(value='x')}</article-meta></front>\n"
        f"{sub_articles}"
        "</article>"
    )


def validate(xmltree, params=None):
    return list(XMLPeerReviewValidation(xmltree, {**RULES, **(params or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


class CustomMetaTest(unittest.TestCase):
    def test_valid(self):
        results = validate(reviewer_report_article(custom_meta()))
        self.assertEqual([], problems(results))
        self.assertEqual(
            [
                "Review recommendation name",
                "Review recommendation value",
                "Review recommendation value list",
            ],
            [r["title"] for r in results],
        )

    def test_missing_meta_name(self):
        results = problems(validate(reviewer_report_article(custom_meta(name=None))))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["meta_name_error_level"], result["response"])
        self.assertEqual(
            "/article/front/article-meta/custom-meta-group/custom-meta", result["xpath"]
        )
        self.assertEqual(5, result["line"])
        self.assertEqual("Line 5: <custom-meta> does not have <meta-name>", result["message"])
        self.assertEqual(
            "Add <meta-name>peer-review-recommendation</meta-name> inside <custom-meta>",
            result["advice"],
        )

    def test_empty_meta_value(self):
        results = problems(validate(reviewer_report_article(custom_meta(value=""))))
        self.assertEqual(1, len(results))
        self.assertEqual("Review recommendation value", results[0]["title"])
        self.assertEqual(
            "Add <meta-value>accept</meta-value> inside <custom-meta>", results[0]["advice"]
        )

    def test_value_not_in_list(self):
        results = problems(validate(reviewer_report_article(custom_meta(value="ok"))))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["meta_value_list_error_level"], result["response"])
        self.assertEqual(
            "/article/front/article-meta/custom-meta-group/custom-meta/meta-value",
            result["xpath"],
        )
        self.assertEqual('Line 5: The content "ok" of <meta-value> is not allowed', result["message"])

    def test_rules(self):
        params = {"meta_value_list_error_level": "INFO", "meta_value_list": ["ok"]}
        results = validate(reviewer_report_article(custom_meta(value="accept")), params)
        self.assertEqual(["INFO"], [r["response"] for r in problems(results)])


class DocumentsTest(unittest.TestCase):
    def test_only_reviewer_reports_are_validated(self):
        # o <custom-meta> do research-article não é de parecer
        self.assertEqual([], validate(article_with_reports("")))

    def test_sub_articles_translations_and_nested(self):
        xmltree = article_with_reports(
            '<sub-article article-type="reviewer-report" id="r1" xml:lang="pt">\n'
            f"<front-stub>{custom_meta(value='x1')}</front-stub>\n"
            '<sub-article article-type="translation" id="r1en" xml:lang="en">\n'
            f"<front-stub>{custom_meta(value='x2')}</front-stub>\n"
            "</sub-article>\n</sub-article>\n"
            '<sub-article article-type="translation" id="s1" xml:lang="en">\n'
            '<sub-article article-type="reviewer-report" id="r2" xml:lang="en">\n'
            f"<front-stub>{custom_meta(value='x3')}</front-stub>\n"
            "</sub-article>\n</sub-article>"
        )
        results = problems(validate(xmltree))
        self.assertEqual(
            ["r1", "r1en", "r2"], [r["parent_id"] for r in results]
        )
        self.assertEqual(
            [
                "/article/sub-article[1]/front-stub/custom-meta-group/custom-meta/meta-value",
                "/article/sub-article[1]/sub-article/front-stub/custom-meta-group/custom-meta/meta-value",
                "/article/sub-article[2]/sub-article/front-stub/custom-meta-group/custom-meta/meta-value",
            ],
            [r["xpath"] for r in results],
        )
        self.assertEqual("sub-article", results[0]["parent"])

    def test_reviewer_report_translation_inside_article_translation(self):
        # revisão do #1594 (estrutura de 2176-4573-bak-21-02-e70143.xml): s4,
        # dentro da tradução do artigo s3, traduz o parecer s1 e é validada
        # como parecer (xml_node.article_type, #1653)
        report = (
            '<sub-article article-type="reviewer-report" id="{id}" xml:lang="{lang}">\n'
            "<front-stub>{meta}</front-stub>\n</sub-article>\n"
        )
        xmltree = article_with_reports(
            report.format(id="s1", lang="pt", meta=custom_meta(value="revision"))
            + report.format(id="s2", lang="pt", meta=custom_meta(value="accept"))
            + '<sub-article article-type="translation" id="s3" xml:lang="en">\n'
            '<sub-article article-type="translation" id="s4" xml:lang="en">\n'
            f"<front-stub>{custom_meta(value='revisao')}</front-stub>\n"
            "</sub-article>\n"
            + report.format(id="s5", lang="en", meta=custom_meta(value="accept"))
            + "</sub-article>"
        )
        results = validate(xmltree)
        self.assertEqual(
            ["s1", "s2", "s4", "s5"], sorted({r["parent_id"] for r in results})
        )
        result = problems(results)[0]
        self.assertEqual(1, len(problems(results)))
        self.assertEqual("s4", result["parent_id"])
        self.assertEqual(RULES["meta_value_list_error_level"], result["response"])
        self.assertEqual(
            "/article/sub-article[3]/sub-article[1]/front-stub/custom-meta-group/custom-meta/meta-value",
            result["xpath"],
        )
        self.assertEqual(18, result["line"])
        self.assertEqual(
            'Line 18: The content "revisao" of <meta-value> is not allowed', result["message"]
        )
        self.assertEqual(
            'Replace "revisao" with one of the allowed values: revision, major-revision, '
            "minor-revision, reject, reject-with-resubmit, accept, formal-accept, accept-in-principle",
            result["advice"],
        )


    def test_peer_review_validation_without_params(self):
        # antes: PeerReviewValidation(node) sem params gerava KeyError
        node = reviewer_report_article(custom_meta(value="x"))
        results = list(PeerReviewValidation(node).validate())
        level = group_rules("peer_review")["meta_value_list_error_level"]
        self.assertTrue(all(r["response"] == level for r in problems(results)))

    def test_does_not_repeat_other_modules(self):
        # contribuidores, datas e related-article são validados em outros módulos
        xmltree = reviewer_report_article(
            '<contrib-group><contrib contrib-type="author"/></contrib-group>'
            + custom_meta()
        )
        titles = {r["title"] for r in validate(xmltree)}
        self.assertEqual(
            {
                "Review recommendation name",
                "Review recommendation value",
                "Review recommendation value list",
            },
            titles,
        )


class XMLValidationsTest(unittest.TestCase):
    def test_validate_peer_reviews_with_default_rules(self):
        params = all_rules()
        before = dict(params["peer_review_rules"])
        results = list(
            xml_validations.validate_peer_reviews(
                reviewer_report_article(custom_meta()), params
            )
        )
        self.assertEqual([], problems(results))
        self.assertEqual(before, params["peer_review_rules"])


if __name__ == "__main__":
    unittest.main()
