import unittest

from lxml import etree

from packtools.sps.models.accessibility_data import (
    AccessibilityData,
    transcript,
    transcripts,
)

XML = """
<body xmlns:xlink="http://www.w3.org/1999/xlink">
  <fig id="f1">
    <label>Figura 1</label>
    <caption><title>Título</title></caption>
    <graphic xlink:href="a.jpg">
      <alt-text>Texto alternativo</alt-text>
      <long-desc content-type="machine-generated">Descrição longa</long-desc>
    </graphic>
  </fig>
  <media mimetype="video" mime-subtype="mp4" xlink:href="v.mp4">
    <alt-text content-type="machine-generated">Vídeo</alt-text>
    <xref ref-type="sec" rid="TR1"/>
  </media>
  <sec sec-type="transcript" id="TR1">
    <speech><speaker>Gabriel</speaker><p>Olá, este é um vídeo.</p></speech>
    <speech><speaker>Denise</speaker><p>Sim.</p></speech>
  </sec>
</body>
"""


class TestAccessibilityData(unittest.TestCase):
    def setUp(self):
        self.root = etree.fromstring(XML)
        self.graphic = self.root.find(".//graphic")
        self.media = self.root.find(".//media")

    def test_graphic_data(self):
        self.assertEqual(
            AccessibilityData(self.graphic).data,
            {
                "tag": "graphic",
                "xref_sec_rid": None,
                "long_desc_count": 1,
                "long_desc": "Descrição longa",
                "long_desc_content_type": "machine-generated",
                "long_desc_xml": '<long-desc content-type="machine-generated">Descrição longa</long-desc>',
                "alt_text": "Texto alternativo",
                "alt_text_content_type": None,
                "alt_text_xml": "<alt-text>Texto alternativo</alt-text>",
                "parent_tag": "fig",
                "parent_label": "Figura 1",
                "parent_caption_title": "Título",
            },
        )

    def test_media_with_transcript(self):
        model = AccessibilityData(self.media)
        self.assertEqual(model.xref_sec_rid, "TR1")
        model.transcript = transcripts(self.root)[model.xref_sec_rid]
        data = model.data
        self.assertEqual(data["tag"], "media")
        self.assertEqual(data["mimetype"], "video")
        self.assertEqual(data["mime_subtype"], "mp4")
        self.assertEqual(data["long_desc_count"], 0)
        self.assertNotIn("long_desc", data)
        self.assertEqual(
            data["alt_text_xml"],
            '<alt-text content-type="machine-generated">Vídeo</alt-text>',
        )
        self.assertEqual(data["transcript"], "Gabriel Olá, este é um vídeo. Denise Sim.")
        self.assertEqual(
            data["speakers"],
            [
                {"speaker": "Gabriel", "speech": "Olá, este é um vídeo."},
                {"speaker": "Denise", "speech": "Sim."},
            ],
        )

    def test_without_parent(self):
        data = AccessibilityData(etree.fromstring("<graphic/>")).data
        self.assertEqual(data, {"tag": "graphic", "xref_sec_rid": None, "long_desc_count": 0})

    def test_empty_transcript(self):
        node = etree.fromstring('<sec sec-type="transcript" id="T"> </sec>')
        self.assertEqual(transcript(node), {"transcript": None, "speakers": []})

    def test_xml_accessibility_data_keeps_media_tag(self):
        # a transcrição não sobrescreve mais "tag" (antes virava "sec")
        from packtools.sps.validation.models.accessibility_data import XMLAccessibilityData

        items = list(XMLAccessibilityData(self.root).data)
        self.assertEqual([i["tag"] for i in items], ["graphic", "media"])
        self.assertEqual(items[1]["transcript"], "Gabriel Olá, este é um vídeo. Denise Sim.")


if __name__ == "__main__":
    unittest.main()
