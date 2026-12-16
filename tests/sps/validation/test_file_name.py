import unittest
from unittest.mock import patch

from lxml import etree

from packtools.sps.validation.file_name import (
    XMLFileNameValidation,
    package_error_level,
    validate_package_file_names,
)
from packtools.sps.validation.xml_validations import validate_file_names
from packtools.sps.validation.xml_validator import validate_xml_content
from packtools.sps.validation.xml_validator_rules import group_rules
from tests.sps.validation.rules_for_tests import all_rules, rules as rules_for

RULES = rules_for("file_name")
LEVEL = RULES["file_name_error_level"]

PROBLEM = (
    'The file name "{}" does not follow SPS: underscores, dots, en dashes, '
    "em dashes, accents, spaces and special characters are not allowed"
)
FOLDER_PROBLEM = (
    'The folder name "{}" does not follow SPS: underscores, dots, en dashes, '
    "em dashes, accents, spaces and special characters are not allowed"
)


def article(body, sub_article=""):
    return etree.fromstring(
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="en">\n'
        f"<body>{body}</body>\n{sub_article}</article>"
    )


def validate(xmltree, params=None):
    return list(XMLFileNameValidation(xmltree, {**RULES, **(params or {})}).validate())


def summary(results):
    return [(r["title"], r["got_value"], r["response"]) for r in results]


