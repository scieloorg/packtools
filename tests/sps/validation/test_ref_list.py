"""
Testes da extração de dados de <ref> pelo model (packtools.sps.models.references).

A validação de <ref-list> e <ref> é testada em test_references.py.
"""
from unittest import TestCase

from lxml import etree


class ModelExtractRefListTest(TestCase):
    """Tests for model extraction of new ref-list data fields."""

    def test_ext_link_count_in_element_citation(self):
        xml = """
            <article xmlns:xlink="http://www.w3.org/1999/xlink"
            article-type="research-article" xml:lang="en">
            <front>
            <article-meta>
                <pub-date publication-format="electronic" date-type="pub">
                <year>2024</year>
                </pub-date>
            </article-meta>
            </front>
            <back>
            <ref-list>
                <ref id="B1">
                <mixed-citation>Ref text</mixed-citation>
                <element-citation publication-type="journal">
                <source>J</source>
                <year>2020</year>
                <ext-link ext-link-type="uri" xlink:href="http://example1.com">link1</ext-link>
                <ext-link ext-link-type="uri" xlink:href="http://example2.com">link2</ext-link>
                </element-citation>
                </ref>
            </ref-list>
            </back>
            </article>
        """
        from packtools.sps.models.references import XMLReferences
        xmltree = etree.fromstring(xml)
        refs = list(XMLReferences(xmltree).items)
        self.assertEqual(1, len(refs))
        self.assertEqual(2, refs[0]["ext_link_count_element_citation"])

    def test_ext_link_count_in_mixed_citation(self):
        xml = """
            <article xmlns:xlink="http://www.w3.org/1999/xlink"
            article-type="research-article" xml:lang="en">
            <front>
            <article-meta>
                <pub-date publication-format="electronic" date-type="pub">
                <year>2024</year>
                </pub-date>
            </article-meta>
            </front>
            <back>
            <ref-list>
                <ref id="B1">
                <mixed-citation>Text <ext-link ext-link-type="uri" xlink:href="http://a.com">a</ext-link> and <ext-link ext-link-type="uri" xlink:href="http://b.com">b</ext-link></mixed-citation>
                <element-citation publication-type="journal">
                <source>J</source>
                <year>2020</year>
                </element-citation>
                </ref>
            </ref-list>
            </back>
            </article>
        """
        from packtools.sps.models.references import XMLReferences
        xmltree = etree.fromstring(xml)
        refs = list(XMLReferences(xmltree).items)
        self.assertEqual(1, len(refs))
        self.assertEqual(2, refs[0]["ext_link_count_mixed_citation"])

    def test_date_in_citation_content_type(self):
        xml = """
            <article xmlns:xlink="http://www.w3.org/1999/xlink"
            article-type="research-article" xml:lang="en">
            <front>
            <article-meta>
                <pub-date publication-format="electronic" date-type="pub">
                <year>2024</year>
                </pub-date>
            </article-meta>
            </front>
            <back>
            <ref-list>
                <ref id="B1">
                <mixed-citation>Ref text</mixed-citation>
                <element-citation publication-type="webpage">
                <source>Site</source>
                <date-in-citation content-type="access-date">10 abr 2010</date-in-citation>
                </element-citation>
                </ref>
            </ref-list>
            </back>
            </article>
        """
        from packtools.sps.models.references import XMLReferences
        xmltree = etree.fromstring(xml)
        refs = list(XMLReferences(xmltree).items)
        self.assertEqual(1, len(refs))
        self.assertEqual("access-date", refs[0]["date_in_citation_content_type"])

    def test_names_without_surname(self):
        xml = """
            <article xmlns:xlink="http://www.w3.org/1999/xlink"
            article-type="research-article" xml:lang="en">
            <front>
            <article-meta>
                <pub-date publication-format="electronic" date-type="pub">
                <year>2024</year>
                </pub-date>
            </article-meta>
            </front>
            <back>
            <ref-list>
                <ref id="B1">
                <mixed-citation>Ref text</mixed-citation>
                <element-citation publication-type="journal">
                <person-group person-group-type="author">
                <name>
                <surname>Silva</surname>
                <given-names>J</given-names>
                </name>
                <name>
                <given-names>NoSurname</given-names>
                </name>
                </person-group>
                <source>J</source>
                <year>2020</year>
                </element-citation>
                </ref>
            </ref-list>
            </back>
            </article>
        """
        from packtools.sps.models.references import XMLReferences
        xmltree = etree.fromstring(xml)
        refs = list(XMLReferences(xmltree).items)
        self.assertEqual(1, len(refs))
        self.assertEqual(["NoSurname"], refs[0]["names_without_surname"])

    def test_has_element_citation_true(self):
        xml = """
            <article xmlns:xlink="http://www.w3.org/1999/xlink"
            article-type="research-article" xml:lang="en">
            <front>
            <article-meta>
                <pub-date publication-format="electronic" date-type="pub">
                <year>2024</year>
                </pub-date>
            </article-meta>
            </front>
            <back>
            <ref-list>
                <ref id="B1">
                <mixed-citation>Ref text</mixed-citation>
                <element-citation publication-type="journal">
                <source>J</source>
                <year>2020</year>
                </element-citation>
                </ref>
            </ref-list>
            </back>
            </article>
        """
        from packtools.sps.models.references import XMLReferences
        xmltree = etree.fromstring(xml)
        refs = list(XMLReferences(xmltree).items)
        self.assertEqual(1, len(refs))
        self.assertTrue(refs[0]["has_element_citation"])
