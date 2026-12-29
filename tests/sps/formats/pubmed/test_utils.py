import unittest
from unittest.mock import Mock

from lxml import etree as ET

from packtools.sps.formats.pubmed.utils import add_formatted_text, add_pub_date, add_text, epub_status


def tostring(node):
    return ET.tostring(node, encoding="unicode")


class AddTextTest(unittest.TestCase):
    def test_adds_element_with_text_and_attributes(self):
        parent = ET.Element("Article")
        add_text(parent, "FirstPage", "e1", LZero="save")
        self.assertEqual('<Article><FirstPage LZero="save">e1</FirstPage></Article>', tostring(parent))

    def test_empty_text_is_kept(self):
        parent = ET.Element("Article")
        add_text(parent, "Volume", "")
        self.assertEqual("<Article><Volume></Volume></Article>", tostring(parent))

    def test_none_adds_nothing(self):
        parent = ET.Element("Article")
        add_text(parent, "Volume", None)
        self.assertEqual("<Article/>", tostring(parent))


class AddPubDateTest(unittest.TestCase):
    def test_complete_date(self):
        parent = ET.Element("History")
        add_pub_date(parent, {"year": "2023", "month": "01", "day": "06"}, "received")
        self.assertEqual(
            '<History><PubDate PubStatus="received">'
            "<Year>2023</Year><Month>01</Month><Day>06</Day>"
            "</PubDate></History>",
            tostring(parent),
        )

    def test_empty_parts_are_skipped(self):
        parent = ET.Element("History")
        add_pub_date(parent, {"year": "2023", "month": None, "day": ""}, "ecollection")
        self.assertEqual(
            '<History><PubDate PubStatus="ecollection"><Year>2023</Year></PubDate></History>',
            tostring(parent),
        )

    def test_season(self):
        parent = ET.Element("Journal")
        add_pub_date(parent, {"year": "2023", "season": "Jan-Mar"}, "ppublish")
        self.assertEqual(
            '<Journal><PubDate PubStatus="ppublish"><Year>2023</Year><Season>Jan-Mar</Season></PubDate></Journal>',
            tostring(parent),
        )


class EpubStatusTest(unittest.TestCase):
    def test_epublish_with_volume_or_issue(self):
        self.assertEqual("epublish", epub_status(Mock(volume="10", issue=None)))
        self.assertEqual("epublish", epub_status(Mock(volume=None, issue="2")))

    def test_aheadofprint_without_volume_and_issue(self):
        self.assertEqual("aheadofprint", epub_status(Mock(volume=None, issue=None)))


class AddFormattedTextTest(unittest.TestCase):
    def run_add(self, content):
        node = ET.fromstring(
            '<article-title xmlns:mml="http://www.w3.org/1998/Math/MathML" xml:lang="en">'
            f"{content}</article-title>"
        )
        parent = ET.Element("Article")
        add_formatted_text(parent, "ArticleTitle", node)
        return tostring(parent)

    def test_formatting_is_converted(self):
        self.assertEqual(
            "<Article><ArticleTitle><i>A</i> <b>B</b> <u>C</u> x<sup>2</sup> H<inf>2</inf>O</ArticleTitle></Article>",
            self.run_add("<italic>A</italic> <bold>B</bold> <underline>C</underline> x<sup>2</sup> H<sub>2</sub>O"),
        )

    def test_other_tags_keep_only_the_text(self):
        self.assertEqual(
            "<Article><ArticleTitle>A x B</ArticleTitle></Article>",
            self.run_add('A <mml:math><mml:mi>x</mml:mi></mml:math> <named-content content-type="t">B</named-content>'),
        )

    def test_footnote_xref_comments_and_empty_formatting_are_removed(self):
        self.assertEqual(
            "<Article><ArticleTitle>Title</ArticleTitle></Article>",
            self.run_add('Title<xref ref-type="fn" rid="fn1">*</xref><!-- c --><sup/>'),
        )

    def test_none_adds_nothing(self):
        parent = ET.Element("Article")
        add_formatted_text(parent, "ArticleTitle", None)
        self.assertEqual("<Article/>", tostring(parent))
