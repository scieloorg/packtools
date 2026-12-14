import unittest

from lxml import etree

from packtools.sps.validation.visual_resource_base import extension, validate_xlink_href_file_extension
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("visual_resource_base", valid_extension=["jpg", "png"])


def node(xml):
    return etree.fromstring(
        f'<p xmlns:xlink="http://www.w3.org/1999/xlink">\n{xml}</p>'
    )[0]


class ExtensionTest(unittest.TestCase):
    def test_extension(self):
        self.assertEqual("jpg", extension("dir/a.JPG"))
        self.assertEqual("", extension("a"))
        self.assertEqual("", extension(None))


class XlinkHrefTest(unittest.TestCase):
    def test_missing(self):
        response = validate_xlink_href_file_extension(node("<graphic/>"), RULES, example='<graphic xlink:href="a.jpg"/>')
        self.assertEqual(RULES["xlink_href_error_level"], response["response"])
        self.assertEqual(2, response["line"])
        self.assertEqual("Line 2: <graphic> does not have the attribute @xlink:href", response["message"])
        self.assertEqual(
            'Add the attribute @xlink:href to <graphic>. Example: <graphic xlink:href="a.jpg"/>',
            response["advice"],
        )

    def test_extension_is_case_insensitive(self):
        response = validate_xlink_href_file_extension(node('<graphic xlink:href="a.JPG"/>'), RULES, example="x")
        self.assertEqual("OK", response["response"])

    def test_extension_not_accepted(self):
        response = validate_xlink_href_file_extension(node('<graphic xlink:href="a.gif"/>'), RULES, example='<graphic xlink:href="a.jpg"/>')
        self.assertEqual(RULES["xlink_href_error_level"], response["response"])
        self.assertEqual(
            'Line 2: In <graphic xlink:href="a.gif">, the file "a.gif" does not have an accepted extension',
            response["message"],
        )
        self.assertEqual(
            "Use a file with one of the accepted extensions (jpg, png) and write its name "
            'with the extension in @xlink:href. Example: <graphic xlink:href="a.jpg"/>',
            response["advice"],
        )

    def test_without_extension(self):
        response = validate_xlink_href_file_extension(node('<graphic xlink:href="a"/>'), RULES, example="x")
        self.assertEqual(RULES["xlink_href_error_level"], response["response"])


if __name__ == "__main__":
    unittest.main()
