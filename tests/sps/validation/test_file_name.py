import unittest

from lxml import etree

from packtools.sps.validation.file_name import (
    XMLFileNameValidation,
    validate_package_file_names,
)
from packtools.sps.validation.xml_validations import validate_file_names
from packtools.sps.validation.xml_validator_rules import get_default_rules

PARAMS = {"file_name_error_level": "CRITICAL"}


def article(body, sub_article=""):
    return etree.fromstring(
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="en">'
        f"<body>{body}</body>{sub_article}</article>"
    )


def validate(xmltree):
    validator = XMLFileNameValidation(xmltree, PARAMS)
    return list(validator.validate_xlink_href_has_only_allowed_characters())


class XlinkHrefFileNameTest(unittest.TestCase):
    def test_letters_numbers_and_hyphens_are_accepted(self):
        results = validate(article(
            '<graphic xlink:href="0103-2003-resr-64-e305708n-gf1.jpg"/>'
        ))
        self.assertEqual(1, len(results))
        self.assertEqual("OK", results[0]["response"])
        self.assertIsNone(results[0]["adv_text"])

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
                self.assertEqual("CRITICAL", results[0]["response"])
                self.assertEqual(file_name, results[0]["got_value"])
                self.assertEqual(
                    {"file_name": file_name, "characters": characters},
                    results[0]["adv_params"],
                )

    def test_href_with_only_spaces_is_critical(self):
        results = validate(article('<graphic xlink:href="   "/>'))
        self.assertEqual("CRITICAL", results[0]["response"])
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
        body = "".join(f'<{tag} xlink:href="a_{tag}.pdf"/>' for tag in tags)
        results = validate(article(body))
        self.assertEqual(tags, [result["item"] for result in results])
        self.assertEqual({"CRITICAL"}, {result["response"] for result in results})

    def test_urls_are_not_checked(self):
        body = (
            '<media xlink:href="https://example.org/video_1.mp4"/>'
            '<media xlink:href="www.example.org/video_1.mp4"/>'
            '<media xlink:href="//cdn.example.org/video_1.mp4"/>'
        )
        self.assertEqual([], validate(article(body)))

    def test_folder_and_file_of_a_path_are_checked_separately(self):
        body = (
            '<graphic xlink:href="imagens/figura-1.jpg"/>'
            '<graphic xlink:href="imagens/figura-2.jpg"/>'
            '<graphic xlink:href="pasta.errada/figura_3.jpg"/>'
        )
        self.assertEqual(
            [
                ("folder name", "imagens", "OK"),
                ("file name", "figura-1.jpg", "OK"),
                ("file name", "figura-2.jpg", "OK"),
                ("folder name", "pasta.errada", "CRITICAL"),
                ("file name", "figura_3.jpg", "CRITICAL"),
            ],
            [
                (result["title"], result["got_value"], result["response"])
                for result in validate(article(body))
            ],
        )

    def test_file_in_sub_article_has_sub_article_as_parent(self):
        sub_article = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt">'
            '<body><graphic xlink:href="gf_1.jpg"/></body></sub-article>'
        )
        results = validate(article("", sub_article))
        self.assertEqual("sub-article", results[0]["parent"])
        self.assertEqual("s1", results[0]["parent_id"])
        self.assertEqual("pt", results[0]["parent_lang"])

    def test_default_rules_make_it_critical(self):
        xmltree = article('<graphic xlink:href="gf_1.jpg"/>')
        results = list(validate_file_names(xmltree, get_default_rules()))
        self.assertEqual("CRITICAL", results[0]["response"])


class PackageFileNamesTest(unittest.TestCase):
    def responses(self, paths):
        return [
            (result["title"], result["got_value"], result["response"])
            for result in validate_package_file_names(paths)
        ]

    def test_each_package_file_name_is_checked(self):
        self.assertEqual(
            [
                ("file name", "0103-2003-resr-64-e 305708n.zip", "CRITICAL"),
                ("file name", "0103-2003-resr-64-e305708n.xml", "OK"),
                ("file name", "0103-2003-resr-64-e305708n-pt.pdf", "OK"),
                ("file name", "0103-2003-resr-64-e305708n_en.pdf", "CRITICAL"),
            ],
            self.responses([
                "0103-2003-resr-64-e 305708n.zip",
                "0103-2003-resr-64-e305708n.xml",
                "0103-2003-resr-64-e305708n-pt.pdf",
                "0103-2003-resr-64-e305708n_en.pdf",
            ]),
        )

    def test_folders_in_the_path_are_checked_once(self):
        self.assertEqual(
            [
                ("folder name", "pasta_errada", "CRITICAL"),
                ("file name", "artigo.xml", "OK"),
                ("file name", "artigo.pdf", "OK"),
                ("folder name", "pasta errada", "CRITICAL"),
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
            [("folder name", "pasta.errada", "CRITICAL")],
            self.responses(["pasta.errada/"]),
        )
        self.assertEqual(
            [("folder name", "pasta-certa", "OK"), ("folder name", "sub.pasta", "CRITICAL")],
            self.responses(["pasta-certa/sub.pasta/"]),
        )

    def test_dot_at_the_end_of_a_file_name_is_not_allowed(self):
        self.assertEqual(
            [("file name", "artigo.", "CRITICAL")],
            self.responses(["artigo."]),
        )

    def test_name_without_slash_is_a_file(self):
        self.assertEqual(
            [("file name", "pasta.errada", "OK")],
            self.responses(["pasta.errada"]),
        )

    def test_folder_advice_lists_the_characters(self):
        result = next(validate_package_file_names(["pasta errada/"]))
        self.assertEqual(
            {"file_name": "pasta errada", "characters": '" "'},
            result["adv_params"],
        )
        self.assertEqual({"folder_name": "pasta errada"}, result["msg_params"])

    def test_error_level_can_be_given(self):
        results = list(validate_package_file_names(["a_b.xml"], error_level="ERROR"))
        self.assertEqual("ERROR", results[0]["response"])


if __name__ == "__main__":
    unittest.main()
