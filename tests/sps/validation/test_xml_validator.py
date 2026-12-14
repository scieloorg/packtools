import unittest
from unittest.mock import patch

from lxml import etree

from packtools.sps.validation import xml_validator
from packtools.sps.validation.xml_validator_rules import group_rules, unreported_error_levels


def items(*levels_and_responses):
    return [
        {"title": f"t{index}", "error_level": level, "response": response}
        for index, (level, response) in enumerate(levels_and_responses)
    ]


def results(group_items, params=None):
    content = [{"group": "g", "items": group_items}]
    with patch.object(xml_validator, "_validate_xml_content", return_value=content):
        return list(xml_validator.get_validation_results(etree.fromstring("<article/>"), params))


class UnreportedErrorLevelsTest(unittest.TestCase):
    def test_default_comes_from_error_level_rules_json(self):
        self.assertEqual(
            set(group_rules("error_level")["unreported_error_levels"]),
            unreported_error_levels(),
        )

    def test_params_have_priority(self):
        params = {"error_level_rules": {"unreported_error_levels": ["INFO"]}}
        self.assertEqual({"INFO"}, unreported_error_levels(params))

    def test_params_can_report_everything(self):
        params = {"error_level_rules": {"unreported_error_levels": []}}
        self.assertEqual(set(), unreported_error_levels(params))


def content(group_items, params=None):
    groups = [{"group": "g", "items": group_items}]
    with patch.object(xml_validator, "_validate_xml_content", return_value=groups):
        return [
            {**result, "items": list(result["items"])}
            for result in xml_validator.validate_xml_content(etree.fromstring("<article/>"), params)
        ]


class ValidateXmlContentTest(unittest.TestCase):
    # o Upload usa validate_xml_content: ele também não devolve os níveis
    # não reportados
    def test_unreported_level_is_left_out(self):
        params = {"error_level_rules": {"unreported_error_levels": ["IGNORED"]}}
        group_items = items(("IGNORED", "IGNORED"), ("IGNORED", "OK"), ("ERROR", "ERROR"))
        result = content(group_items, params)
        self.assertEqual("g", result[0]["group"])
        self.assertEqual(["t2"], [item["title"] for item in result[0]["items"]])

    def test_default_levels_come_from_error_level_rules_json(self):
        group_items = [
            {"title": level, "error_level": level, "response": level}
            for level in (*unreported_error_levels(), "ERROR")
        ]
        self.assertEqual(["ERROR"], [item["title"] for item in content(group_items)[0]["items"]])

    def test_real_xml_never_returns_unreported_levels(self):
        xml = etree.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" '
            'xml:lang="en"><front><article-meta/></front><body><sec><title>T</title>'
            '<fig id="f1"><graphic xlink:href="a.jpg"/></fig></sec></body></article>'
        )
        unreported = unreported_error_levels()
        for result in xml_validator.validate_xml_content(xml, {}):
            for item in result["items"]:
                if item:
                    self.assertNotIn(item.get("error_level"), unreported, item.get("title"))
                    self.assertNotIn(item.get("response"), unreported, item.get("title"))


class GetValidationResultsTest(unittest.TestCase):
    params = {"error_level_rules": {"unreported_error_levels": ["IGNORED"]}}

    def titles(self, group_items, params):
        return [item["title"] for item in results(group_items, params)]

    def test_unreported_level_is_left_out_even_when_ok(self):
        group_items = items(("IGNORED", "IGNORED"), ("IGNORED", "OK"), ("ERROR", "ERROR"), ("ERROR", "OK"))
        self.assertEqual(["t2", "t3"], self.titles(group_items, self.params))

    def test_levels_come_from_params(self):
        params = {"error_level_rules": {"unreported_error_levels": ["INFO"]}}
        group_items = items(("IGNORED", "IGNORED"), ("INFO", "INFO"), ("INFO", "OK"))
        self.assertEqual(["t0"], self.titles(group_items, params))

    def test_without_error_level_uses_response(self):
        group_items = [{"title": "t0", "response": "IGNORED"}, {"title": "t1", "response": "ERROR"}]
        self.assertEqual(["t1"], self.titles(group_items, self.params))

    def test_empty_items_are_left_out(self):
        self.assertEqual(["t0"], self.titles([None, *items(("ERROR", "ERROR"))], self.params))

    def test_group_is_added(self):
        self.assertEqual("g", results(items(("ERROR", "ERROR")), self.params)[0]["group"])


if __name__ == "__main__":
    unittest.main()
