import unittest

from lxml import etree

from packtools.sps.models.fig import ArticleFigs, Fig

XML = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">'
    "<body>"
    '<fig id="f1" fig-type="map"><label>Figura 1</label><caption><title>Mapa</title></caption>'
    '<alternatives><graphic xlink:href="mapa.SVG"><alt-text>Alt</alt-text><long-desc>Longa</long-desc></graphic>'
    '<graphic xlink:href="mapa.png"/></alternatives><attrib>Fonte: IBGE</attrib></fig>'
    "</body>"
    '<sub-article article-type="reviewer-report" id="r1" xml:lang="pt">'
    '<body><fig id="f3"><label>Figura 3</label></fig></body>'
    "</sub-article>"
    '<sub-article article-type="translation" id="s1" xml:lang="en">'
    '<body><fig-group><fig id="f2" xml:lang="en"><graphic xlink:href="map.jpg"/></fig></fig-group></body>'
    "</sub-article>"
    "</article>"
)


class FigTest(unittest.TestCase):
    def setUp(self):
        self.xmltree = etree.fromstring(XML)

    def test_data(self):
        self.assertEqual(
            Fig(self.xmltree.find(".//fig")).data,
            {
                "alternative_parent": "fig",
                "id": "f1",
                "type": "map",
                "label": "Figura 1",
                "caption": "Mapa",
                "attrib": "Fonte: IBGE",
                "alternative_elements": ["graphic", "graphic"],
                "has_graphic": True,
                "graphic": "mapa.SVG",
                "graphic_is_in_alternatives": True,
                "file_extension": "svg",
                "graphic_alt_text": "Alt",
                "graphic_long_desc": "Longa",
                "xml_lang": None,
                "parent_name": "body",
            },
        )

    def test_data_without_graphic(self):
        data = Fig(self.xmltree.xpath(".//fig[@id='f3']")[0]).data
        self.assertEqual(
            {k: data[k] for k in ("has_graphic", "graphic", "graphic_is_in_alternatives", "file_extension",
                                  "graphic_alt_text", "alternative_elements", "caption")},
            {"has_graphic": False, "graphic": None, "graphic_is_in_alternatives": False,
             "file_extension": None, "graphic_alt_text": None, "alternative_elements": [], "caption": None},
        )

    def test_get_all_figs(self):
        # contrato (core): get_all_figs é propriedade iterável; lê parent_lang
        items = list(ArticleFigs(self.xmltree).get_all_figs)
        self.assertEqual(
            [(i["id"], i["parent"], i["parent_id"], i["parent_lang"], i["parent_article_type"]) for i in items],
            [
                ("f1", "article", None, "pt", "research-article"),
                ("f2", "sub-article", "s1", "en", "translation"),
                ("f3", "sub-article", "r1", "pt", "reviewer-report"),
            ],
        )
        self.assertEqual(items[1]["parent_name"], "fig-group")
        self.assertEqual(items[1]["xml_lang"], "en")

    def test_nested_sub_article_not_repeated(self):
        xml = (
            '<article xml:lang="pt"><sub-article article-type="translation" id="s1" xml:lang="en">'
            '<body><fig id="f1"/></body>'
            '<sub-article article-type="reviewer-report" id="s2" xml:lang="en"><body><fig id="f2"/></body></sub-article>'
            "</sub-article></article>"
        )
        items = list(ArticleFigs(etree.fromstring(xml)).get_all_figs)
        self.assertEqual([(i["id"], i["parent_id"]) for i in items], [("f1", "s1"), ("f2", "s2")])


if __name__ == "__main__":
    unittest.main()
