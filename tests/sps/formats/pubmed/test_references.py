import unittest

from lxml import etree as ET

from packtools.sps.formats.pubmed.references import add_reference_list


def ref(ref_id, mixed_citation, pub_ids=""):
    return (
        f'<ref id="{ref_id}"><mixed-citation>{mixed_citation}</mixed-citation>'
        f'<element-citation publication-type="journal"><source>Am Nat</source>{pub_ids}'
        "</element-citation></ref>"
    )


def reference_list(back):
    xml_tree = ET.fromstring(f'<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="en"><back>{back}</back></article>')
    xml_pubmed = ET.Element("Article")
    add_reference_list(xml_pubmed, xml_tree)
    return ET.tostring(xml_pubmed, encoding="unicode")


class AddReferenceListTest(unittest.TestCase):
    maxDiff = None

    def test_title_and_references_with_ids(self):
        self.assertEqual(
            "<Article><ReferenceList><Title>REFERENCES</Title>"
            "<Reference><Citation>1. ALLAN JD. Am Nat 110.</Citation>"
            '<ArticleIdList><ArticleId IdType="pubmed">00000000</ArticleId>'
            '<ArticleId IdType="pmcid">11111111</ArticleId></ArticleIdList></Reference>'
            "<Reference><Citation>2. Kwon JA. Yonsei Med J.</Citation></Reference>"
            "</ReferenceList></Article>",
            reference_list(
                "<ref-list><title>REFERENCES</title>"
                + ref(
                    "B1",
                    "1. ALLAN JD. Am Nat 110.",
                    '<pub-id pub-id-type="pmid">00000000</pub-id><pub-id pub-id-type="pmcid">11111111</pub-id>',
                )
                + ref("B2", "2. Kwon JA. Yonsei Med J.")
                + "</ref-list>"
            ),
        )

    def test_title_without_references(self):
        self.assertEqual(
            "<Article><ReferenceList><Title>REFERENCES</Title></ReferenceList></Article>",
            reference_list("<ref-list><title>REFERENCES</title></ref-list>"),
        )

    def test_references_without_title(self):
        self.assertEqual(
            "<Article><ReferenceList><Reference><Citation>B1. Ref.</Citation>"
            "</Reference></ReferenceList></Article>",
            reference_list("<ref-list>" + ref("B1", "B1. Ref.") + "</ref-list>"),
        )

    def test_nested_ref_list(self):
        self.assertEqual(
            "<Article><ReferenceList><Title>References</Title>"
            "<Reference><Citation>B1. Ref.</Citation></Reference>"
            "<Reference><Citation>B2. Ref.</Citation></Reference>"
            "</ReferenceList></Article>",
            reference_list(
                "<ref-list><title>References</title><ref-list>"
                + ref("B1", "B1. Ref.")
                + ref("B2", "B2. Ref.")
                + "</ref-list></ref-list>"
            ),
        )

    def test_without_ref_list(self):
        self.assertEqual("<Article/>", reference_list(""))

    def test_only_dtd_id_types(self):
        self.assertEqual(
            "<Article><ReferenceList>"
            "<Reference><Citation>1. Ref.</Citation>"
            '<ArticleIdList><ArticleId IdType="doi">10.1590/x</ArticleId></ArticleIdList></Reference>'
            "<Reference><Citation>2. Ref.</Citation></Reference>"
            "</ReferenceList></Article>",
            reference_list(
                "<ref-list>"
                + ref("B1", "1. Ref.", '<pub-id pub-id-type="other">13818</pub-id><pub-id pub-id-type="doi">10.1590/x</pub-id>')
                + ref("B2", "2. Ref.", '<pub-id pub-id-type="art-access-id">e104321</pub-id>')
                + "</ref-list>"
            ),
        )


DOI_LINK = '<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.5212/PraxEduc.v.14n3.001">link</ext-link>'


class CitationDoiTest(unittest.TestCase):
    def test_doi_from_ext_link(self):
        self.assertEqual(
            "<Article><ReferenceList><Reference><Citation>Artiles 2019</Citation>"
            '<ArticleIdList><ArticleId IdType="doi">10.5212/PraxEduc.v.14n3.001</ArticleId></ArticleIdList>'
            "</Reference></ReferenceList></Article>",
            reference_list(f"<ref-list>{ref('B1', 'Artiles 2019', DOI_LINK)}</ref-list>"),
        )

    def test_pub_id_doi_wins(self):
        self.assertEqual(
            "<Article><ReferenceList><Reference><Citation>Artiles 2019</Citation>"
            '<ArticleIdList><ArticleId IdType="doi">10.1/x</ArticleId></ArticleIdList>'
            "</Reference></ReferenceList></Article>",
            reference_list(
                "<ref-list>"
                + ref("B1", "Artiles 2019", DOI_LINK + '<pub-id pub-id-type="doi">10.1/x</pub-id>')
                + "</ref-list>"
            ),
        )

    def test_other_link_is_not_doi(self):
        link = '<ext-link ext-link-type="uri" xlink:href="https://www.scielo.br/x">link</ext-link>'
        self.assertEqual(
            "<Article><ReferenceList><Reference><Citation>Artiles 2019</Citation>"
            "</Reference></ReferenceList></Article>",
            reference_list(f"<ref-list>{ref('B1', 'Artiles 2019', link)}</ref-list>"),
        )
