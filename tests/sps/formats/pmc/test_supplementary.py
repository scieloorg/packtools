import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.supplementary import xml_pmc_supplementary

NS = 'xmlns:xlink="http://www.w3.org/1999/xlink"'


def convert(xml):
    xml_tree = ET.fromstring(f"<article {NS}>{xml}</article>")
    xml_pmc_supplementary(xml_tree)
    return ET.tostring(xml_tree, encoding="unicode")[len(f"<article {NS}>"):-len("</article>")]


class PmcSupplementaryTest(unittest.TestCase):
    def test_loose_text_goes_to_caption_and_file_to_media(self):
        self.assertEqual(
            convert(
                '<supplementary-material id="s1" mimetype="application" mime-subtype="pdf" xlink:href="s1.pdf">'
                'Table S1 - Specialists.</supplementary-material>'
            ),
            '<supplementary-material id="s1" mimetype="application" mime-subtype="pdf" xlink:href="s1.pdf">'
            '<caption><p>Table S1 - Specialists.</p></caption>'
            '<media xlink:href="s1.pdf" mimetype="application" mime-subtype="pdf"/></supplementary-material>',
        )

    def test_existing_media_is_kept(self):
        xml = (
            '<supplementary-material xlink:href="s1.mp4"><label>S1</label>'
            '<media xlink:href="s1.mp4" mimetype="video" mime-subtype="mp4"/></supplementary-material>'
        )
        self.assertEqual(convert(xml), xml)
