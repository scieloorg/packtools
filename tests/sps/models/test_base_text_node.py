from unittest import TestCase

from lxml import etree

from packtools.sps.models.base_text_node import BaseTextNode, text_item

NODE = etree.fromstring("<title>Um <italic>título</italic></title>")


class TextItemTest(TestCase):
    def test_text_item(self):
        item = text_item(NODE, "pt", tags_to_convert_to_html={"italic": "i"})
        self.assertEqual("pt", item["lang"])
        self.assertEqual("Um título", item["plain_text"])
        self.assertEqual("Um <i>título</i>", item["html_text"])

    def test_none_node(self):
        self.assertEqual({"lang": "en", "plain_text": "", "html_text": None}, text_item(None, "en"))


class BaseTextNodeTest(TestCase):
    def test_configure_changes_html_text(self):
        node = BaseTextNode(NODE, "pt")
        node.configure(tags_to_convert_to_html={"italic": "i"})
        self.assertEqual("Um <i>título</i>", node.html_text)
        self.assertEqual("Um título", node.plain_text)
        self.assertEqual(
            text_item(NODE, "pt", tags_to_convert_to_html={"italic": "i"}), node.item
        )

    def test_params_in_constructor(self):
        node = BaseTextNode(NODE, "pt", tags_to_convert_to_html={"italic": "em"})
        self.assertEqual("Um <em>título</em>", node.item["html_text"])
