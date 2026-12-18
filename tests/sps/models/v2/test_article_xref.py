from unittest import TestCase
from lxml import etree

from packtools.sps.models.v2.article_xref import element_data, xref_data
from packtools.sps.validation.models.article_xref import XMLCrossReference


XML_AFF = """
<article>
    <article-meta>
        <p><xref ref-type="aff" rid="aff1">1</xref></p>
        <aff id="aff1">
            <p>affiliation</p>
        </aff>
    </article-meta>
</article>
"""


class XrefDataTest(TestCase):
    def test_xref_data(self):
        node = etree.fromstring(XML_AFF).xpath(".//xref")[0]
        data = xref_data(node)
        self.assertIn('<xref ref-type="aff" rid="aff1">1</xref>', data.pop("xml"))
        self.assertDictEqual(
            data,
            {
                "ref-type": "aff",
                "rid": "aff1",
                "elem_name": "aff",
                "elem_xml": '<aff id="aff1">',
                "tag_and_attribs": '<xref ref-type="aff" rid="aff1">',
                "has_text_content": True,
            },
        )

    def test_xref_data_maps_ref_type_to_element_name(self):
        node = etree.fromstring('<xref ref-type="table"/>')
        data = xref_data(node)
        self.assertEqual(data["elem_name"], "table-wrap")
        self.assertEqual(data["elem_xml"], "<table-wrap>")
        self.assertFalse(data["has_text_content"])


class ElementDataTest(TestCase):
    def test_element_data(self):
        node = etree.fromstring(XML_AFF).xpath(".//aff")[0]
        self.assertDictEqual(
            element_data(node),
            {
                "tag": "aff",
                "id": "aff1",
                "xref_xml": '<xref ref-type="aff" rid="aff1">',
                "tag_and_attribs": '<aff id="aff1">',
            },
        )

    def test_element_data_maps_element_name_to_ref_type(self):
        node = etree.fromstring("<ref/>")
        self.assertEqual(element_data(node)["xref_xml"], '<xref ref-type="bibr">')


class XMLCrossReferenceTest(TestCase):
    def setUp(self):
        self.xml_tree = etree.fromstring(
            """
            <article xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML"
                     dtd-version="1.1" specific-use="sps-1.9" article-type="research-article" xml:lang="en">
                <front>
                    <article-meta>
                        <p><xref ref-type="aff" rid="aff1">1</xref></p>
                        <aff id="aff1"><p>affiliation</p></aff>
                        <aff id="aff2"><p>affiliation</p></aff>
                        <p><xref ref-type="fig" rid="fig1">2</xref></p>
                        <fig id="fig1"><p>figure</p></fig>
                        <p><xref ref-type="table" rid="table1">3</xref></p>
                        <table id="table1"><p>table</p></table>
                    </article-meta>
                </front>
                <sub-article article-type="translation" xml:lang="es">
                    <front-stub>
                        <contrib-group>
                            <contrib contrib-type="author">
                                <name>
                                    <surname>García</surname>
                                    <given-names>Juan</given-names>
                                </name>
                                <xref ref-type="aff" rid="aff2">2</xref>
                            </contrib>
                        </contrib-group>
                        <aff id="aff3"><institution>Universidad Ejemplo</institution></aff>
                        <aff id="aff4"><institution>Universidad Ejemplo</institution></aff>
                    </front-stub>
                </sub-article>
            </article>
            """
        )
        self.xref = XMLCrossReference(self.xml_tree)

    def test_elems_by_id(self):
        results = self.xref.elems_by_id(element_name="aff")
        self.assertEqual(len(results), 4)
        self.assertIn("aff1", results)
        self.assertIn("aff2", results)
        self.assertIn("aff3", results)
        self.assertIn("aff4", results)

    def test_xrefs_by_rid(self):
        results = self.xref.xrefs_by_rid()
        self.assertEqual(len(results), 4)
        self.assertIn("aff1", results)
        self.assertIn("aff2", results)
        self.assertIn("fig1", results)
        self.assertIn("table1", results)
        self.assertEqual(results["aff1"][0]["ref-type"], "aff")
        self.assertEqual(results["fig1"][0]["ref-type"], "fig")


class XMLCrossReferenceSubArticleContextTest(TestCase):
    def setUp(self):
        xml_tree = etree.fromstring(
            """
            <article article-type="research-article" xml:lang="en">
                <front>
                    <article-meta>
                        <author-notes><corresp id="c1">Main</corresp></author-notes>
                    </article-meta>
                </front>
                <sub-article article-type="translation" id="s1" xml:lang="pt">
                    <front-stub>
                        <author-notes><corresp id="c2">Translation</corresp></author-notes>
                    </front-stub>
                    <sub-article article-type="reviewer-report" id="r1" xml:lang="pt">
                        <front-stub>
                            <author-notes><corresp id="c3">Report</corresp></author-notes>
                        </front-stub>
                    </sub-article>
                </sub-article>
            </article>
            """
        )
        self.xref = XMLCrossReference(xml_tree)

    def test_elems_by_id_returns_each_element_only_in_its_own_context(self):
        results = self.xref.elems_by_id(element_name="corresp")

        contexts = {
            elem_id: [(item["parent"], item["parent_id"]) for item in items]
            for elem_id, items in results.items()
        }
        self.assertEqual(
            contexts,
            {
                "c1": [("article", None)],
                "c2": [("sub-article", "s1")],
                "c3": [("sub-article", "r1")],
            },
        )

    def test_elems_by_id_returns_sub_article_in_the_context_that_contains_it(self):
        results = self.xref.elems_by_id(element_name="sub-article")

        contexts = {
            elem_id: [(item["parent"], item["parent_id"]) for item in items]
            for elem_id, items in results.items()
        }
        self.assertEqual(
            contexts,
            {
                "s1": [("article", None)],
                "r1": [("sub-article", "s1")],
            },
        )
