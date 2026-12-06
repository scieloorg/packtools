import unittest

from lxml import etree

from packtools.sps.models.media import InlineMedia, Media, XmlMedias

XML = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">'
    "<body>"
    '<sec><media id="m1" mimetype="video" mime-subtype="mp4" xlink:href="v.mp4">'
    "<label>Vídeo 1</label><caption><title>Título</title></caption><attrib>Autor</attrib>"
    "</media></sec>"
    '<p><inline-media mimetype="audio" mime-subtype="mp3" xlink:href="a.mp3"/></p>'
    '<supplementary-material id="s1"><media id="m2" mimetype="application" mime-subtype="pdf" xlink:href="d.pdf"/></supplementary-material>'
    "</body>"
    '<sub-article article-type="translation" id="t1" xml:lang="en">'
    '<body><sec><media id="m3" mimetype="video" mime-subtype="mp4" xlink:href="e.mp4"/></sec></body>'
    "</sub-article>"
    "</article>"
)


class TestMedia(unittest.TestCase):
    def setUp(self):
        self.xmltree = etree.fromstring(XML)

    def test_media_data(self):
        data = Media(self.xmltree.find(".//media")).data
        self.assertTrue(data.pop("xml").startswith('<media xmlns:xlink="http://www.w3.org/1999/xlink" id="m1"'))
        self.assertEqual(
            data,
            {
                "tag": "media",
                "xlink_href": "v.mp4",
                "id": "m1",
                "xref_sec_rid": None,
                "long_desc_count": 0,
                "parent_tag": "sec",
                "parent_label": None,
                "parent_caption_title": None,
                "mimetype": "video",
                "mime_subtype": "mp4",
                "label": "Vídeo 1",
                "caption": "Título",
                "attrib": "Autor",
            },
        )

    def test_inline_media_data(self):
        data = InlineMedia(self.xmltree.find(".//inline-media")).data
        self.assertEqual(
            (data["tag"], data["xlink_href"], data["mimetype"], data["mime_subtype"]),
            ("inline-media", "a.mp3", "audio", "mp3"),
        )
        self.assertNotIn("label", data)

    def test_xml_medias_skips_supplementary_material(self):
        items = list(XmlMedias(self.xmltree).data)
        self.assertEqual(
            [(i["tag"], i["id"], i["parent"], i["parent_lang"]) for i in items],
            [
                ("media", "m1", "article", "pt"),
                ("inline-media", None, "article", "pt"),
                ("media", "m3", "sub-article", "en"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