class XlinkHrefFileNameTest(unittest.TestCase):
    def test_letters_numbers_and_hyphens_are_accepted(self):
        results = validate(article(
            '<graphic xlink:href="0103-2003-resr-64-e305708n-gf1.jpg"/>'
        ))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("OK", result["response"])
        self.assertEqual("file name", result["title"])
        self.assertEqual("graphic", result["item"])
        self.assertEqual("@xlink:href", result["sub_item"])
        self.assertEqual(
            "Line 2: Got 0103-2003-resr-64-e305708n-gf1.jpg, expected file name "
            "with only letters without accents, numbers and hyphens",
            result["message"],
        )
        self.assertIsNone(result["advice"])

    def test_underscore_is_critical(self):
        file_name = "0103-2003-resr-64-e305708n_gf1.jpg"
        result = validate(article(f'<graphic xlink:href="{file_name}"/>'))[0]
        self.assertEqual(LEVEL, result["response"])
        self.assertEqual(file_name, result["got_value"])
        self.assertEqual(2, result["line"])
        self.assertEqual("/article/body/graphic", result["xpath"])
        self.assertEqual(f'<graphic xlink:href="{file_name}">', result["xml"])
        self.assertEqual("article", result["parent"])
        self.assertEqual([], result["related"])
        self.assertEqual("Line 2: " + PROBLEM.format(file_name), result["message"])
        self.assertEqual(
            f'Rename "{file_name}" using only letters without accents, numbers '
            f'and hyphens, in the package and in @xlink:href of '
            f'<graphic xlink:href="{file_name}">. Not allowed: "_"',
            result["advice"],
        )

    def test_not_allowed_characters_are_critical_and_listed(self):
        cases = [
            ("0103-2003-resr-64-e 305708n-gf1.jpg", '" "'),
            ("0103-2003-resr-64-e305708n_gf1.jpg", '"_"'),
            ("2318-0889-tinf-33-e200068-gf01.thumbnail.jpg", '"."'),
            ("figura-ação.jpg", '"ç", "ã"'),
            ("0103-2003-resr-64–e305708n-gf1.jpg", '"–"'),
            ("0103-2003-resr-64—e305708n-gf1.jpg", '"—"'),
            (" 0103-2003-resr-64-e305708n-gf1.jpg", '" "'),
            ("0103-2003-resr-64-e305708n-gf1.jpg ", '" "'),
            ("0103-2003-resr-64-e305708n-gf1.", '"."'),
        ]
        for file_name, characters in cases:
            with self.subTest(file_name=file_name):
                results = validate(article(f'<graphic xlink:href="{file_name}"/>'))
                self.assertEqual(1, len(results))
                result = results[0]
                self.assertEqual(LEVEL, result["response"])
                self.assertEqual(file_name, result["got_value"])
                self.assertEqual(
                    "Line 2: " + PROBLEM.format(file_name), result["message"]
                )
                self.assertTrue(
                    result["advice"].startswith(f'Rename "{file_name}" '),
                    result["advice"],
                )
                self.assertTrue(
                    result["advice"].endswith(f". Not allowed: {characters}"),
                    result["advice"],
                )

    def test_href_with_only_spaces_is_critical(self):
        results = validate(article('<graphic xlink:href="   "/>'))
        self.assertEqual(LEVEL, results[0]["response"])
        self.assertEqual("   ", results[0]["got_value"])

    def test_all_file_elements_are_checked(self):
        tags = [
            "graphic",
            "inline-graphic",
            "media",
            "inline-media",
            "supplementary-material",
            "inline-supplementary-material",
        ]
        body = "".join(f'<{name} xlink:href="a_{name}.pdf"/>' for name in tags)
        results = validate(article(body))
        self.assertEqual(tags, [result["item"] for result in results])
        self.assertEqual({LEVEL}, {result["response"] for result in results})

    def test_graphic_inside_supplementary_material_is_checked_once(self):
        results = validate(article(
            '<supplementary-material xlink:href="suppl_1.pdf">'
            '<graphic xlink:href="gf_1.jpg"/></supplementary-material>'
        ))
        self.assertEqual(
            [
                ("file name", "suppl_1.pdf", LEVEL),
                ("file name", "gf_1.jpg", LEVEL),
            ],
            summary(results),
        )

    def test_urls_are_not_checked(self):
        body = (
            '<media xlink:href="https://example.org/video_1.mp4"/>'
            '<media xlink:href="www.example.org/video_1.mp4"/>'
            '<media xlink:href="//cdn.example.org/video_1.mp4"/>'
        )
        self.assertEqual([], validate(article(body)))

    def test_element_without_xlink_href_is_not_checked(self):
        self.assertEqual([], validate(article("<graphic/>")))

    def test_folder_and_file_of_a_path_are_checked_separately(self):
        body = (
            '<graphic xlink:href="imagens/figura-1.jpg"/>'
            '<graphic xlink:href="imagens/figura-2.jpg"/>'
            '<graphic xlink:href="pasta.errada/figura_3.jpg"/>'
        )
        results = validate(article(body))
        self.assertEqual(
            [
                ("folder name", "imagens", "OK"),
                ("file name", "figura-1.jpg", "OK"),
                ("file name", "figura-2.jpg", "OK"),
                ("folder name", "pasta.errada", LEVEL),
                ("file name", "figura_3.jpg", LEVEL),
            ],
            summary(results),
        )
        folder = results[3]
        self.assertEqual(
            "Line 2: " + FOLDER_PROBLEM.format("pasta.errada"), folder["message"]
        )
        self.assertEqual(
            'Rename "pasta.errada" using only letters without accents, numbers '
            "and hyphens, in the package and in @xlink:href of "
            '<graphic xlink:href="pasta.errada/figura_3.jpg">. Not allowed: "."',
            folder["advice"],
        )

    def test_file_in_sub_article_has_sub_article_as_parent(self):
        sub_article = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt">'
            '<body><graphic xlink:href="gf_1.jpg"/></body></sub-article>'
        )
        results = validate(article("", sub_article))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("sub-article", result["parent"])
        self.assertEqual("s1", result["parent_id"])
        self.assertEqual("pt", result["parent_lang"])
        self.assertEqual("translation", result["parent_article_type"])
        self.assertEqual(3, result["line"])
        self.assertEqual("/article/sub-article/body/graphic", result["xpath"])

    def test_nested_sub_article_is_checked_once(self):
        sub_article = (
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
            '<body><p>x</p></body>'
            '<sub-article article-type="translation" id="s2" xml:lang="pt">'
            '<body><graphic xlink:href="gf_1.jpg"/></body></sub-article>'
            "</sub-article>"
        )
        results = validate(article("", sub_article))
        self.assertEqual(1, len(results))
        self.assertEqual("s2", results[0]["parent_id"])

    def test_error_level_can_be_given(self):
        results = validate(
            article('<graphic xlink:href="gf_1.jpg"/>'),
            {"file_name_error_level": "ERROR"},
        )
        self.assertEqual("ERROR", results[0]["response"])

    def test_default_rules_make_it_critical(self):
        xmltree = article('<graphic xlink:href="gf_1.jpg"/>')
        results = list(validate_file_names(xmltree, all_rules()))
        self.assertEqual(LEVEL, results[0]["response"])

    def test_file_name_group_in_xml_validator(self):
        xmltree = article('<graphic xlink:href="gf_1.jpg"/>')
        groups = {
            group["group"]: group["items"]
            for group in validate_xml_content(xmltree, all_rules())
        }
        self.assertIn("file name", groups)
        self.assertEqual(
            [("file name", "gf_1.jpg", LEVEL)], summary(groups["file name"])
        )


