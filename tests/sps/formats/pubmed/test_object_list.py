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

    def test_without_english_keywords(self):
        self.assertEqual("<Article/>", object_list(PT_KWD))

    def test_without_keywords(self):
        self.assertEqual("<Article/>", object_list("<front><article-meta/></front>"))


FUNDING = (
    "<front><article-meta><funding-group>"
    "<award-group><funding-source>FUNCAP</funding-source>"
    "<award-id>PBI3-0139</award-id><award-id>BP4-0172</award-id></award-group>"
    "<award-group><funding-source>CNPq</funding-source><funding-source>CAPES</funding-source>"
    "<award-id>123</award-id></award-group>"
    "<award-group><funding-source>FAPESP</funding-source></award-group>"
    "</funding-group></article-meta></front>"
)


class GrantTest(unittest.TestCase):
    def test_grants_with_one_funding_source(self):
        self.assertEqual(
            "<Article><ObjectList>"
            '<Object Type="grant"><Param Name="id">PBI3-0139</Param><Param Name="grantor">FUNCAP</Param></Object>'
            '<Object Type="grant"><Param Name="id">BP4-0172</Param><Param Name="grantor">FUNCAP</Param></Object>'
            "</ObjectList></Article>",
            object_list(FUNDING),
        )

    def test_grants_after_keywords_without_repetition(self):
        self.assertEqual(
            "<Article><ObjectList>"
            '<Object Type="keyword"><Param Name="value">Dissection</Param></Object>'
            '<Object Type="grant"><Param Name="id">PBI3-0139</Param><Param Name="grantor">FUNCAP</Param></Object>'
            '<Object Type="grant"><Param Name="id">BP4-0172</Param><Param Name="grantor">FUNCAP</Param></Object>'
            "</ObjectList></Article>",
            object_list(
                FUNDING.replace("<funding-group>", '<kwd-group xml:lang="en"><kwd>Dissection</kwd></kwd-group><funding-group>')
                + '<sub-article article-type="translation" xml:lang="en"><front-stub>'
                + FUNDING.split("<article-meta>")[1].split("</article-meta>")[0]
                + "</front-stub></sub-article>"
            ),
        )

    def test_without_award_id(self):
        self.assertEqual(
            "<Article/>",
            object_list(
                "<front><article-meta><funding-group><award-group><funding-source>FAPESP</funding-source>"
                "</award-group></funding-group></article-meta></front>"
            ),
        )
