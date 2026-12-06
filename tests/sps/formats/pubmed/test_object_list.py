import unittest

from lxml import etree as ET

from packtools.sps.formats.pubmed.object_list import add_object_list


def object_list(content):
    xml_tree = ET.fromstring(f'<article article-type="letter" xml:lang="pt">{content}</article>')
    xml_pubmed = ET.Element("Article")
    add_object_list(xml_pubmed, xml_tree)
    return ET.tostring(xml_pubmed, encoding="unicode")


PT_KWD = (
    '<front><article-meta><kwd-group xml:lang="pt">'
    "<kwd>Dissecção das Artérias</kwd><kwd>Síndrome Coronariana Aguda</kwd>"
    "</kwd-group></article-meta></front>"
)


class AddObjectListTest(unittest.TestCase):
    def test_english_keywords(self):
        self.assertEqual(
            "<Article><ObjectList>"
            '<Object Type="keyword"><Param Name="value">Arteries Dissection</Param></Object>'
            '<Object Type="keyword"><Param Name="value">Acute Coronary Syndrome</Param></Object>'
            "</ObjectList></Article>",
            object_list(
                PT_KWD
                + '<sub-article article-type="translation" id="TRen" xml:lang="en"><front-stub>'
                '<kwd-group xml:lang="en"><kwd>Arteries Dissection</kwd>'
                "<kwd>Acute <italic>Coronary</italic> Syndrome</kwd></kwd-group>"
                "</front-stub></sub-article>"
            ),
        )

    def test_without_english_keywords_object_list_is_empty(self):
        self.assertEqual("<Article><ObjectList/></Article>", object_list(PT_KWD))

    def test_without_keywords(self):
        self.assertEqual("<Article/>", object_list("<front><article-meta/></front>"))
