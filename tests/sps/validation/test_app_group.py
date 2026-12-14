import unittest

from lxml import etree

from packtools.sps.validation.app_group import AppValidation
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("app_group")


def validate(back, sub_articles="", article_type="research-article", rules=None):
    xml = (
        f'<article article-type="{article_type}" xml:lang="en">\n'
        "<body><p>Text</p></body>\n"
        f"<back>{back}</back>\n"
        f"{sub_articles}"
        "</article>"
    )
    return list(AppValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


APP = '<app id="app1"><label>Appendix 1</label><p>Text</p></app>'


class AppTest(unittest.TestCase):
    def test_valid(self):
        results = validate(f"<app-group>{APP}</app-group>")
        self.assertEqual([], problems(results))
        self.assertEqual(
            ["<app-group> wrapper required", "<app> @id attribute", "<app> <label> element"],
            [r["title"] for r in results],
        )
        self.assertEqual("/article/back/app-group/app", results[0]["xpath"])
        self.assertEqual("article", results[0]["parent"])

    def test_missing_id(self):
        results = problems(validate("<app-group><app><label>Appendix 1</label></app></app-group>"))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["app_id_error_level"], results[0]["response"])
        self.assertEqual("Line 3: <app> does not have the attribute @id", results[0]["message"])
        self.assertEqual('Add the attribute @id to <app>. Example: <app id="app1">', results[0]["advice"])

    def test_missing_label(self):
        results = problems(validate('<app-group><app id="app1"><p>Text</p></app></app-group>'))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["app_label_error_level"], results[0]["response"])
        self.assertEqual("/article/back/app-group/app", results[0]["xpath"])
        self.assertEqual('Line 3: <app id="app1"> does not have <label>', results[0]["message"])
        self.assertEqual('Add <label>Appendix 1</label> inside <app id="app1">', results[0]["advice"])

    def test_empty_label(self):
        # XML da revisão do #1576
        results = problems(validate('<app-group>\n<app id="app1"><label/><p>...</p></app></app-group>'))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["app_label_error_level"], results[0]["response"])
        self.assertEqual("<app> <label> element", results[0]["title"])
        self.assertEqual("/article/back/app-group/app/label", results[0]["xpath"])
        self.assertEqual(4, results[0]["line"])
        self.assertEqual("Line 4: <label> is empty", results[0]["message"])
        self.assertEqual(
            "Write the content of <label>. Example: <label>Appendix 1</label>", results[0]["advice"]
        )

    def test_blank_label(self):
        results = problems(validate('<app-group><app id="app1"><label>  </label></app></app-group>'))
        self.assertEqual(["Line 3: <label> is empty"], [r["message"] for r in results])

    def test_missing_id_and_label_has_no_none_in_message(self):
        results = problems(validate("<app-group><app><p>Text</p></app></app-group>"))
        self.assertEqual(2, len(results))
        for result in results:
            self.assertNotIn("None", result["message"] + result["advice"])
            self.assertNotIn("?", result["advice"])


class AppGroupTest(unittest.TestCase):
    def test_app_outside_app_group(self):
        results = problems(validate(APP))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["app_group_wrapper_error_level"], result["response"])
        self.assertEqual("/article/back/app", result["xpath"])
        self.assertEqual("/article/back", result["related"][0]["xpath"])
        self.assertEqual(
            'Line 3: <app id="app1"> is inside <back>, but every <app> must be inside '
            "<app-group>, even if there is only one",
            result["message"],
        )
        self.assertEqual(
            'Put <app id="app1"> inside <app-group>. Example: <app-group><app id="app1">'
            "<label>Appendix 1</label>...</app></app-group>",
            result["advice"],
        )

    def test_more_than_one_app_group(self):
        results = problems(
            validate(
                f"<app-group>{APP}</app-group>\n"
                '<app-group><app id="app2"><label>Appendix 2</label></app></app-group>'
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("Single <app-group> allowed", result["title"])
        self.assertEqual("/article/back/app-group[2]", result["xpath"])
        self.assertEqual("/article/back/app-group[1]", result["related"][0]["xpath"])
        self.assertEqual("Line 4: <back> has 2 <app-group>, but only one is allowed", result["message"])

    def test_one_app_group_in_article_and_one_in_each_sub_article(self):
        sub_article = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt">'
            '<back><app-group><app id="app1-pt"><label>Apêndice 1</label></app></app-group></back>'
            '<sub-article id="s2" xml:lang="es">'
            '<back><app-group><app id="app1-es"><label>Apéndice 1</label></app></app-group></back>'
            "</sub-article></sub-article>"
        )
        results = validate(f"<app-group>{APP}</app-group>", sub_articles=sub_article)
        self.assertEqual([], problems(results))
        # cada <app> uma vez, inclusive o do <sub-article> aninhado
        apps = [r for r in results if r["title"] == "<app> @id attribute"]
        self.assertEqual(
            [("article", None), ("sub-article", "s1"), ("sub-article", "s2")],
            [(r["parent"], r["parent_id"]) for r in apps],
        )


class AppPresenceTest(unittest.TestCase):
    def test_no_app_by_default(self):
        self.assertEqual([], validate(""))

    def test_no_app_when_required(self):
        results = validate("", rules={"article_types_requires": ["research-article"]})
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["app_existence_error_level"], results[0]["response"])
        self.assertEqual("/article", results[0]["xpath"])
        self.assertEqual(
            'Line 1: <article article-type="research-article" xml:lang="en"> has no <app>, '
            "but documents of type research-article usually have appendices",
            results[0]["message"],
        )

    def test_rules_are_not_changed(self):
        rules = {"article_types_requires": ["research-article"]}
        validate("", rules=rules)
        self.assertEqual({"article_types_requires": ["research-article"]}, rules)


if __name__ == "__main__":
    unittest.main()
