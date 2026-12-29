import unittest

from lxml import etree

from packtools.sps.models.app_group import App, XmlAppGroup

XML = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">'
    "<back><app-group>"
    '<app id="app1"><label>Apêndice 1</label><graphic xlink:href="a.jpg"/></app>'
    '<app id="app2"><label>Apêndice 2</label><caption><title>Vídeo</title></caption>'
    '<media mimetype="video" mime-subtype="mp4" xlink:href="v.mp4"><label>Vídeo 1</label></media></app>'
    "</app-group></back>"
    '<sub-article article-type="translation" id="t1" xml:lang="en">'
    '<back><app-group><app id="app3"><label>Appendix 1</label></app></app-group></back>'
    "</sub-article>"
    "</article>"
)


class AppTest(unittest.TestCase):
    def setUp(self):
        self.xmltree = etree.fromstring(XML)

    def test_app_with_graphic(self):
        data = App(self.xmltree.find(".//app")).data
        self.assertEqual(
            {k: data[k] for k in ("label", "caption", "attrib", "id", "media")},
            {"label": "Apêndice 1", "caption": None, "attrib": None, "id": "app1", "media": []},
        )
        self.assertEqual(
            [(g["tag"], g["xlink_href"], g["parent_tag"], g["parent_label"]) for g in data["graphics"]],
            [("graphic", "a.jpg", "app", "Apêndice 1")],
        )

    def test_app_with_media(self):
        data = App(self.xmltree.xpath(".//app")[1]).data
        self.assertEqual((data["id"], data["caption"], data["graphics"]), ("app2", "Vídeo", []))
        self.assertEqual(
            [(m["tag"], m["mimetype"], m["label"], m["parent_caption_title"]) for m in data["media"]],
            [("media", "video", "Vídeo 1", "Vídeo")],
        )

    def test_xml_app_group(self):
        items = list(XmlAppGroup(self.xmltree).data)
        self.assertEqual(
            [(i["id"], i["label"], i["parent"], i["parent_id"], i["parent_lang"]) for i in items],
            [
                ("app1", "Apêndice 1", "article", None, "pt"),
                ("app2", "Apêndice 2", "article", None, "pt"),
                ("app3", "Appendix 1", "sub-article", "t1", "en"),
            ],
        )

    def test_without_back(self):
        self.assertEqual(list(XmlAppGroup(etree.fromstring("<article/>")).data), [])


if __name__ == "__main__":
    unittest.main()
