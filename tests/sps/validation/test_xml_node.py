import unittest

from lxml import etree

from packtools.sps.validation import xml_node


XML = """<article xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">
<front><article-meta/></front>
<body>
<fig id="f1"/>
<p><mml:math/> tail</p>
<fig id="f2"/>
</body>
<sub-article article-type="translation" id="s1" xml:lang="en">
<front-stub/>
<body>
<fig id="f1en"/>
</body>
<sub-article article-type="reviewer-report" id="s2" xml:lang="en">
<body>
<fig id="f1rr"/>
</body>
</sub-article>
</sub-article>
<response response-type="reply" id="r1" xml:lang="pt">
<body><fig id="fr"/></body>
</response>
</article>
"""


class DocumentsTest(unittest.TestCase):
    def setUp(self):
        self.root = etree.fromstring(XML)

    def test_documents_accepts_tree_or_element(self):
        for xmltree in (self.root, self.root.getroottree()):
            self.assertEqual(
                ["article", "s1", "s2", "r1"],
                [d.get("id") or d.tag for d in xml_node.documents(xmltree)],
            )

    def test_own_excludes_nested_documents(self):
        self.assertEqual(
            [["f1", "f2"], ["f1en"], ["f1rr"], ["fr"]],
            [
                [fig.get("id") for fig in xml_node.own(doc, ".//fig")]
                for doc in xml_node.documents(self.root)
            ],
        )

    def test_metadata(self):
        article, s1, s2, _ = xml_node.documents(self.root)
        self.assertEqual("article-meta", xml_node.metadata(article).tag)
        self.assertEqual("front-stub", xml_node.metadata(s1).tag)
        self.assertIsNone(xml_node.metadata(s2))

    def test_translations(self):
        self.assertEqual(
            ["s1"], [t.get("id") for t in xml_node.translations(self.root)]
        )

    def test_article_type_of_translation_is_the_original_type(self):
        article, s1, s2, _ = xml_node.documents(self.root)
        self.assertEqual("research-article", xml_node.article_type(s1))
        self.assertEqual("reviewer-report", xml_node.article_type(s2))

    def test_article_type_of_translation_inside_translation(self):
        # tradução do parecer s1 dentro da tradução do artigo (s3), como em
        # 2176-4573-bak-21-02-e70143.xml
        root = etree.fromstring(
            '<article article-type="research-article" xml:lang="pt">'
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="pt"/>'
            '<sub-article article-type="reviewer-report" id="s2" xml:lang="pt"/>'
            '<sub-article article-type="translation" id="s3" xml:lang="en">'
            '<sub-article article-type="translation" id="s4" xml:lang="en"/>'
            '<sub-article article-type="reviewer-report" id="s5" xml:lang="en"/>'
            '<sub-article article-type="translation" id="s6" xml:lang="en"/>'
            '<sub-article article-type="translation" id="s7" xml:lang="en"/>'
            "</sub-article>"
            "</article>"
        )
        types = {
            d.get("id"): xml_node.article_type(d)
            for d in xml_node.documents(root)
            if d.get("id")
        }
        self.assertEqual("research-article", types["s3"])
        self.assertEqual("reviewer-report", types["s4"])
        self.assertEqual("reviewer-report", types["s5"])
        # a 2ª tradução dentro de s3 corresponde ao 2º sub-article do original
        self.assertEqual("reviewer-report", types["s6"])
        # s7 não tem correspondente no original: tipo desconhecido
        self.assertIsNone(types["s7"])

    def test_context(self):
        fig = self.root.xpath(".//fig[@id='f1rr']")[0]
        self.assertEqual(
            {
                "parent": "sub-article",
                "parent_id": "s2",
                "parent_article_type": "reviewer-report",
                "parent_lang": "en",
            },
            xml_node.context(fig),
        )


