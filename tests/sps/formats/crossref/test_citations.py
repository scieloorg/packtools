from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.citations import citation_list

REF = (
    '<ref id="B{n}"><label>{label}</label><mixed-citation>Ref.</mixed-citation>'
    '<element-citation publication-type="journal">{content}</element-citation></ref>'
)
BOOK = (
    '<ref id="B1"><mixed-citation>Ref.</mixed-citation>'
    '<element-citation publication-type="book">{content}</element-citation></ref>'
)


def article(refs):
    return ET.fromstring(
        f'<article article-type="research-article" xml:lang="en"><back><ref-list>{refs}</ref-list></back></article>'
    )


class CitationListTest(TestCase):
    def test_citation_list(self):
        refs = REF.format(
            n=1,
            label="1",
            content=(
                '<person-group person-group-type="author">'
                "<name><surname>Go</surname><given-names>AS</given-names></name>"
                "<name><surname>Mozaffarian</surname><given-names>D</given-names></name>"
                "</person-group>"
                "<article-title>Heart disease and stroke statistics</article-title>"
                "<source>Circulation</source><year>2014</year>"
                "<volume>129</volume><issue>3</issue><fpage>e28</fpage>"
            ),
        )
        self.assertEqual(
            "<citation_list>"
            '<citation key="ref1">'
            "<journal_title>Circulation</journal_title>"
            "<author>Go AS</author>"
            "<volume>129</volume>"
            "<issue>3</issue>"
            "<first_page>e28</first_page>"
            "<cYear>2014</cYear>"
            "<article_title>Heart disease and stroke statistics</article_title>"
            "<unstructured_citation>Ref.</unstructured_citation>"
            "</citation>"
            "</citation_list>",
            ET.tostring(citation_list(article(refs)), encoding="unicode"),
        )

    def test_doi_elocation_and_unstructured_citation(self):
        refs = (
            '<ref id="B1"><label>1</label>'
            "<mixed-citation>. Go AS. Heart. Circulation. 2014;129:e28. doi: 10.1161/01.cir.0000441139.02102.80</mixed-citation>"
            '<element-citation publication-type="journal">'
            "<source>Circulation</source><elocation-id>e28</elocation-id>"
            '<pub-id pub-id-type="doi">https://doi.org/10.1161/01.cir.0000441139.02102.80</pub-id>'
            "</element-citation></ref>"
        )
        citation = citation_list(article(refs))[0]
        self.assertEqual("10.1161/01.cir.0000441139.02102.80", citation.findtext("doi"))
        self.assertEqual("e28", citation.findtext("elocation_id"))
        self.assertEqual(
            "Go AS. Heart. Circulation. 2014;129:e28. doi: 10.1161/01.cir.0000441139.02102.80",
            citation.findtext("unstructured_citation"),
        )

    def test_invalid_doi_is_ignored(self):
        refs = REF.format(n=1, label="", content='<pub-id pub-id-type="doi">doi 10.1161</pub-id>')
        self.assertIsNone(citation_list(article(refs))[0].find("doi"))

    def test_book_chapter_and_edition(self):
        refs = BOOK.format(
            content=(
                "<chapter-title>Clasificación de los Estreptococos</chapter-title>"
                "<source>Principles and practice of infectious diseases</source>"
                "<edition>7. ed</edition>"
            )
        )
        citation = citation_list(article(refs))[0]
        self.assertEqual(
            [
                ("volume_title", "Principles and practice of infectious diseases"),
                ("edition_number", "7. ed"),
                ("article_title", "Clasificación de los Estreptococos"),
            ],
            [(child.tag, child.text) for child in citation][:3],
        )

    def test_edition_longer_than_schema_limit_is_ignored(self):
        refs = BOOK.format(content="<source>S</source><edition>Segunda edição revista e ampliada</edition>")
        self.assertIsNone(citation_list(article(refs))[0].find("edition_number"))

    def test_book_source_is_volume_title(self):
        refs = BOOK.format(
            content=(
                '<person-group person-group-type="author"><name><surname>Matos</surname></name></person-group>'
                "<source>Introdução à Fitoquímica Experimental</source><year>2009</year>"
            )
        )
        self.assertEqual(
            "<citation_list>"
            '<citation key="ref1">'
            "<author>Matos</author>"
            "<cYear>2009</cYear>"
            "<volume_title>Introdução à Fitoquímica Experimental</volume_title>"
            "<unstructured_citation>Ref.</unstructured_citation>"
            "</citation>"
            "</citation_list>",
            ET.tostring(citation_list(article(refs)), encoding="unicode"),
        )

    def test_collab_author(self):
        refs = BOOK.format(
            content=(
                '<person-group person-group-type="author"><collab>Clinical and Laboratory Standards Institute</collab>'
                "</person-group><source>Reference Method</source>"
            )
        )
        self.assertEqual(
            "Clinical and Laboratory Standards Institute", citation_list(article(refs))[0].findtext("author")
        )

    def test_keys_are_unique_even_with_repeated_labels(self):
        refs = "".join(REF.format(n=n, label="1", content="<source>S</source>") for n in (1, 2, 3))
        self.assertEqual(
            ["ref1", "ref2", "ref3"],
            [c.get("key") for c in citation_list(article(refs))],
        )

    def test_without_optional_values(self):
        refs = REF.format(n=1, label="", content="").replace("<mixed-citation>Ref.</mixed-citation>", "")
        self.assertEqual(
            '<citation_list><citation key="ref1"/></citation_list>',
            ET.tostring(citation_list(article(refs)), encoding="unicode"),
        )

    def test_nested_ref_list(self):
        xml_tree = ET.fromstring(
            '<article article-type="research-article" xml:lang="en"><back>'
            "<ref-list><title>References</title><ref-list>"
            + REF.format(n=1, label="", content="<source>Source B1</source><year>2020</year>")
            + REF.format(n=2, label="", content="<source>Source B2</source><year>2020</year>")
            + "</ref-list></ref-list></back></article>"
        )
        self.assertEqual(
            ["Source B1", "Source B2"],
            [c.findtext("journal_title") for c in citation_list(xml_tree)],
        )

    def test_none_without_references(self):
        self.assertIsNone(citation_list(ET.fromstring('<article xml:lang="en"><back/></article>')))
