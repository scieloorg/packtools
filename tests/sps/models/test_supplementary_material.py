import unittest

from lxml import etree

from packtools.sps.models.supplementary_material import (
    SupplementaryMaterial,
    XmlSupplementaryMaterials,
)

XML = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">'
    "<body>"
    '<sec sec-type="supplementary-material">'
    '<supplementary-material id="s1"><label>Material 1</label><caption><title>Vídeo</title></caption>'
    '<media id="m1" mimetype="video" mime-subtype="mp4" xlink:href="v.mp4"/></supplementary-material>'
    "</sec>"
    "</body>"
    "<back>"
    '<supplementary-material id="s2"><label>Material 2</label><graphic id="g1" xlink:href="a.jpg"/></supplementary-material>'
    '<supplementary-material id="s3"/>'
    "</back>"
    '<sub-article article-type="translation" id="t1" xml:lang="en">'
    '<body><sec sec-type="other"><supplementary-material id="s4"><media xlink:href="d.pdf"/></supplementary-material></sec></body>'
    "</sub-article>"
    "</article>"
)


class SupplementaryMaterialTest(unittest.TestCase):
    def setUp(self):
        self.xmltree = etree.fromstring(XML)

    def node(self, id_):
        return self.xmltree.xpath(f".//supplementary-material[@id='{id_}']")[0]

    def test_with_media(self):
        data = SupplementaryMaterial(self.node("s1")).data
        expected = {
            "tag": "media",
            "xlink_href": "v.mp4",
            "mimetype": "video",
            "mime_subtype": "mp4",
            "parent_tag": "supplementary-material",
            "parent_label": "Material 1",
            "parent_caption_title": "Vídeo",
            "label": "Material 1",
            "caption": "Vídeo",
            "attrib": None,
            "id": "s1",
            "parent_suppl_mat": "sec",
            "sec_type": "supplementary-material",
            "visual_elem": "media",
        }
        self.assertEqual({k: data[k] for k in expected}, expected)

    def test_with_graphic(self):
        data = SupplementaryMaterial(self.node("s2")).data
        self.assertEqual(
            (data["tag"], data["xlink_href"], data["id"], data["parent_suppl_mat"], data["sec_type"], data["visual_elem"]),
            ("graphic", "a.jpg", "s2", "back", None, "graphic"),
        )

    def test_without_visual_elem(self):
        self.assertEqual(
            SupplementaryMaterial(self.node("s3")).data,
            {
                "label": None,
                "caption": None,
                "attrib": None,
                "id": "s3",
                "parent_suppl_mat": "back",
                "sec_type": None,
                "visual_elem": None,
            },
        )

    def test_items(self):
        items = list(XmlSupplementaryMaterials(self.xmltree).items)
        self.assertEqual(
            [(i["id"], i["parent"], i["parent_id"], i["parent_lang"], i["sec_type"]) for i in items],
            [
                ("s1", "article", None, "pt", "supplementary-material"),
                ("s2", "article", None, "pt", None),
                ("s3", "article", None, "pt", None),
                ("s4", "sub-article", "t1", "en", "other"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
