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


if __name__ == "__main__":
    unittest.main()
