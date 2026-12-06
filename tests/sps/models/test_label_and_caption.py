from unittest import TestCase

from lxml import etree

from packtools.sps.models.label_and_caption import LabelAndCaption


class LabelAndCaptionTest(TestCase):
    def test_data(self):
        node = etree.fromstring(
            "<fig><label>Fig 1</label><caption><title>Mapa</title> <p>do Brasil</p></caption>"
            "<attrib>Fonte: IBGE</attrib></fig>"
        )
        self.assertEqual(
            {"label": "Fig 1", "caption": "Mapa do Brasil", "attrib": "Fonte: IBGE"},
            LabelAndCaption(node).data,
        )

    def test_missing(self):
        self.assertEqual(
            {"label": None, "caption": None, "attrib": None},
            LabelAndCaption(etree.fromstring("<fig/>")).data,
        )
