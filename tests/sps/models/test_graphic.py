import unittest

from lxml import etree

from packtools.sps.models.graphic import Graphic, InlineGraphic, XmlGraphic
from packtools.sps.models.visual_resource_base import XmlVisualResource

XML = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">'
    "<body>"
    '<fig id="f1"><label>Figura 1</label><graphic id="g1" xlink:href="a.jpg"><alt-text>Alt</alt-text></graphic></fig>'
    '<p><inline-graphic xlink:href="b.gif"/></p>'
    "</body>"
    '<sub-article article-type="translation" id="s1" xml:lang="en">'
    '<body><graphic id="g2" xlink:href="c.jpg"/></body>'
    "</sub-article>"
    "</article>"
)


class TestGraphic(unittest.TestCase):
    def setUp(self):
        self.xmltree = etree.fromstring(XML)

    def test_graphic_data(self):
        graphic = Graphic(self.xmltree.find(".//graphic"))
        self.assertEqual(graphic.node.get("id"), "g1")
        self.assertEqual(
            graphic.data,
            {
                "tag": "graphic",
                "xlink_href": "a.jpg",
                "id": "g1",
                "xml": '<graphic xmlns:xlink="http://www.w3.org/1999/xlink" id="g1" xlink:href="a.jpg"><alt-text>Alt</alt-text></graphic>',
                "xref_sec_rid": None,
                "long_desc_count": 0,
                "alt_text": "Alt",
                "alt_text_content_type": None,
                "alt_text_xml": "<alt-text>Alt</alt-text>",
                "parent_tag": "fig",
                "parent_label": "Figura 1",
                "parent_caption_title": None,
            },
        )

    def test_inline_graphic_data(self):
        data = InlineGraphic(self.xmltree.find(".//inline-graphic")).data
        self.assertEqual(data["tag"], "inline-graphic")
        self.assertEqual(data["xlink_href"], "b.gif")
        self.assertIsNone(data["id"])
        self.assertEqual(data["parent_tag"], "p")

    def test_xml_graphic(self):
        items = list(XmlGraphic(self.xmltree).data)
        self.assertEqual(
            [(i["tag"], i["xlink_href"], i["parent"], i["parent_id"], i["parent_lang"]) for i in items],
            [
                ("graphic", "a.jpg", "article", None, "pt"),
                ("inline-graphic", "b.gif", "article", None, "pt"),
                ("graphic", "c.jpg", "sub-article", "s1", "en"),
            ],
        )

    def test_xml_graphic_without_graphics(self):
        self.assertEqual(list(XmlGraphic(etree.fromstring("<article/>")).data), [])

    def test_core_subclasses(self):
        # core/xmlsps.py: subclasses de Graphic, InlineGraphic e XmlGraphic
        class GraphicWithNode(Graphic):
            @property
            def data(self):
                data = super().data
                data["node"] = self.node
                return data

        class InlineGraphicWithNode(InlineGraphic):
            @property
            def data(self):
                data = super().data
                data["node"] = self.node
                return data

        class XmlGraphicWithNode(XmlGraphic):
            def __init__(self, xmltree):
                resource_types = [
                    ("graphic", GraphicWithNode),
                    ("inline-graphic", InlineGraphicWithNode),
                ]
                XmlVisualResource.__init__(self, xmltree, resource_types=resource_types)

        items = list(XmlGraphicWithNode(self.xmltree).data)
        self.assertEqual(
            [(i.get("tag"), i.get("parent_lang"), i.get("node").tag) for i in items],
            [("graphic", "pt", "graphic"), ("inline-graphic", "pt", "inline-graphic"), ("graphic", "en", "graphic")],
        )
        self.assertTrue(any(a.tag == "fig" for a in items[0]["node"].iterancestors()))


if __name__ == "__main__":
    unittest.main()
