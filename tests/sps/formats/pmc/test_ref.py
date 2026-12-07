import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.ref import xml_pmc_ref


def convert(ref):
    xml_tree = ET.fromstring(f"<article><back><ref-list>{ref}</ref-list></back></article>")
    xml_pmc_ref(xml_tree)
    return ET.tostring(xml_tree.find(".//ref"), encoding="unicode")


MIXED = '<mixed-citation>1. Tran B. Smoking. Drug Alcohol Depend. 2015;150:85-91.</mixed-citation>'
ELEMENT = (
    '<element-citation publication-type="journal">'
    '<person-group person-group-type="author"><name><surname>Tran</surname><given-names>B</given-names></name></person-group>'
    '<article-title>Smoking</article-title><source>Drug Alcohol Depend.</source><year>2015</year>'
    '</element-citation>'
)


class PmcRefTest(unittest.TestCase):
    def test_both_citations_go_to_citation_alternatives(self):
        self.assertEqual(
            convert(f'<ref id="B1"><label>1.</label>{MIXED}{ELEMENT}</ref>'),
            f'<ref id="B1"><label>1.</label><citation-alternatives>{ELEMENT}{MIXED}</citation-alternatives></ref>',
        )

    def test_punctuation_is_removed_from_element_citation(self):
        obtained = convert(
            '<ref id="B1"><element-citation publication-type="journal">'
            '<person-group person-group-type="author">'
            '<name><surname>Tran</surname></name>, <name><surname>Jorm</surname></name>.</person-group>'
            '<source>Drug</source>; <year>2015</year>.</element-citation></ref>'
        )
        self.assertEqual(
            obtained,
            '<ref id="B1"><element-citation publication-type="journal">'
            '<person-group person-group-type="author">'
            '<name><surname>Tran</surname></name><name><surname>Jorm</surname></name></person-group>'
            '<source>Drug</source><year>2015</year></element-citation></ref>',
        )

    def test_comment_text_is_kept(self):
        xml = (
            '<ref id="B1"><element-citation publication-type="webpage"><source>S</source>'
            '<comment>Disponível em: <ext-link ext-link-type="uri">http://x.org</ext-link></comment>'
            '</element-citation></ref>'
        )
        self.assertEqual(convert(xml), xml)

    def test_single_citation_is_kept(self):
        for xml in (
            f'<ref id="B1">{MIXED}</ref>',
            f'<ref id="B1">{ELEMENT}</ref>',
        ):
            with self.subTest(xml=xml):
                self.assertEqual(convert(xml), xml)

    def test_person_group_text_without_names_is_kept(self):
        xml = (
            '<ref id="B1"><element-citation publication-type="book">'
            '<person-group person-group-type="editor">Gorenstein C, Andrade LHSG</person-group>'
            '<source>Escalas</source></element-citation></ref>'
        )
        self.assertEqual(convert(xml), xml)