class PackageFileNamesTest(unittest.TestCase):
    def responses(self, paths, **kwargs):
        kwargs.setdefault("error_level", LEVEL)
        return summary(validate_package_file_names(paths, **kwargs))

    def test_each_package_file_name_is_checked(self):
        self.assertEqual(
            [
                ("file name", "0103-2003-resr-64-e 305708n.zip", LEVEL),
                ("file name", "0103-2003-resr-64-e305708n.xml", "OK"),
                ("file name", "0103-2003-resr-64-e305708n-pt.pdf", "OK"),
                ("file name", "0103-2003-resr-64-e305708n_en.pdf", LEVEL),
            ],
            self.responses([
                "0103-2003-resr-64-e 305708n.zip",
                "0103-2003-resr-64-e305708n.xml",
                "0103-2003-resr-64-e305708n-pt.pdf",
                "0103-2003-resr-64-e305708n_en.pdf",
            ]),
        )

    def test_package_result_has_no_xml_node(self):
        result = next(validate_package_file_names(["0103-2003-resr-64-e 305708n.zip"], LEVEL))
        self.assertEqual(
            {
                "title": "file name",
                "parent": None,
                "parent_id": None,
                "parent_article_type": None,
                "parent_lang": None,
                "item": "package",
                "sub_item": None,
                "validation_type": "format",
                "response": LEVEL,
                "error_level": LEVEL,
                "expected_value": (
                    "file name with only letters without accents, numbers and hyphens"
                ),
                "got_value": "0103-2003-resr-64-e 305708n.zip",
                "message": PROBLEM.format("0103-2003-resr-64-e 305708n.zip"),
                "advice": (
                    'Rename "0103-2003-resr-64-e 305708n.zip" using only letters '
                    'without accents, numbers and hyphens. Not allowed: " "'
                ),
                "guide": None,
                "xpath": None,
                "line": None,
                "xml": None,
                "related": [],
            },
            result,
        )

    def test_valid_package_file_name(self):
        result = next(validate_package_file_names(["artigo.xml"], LEVEL))
        self.assertEqual("OK", result["response"])
        self.assertEqual(
            "Got artigo.xml, expected file name with only letters without "
            "accents, numbers and hyphens",
            result["message"],
        )
        self.assertIsNone(result["advice"])

    def test_folders_in_the_path_are_checked_once(self):
        self.assertEqual(
            [
                ("folder name", "pasta_errada", LEVEL),
                ("file name", "artigo.xml", "OK"),
                ("file name", "artigo.pdf", "OK"),
                ("folder name", "pasta errada", LEVEL),
                ("file name", "artigo.pdf", "OK"),
            ],
            self.responses([
                "pasta_errada/artigo.xml",
                "pasta_errada/artigo.pdf",
                "pasta errada/artigo.pdf",
            ]),
        )

    def test_dot_is_not_allowed_in_folder_name(self):
        self.assertEqual(
            [("folder name", "pasta.errada", LEVEL)],
            self.responses(["pasta.errada/"]),
        )
        self.assertEqual(
            [
                ("folder name", "pasta-certa", "OK"),
                ("folder name", "sub.pasta", LEVEL),
            ],
            self.responses(["pasta-certa/sub.pasta/"]),
        )

    def test_dot_at_the_end_of_a_file_name_is_not_allowed(self):
        self.assertEqual(
            [("file name", "artigo.", LEVEL)],
            self.responses(["artigo."]),
        )

    def test_name_without_slash_is_a_file(self):
        self.assertEqual(
            [("file name", "pasta.errada", "OK")],
            self.responses(["pasta.errada"]),
        )

    def test_folder_message_and_advice(self):
        result = next(validate_package_file_names(["pasta errada/"], LEVEL))
        self.assertEqual(FOLDER_PROBLEM.format("pasta errada"), result["message"])
        self.assertEqual(
            'Rename "pasta errada" using only letters without accents, numbers '
            'and hyphens. Not allowed: " "',
            result["advice"],
        )

    def test_error_level_can_be_given(self):
        self.assertEqual(
            [("file name", "a_b.xml", "ERROR")],
            self.responses(["a_b.xml"], error_level="ERROR"),
        )

    def test_error_level_comes_from_rules_json(self):
        # revisão do #1650: o nível do pacote segue file_name_rules.json,
        # como o de @xlink:href
        rules = {"file_name_rules": {"file_name_error_level": "WARNING"}}
        with patch(
            "packtools.sps.validation.file_name.get_group_rules", return_value=rules
        ) as rules_of_group:
            self.assertEqual(
                [("file name", "a_b.xml", "WARNING")],
                summary(validate_package_file_names(["a_b.xml"])),
            )
        rules_of_group.assert_called_with("file_name")

    def test_default_error_level_is_the_json_one(self):
        self.assertEqual(
            group_rules("file_name")["file_name_error_level"], package_error_level()
        )


if __name__ == "__main__":
    unittest.main()