class LocationTest(unittest.TestCase):
    def setUp(self):
        self.root = etree.fromstring(XML)

    def test_location(self):
        fig = self.root.xpath(".//fig[@id='f2']")[0]
        self.assertEqual(
            {"xpath": "/article/body/fig[2]", "line": 6, "xml": '<fig id="f2">'},
            xml_node.location(fig),
        )

    def test_location_uses_prefixes(self):
        math = self.root.find(".//p")[0]
        self.assertEqual("/article/body/p/mml:math", xml_node.location(math)["xpath"])
        self.assertEqual("<mml:math>", xml_node.location(math)["xml"])

    def test_location_of_none(self):
        self.assertEqual(
            {"xpath": None, "line": None, "xml": None}, xml_node.location(None)
        )

    def test_start_tag_with_prefixed_and_escaped_attributes(self):
        node = etree.fromstring(
            '<graphic xmlns:xlink="http://www.w3.org/1999/xlink" '
            'xlink:href="a.jpg" xml:lang="en" title="a &amp; &quot;b&quot;"/>'
        )
        self.assertEqual(
            '<graphic xlink:href="a.jpg" xml:lang="en" title="a &amp; &quot;b&quot;">',
            xml_node.start_tag(node),
        )

    def test_get_attribute_with_prefix(self):
        node = etree.fromstring(
            '<graphic xmlns:xlink="http://www.w3.org/1999/xlink" '
            'xlink:href="a.jpg" xml:lang="en"/>'
        )
        self.assertEqual("a.jpg", xml_node.get_attribute(node, "xlink:href"))
        self.assertEqual("en", xml_node.get_attribute(node, "xml:lang"))

    def test_node_xml_excludes_tail(self):
        p = self.root.find(".//p")
        self.assertNotIn("tail", xml_node.node_xml(p[0]))

    def test_node_text(self):
        node = etree.fromstring("<title> A  <bold>b</bold>\n c </title>")
        self.assertEqual("A b c", xml_node.node_text(node))


FILE = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) Journal Publishing DTD v1.1 20151215//EN"\n'
    '  "https://jats.nlm.nih.gov/publishing/1.1/JATS-journalpublishing1.dtd">\n'
    '<article xmlns:xlink="http://www.w3.org/1999/xlink"\n'
    '  article-type="research-article">\n'
    "<body>\n"
    '<fig fig-type="photo"/>\n'
    "</body>\n"
    "</article>"
)


class WithFileLinesTest(unittest.TestCase):
    def setUp(self):
        from packtools.sps.pid_provider.xml_sps_lib import get_xml_with_pre

        self.get_xml_with_pre = get_xml_with_pre

    def test_lines_of_the_original_file(self):
        xml_with_pre = self.get_xml_with_pre(FILE)
        xmltree = xml_node.with_file_lines(xml_with_pre)
        self.assertIs(xml_with_pre.xmltree, xmltree)
        self.assertEqual(7, xmltree.find(".//fig").sourceline)
        self.assertEqual(6, xmltree.find("body").sourceline)

    def test_is_applied_once(self):
        xml_with_pre = self.get_xml_with_pre(FILE)
        xml_node.with_file_lines(xml_with_pre)
        xml_node.with_file_lines(xml_with_pre)
        self.assertEqual(7, xml_with_pre.xmltree.find(".//fig").sourceline)

    def test_without_declaration(self):
        xml_with_pre = self.get_xml_with_pre("<article>\n<body>\n<fig/></body></article>")
        self.assertEqual(3, xml_node.with_file_lines(xml_with_pre).find(".//fig").sourceline)

    def test_jats_namespace_removed(self):
        xml_with_pre = self.get_xml_with_pre(
            '<?xml version="1.0"?>\n'
            '<article xmlns="http://jats.nlm.nih.gov" article-type="research-article">\n'
            "<body>\n<fig/>\n</body>\n</article>"
        )
        self.assertEqual(4, xml_node.with_file_lines(xml_with_pre).find(".//fig").sourceline)

    def test_content_does_not_change(self):
        xml_with_pre = self.get_xml_with_pre(FILE)
        before = xml_with_pre.tostring()
        xml_node.with_file_lines(xml_with_pre)
        self.assertEqual(before, xml_with_pre.tostring())

    def test_result_reports_the_line_of_the_file(self):
        from packtools.sps.validation import checks

        xmltree = xml_node.with_file_lines(self.get_xml_with_pre(FILE))
        response = checks.required_attribute(xmltree.find(".//fig"), "id", "CRITICAL")
        self.assertEqual(7, response["line"])
        self.assertTrue(response["message"].startswith("Line 7: "))


if __name__ == "__main__":
    unittest.main()
