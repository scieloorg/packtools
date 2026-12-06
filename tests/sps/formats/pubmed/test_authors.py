import unittest

from lxml import etree as ET

from packtools.sps.formats.pubmed.authors import add_author_list, get_aff_originals


def contrib(surname, given_names, rids=(), orcid=None):
    orcid = f'<contrib-id contrib-id-type="orcid">{orcid}</contrib-id>' if orcid else ""
    xrefs = "".join(f'<xref ref-type="aff" rid="{rid}"/>' for rid in rids)
    return (
        f'<contrib contrib-type="author">{orcid}'
        f"<name><surname>{surname}</surname><given-names>{given_names}</given-names></name>"
        f"{xrefs}</contrib>"
    )


def aff(aff_id, original):
    return (
        f'<aff id="{aff_id}"><institution content-type="orgname">Orgname</institution>'
        f'<institution content-type="original">{original}</institution></aff>'
    )


def xml_tree(article_meta):
    return ET.fromstring(
        f'<article xml:lang="en"><front><article-meta>{article_meta}</article-meta></front></article>'
    )


def author_list(article_meta):
    xml_pubmed = ET.Element("Article")
    add_author_list(xml_pubmed, xml_tree(article_meta))
    return ET.tostring(xml_pubmed, encoding="unicode")


class GetAffOriginalsTest(unittest.TestCase):
    def test_text_of_original_with_subtags(self):
        self.assertEqual(
            {"aff1": "Museu Goeldi, Belém", "aff2": ""},
            get_aff_originals(
                xml_tree(aff("aff1", "Museu <bold>Goeldi</bold>, Belém") + '<aff id="aff2"/>')
            ),
        )


class AddAuthorListTest(unittest.TestCase):
    maxDiff = None

    def test_names_affiliations_and_orcid(self):
        self.assertEqual(
            "<Article><AuthorList>"
            "<Author><FirstName>EWERTTON S.</FirstName><LastName>GADELHA</LastName>"
            "<Affiliation>Museu Emilio Goeldi, Belém, PA, Brazil</Affiliation>"
            '<Identifier Source="orcid">http://orcid.org/0000-0002-5741-6547</Identifier>'
            "</Author>"
            "<Author><FirstName>BÁRBARA</FirstName><LastName>DUNCK</LastName>"
            "<AffiliationInfo><Affiliation>UFPA, Belém, PA, Brazil</Affiliation></AffiliationInfo>"
            "<AffiliationInfo><Affiliation>Museu Emilio Goeldi, Belém, PA, Brazil</Affiliation></AffiliationInfo>"
            "</Author>"
            "</AuthorList></Article>",
            author_list(
                "<contrib-group>"
                + contrib("GADELHA", "EWERTTON S.", ["aff1"], orcid="0000-0002-5741-6547")
                + contrib("DUNCK", "BÁRBARA", ["aff2", "aff1"])
                + "</contrib-group>"
                + aff("aff1", "Museu Emilio Goeldi, Belém, PA, Brazil")
                + aff("aff2", "UFPA, Belém, PA, Brazil")
            ),
        )

    def test_author_without_aff(self):
        self.assertEqual(
            "<Article><AuthorList><Author><FirstName>Ana</FirstName>"
            "<LastName>Silva</LastName></Author></AuthorList></Article>",
            author_list("<contrib-group>" + contrib("Silva", "Ana") + "</contrib-group>"),
        )

    def test_without_authors(self):
        self.assertEqual("<Article/>", author_list(""))

    def test_collab(self):
        self.assertEqual(
            "<Article><AuthorList><Author><CollectiveName>ICV 2020 Group</CollectiveName>"
            "</Author></AuthorList></Article>",
            author_list(
                '<contrib-group><contrib contrib-type="author"><collab>ICV 2020 Group</collab>'
                "</contrib></contrib-group>"
            ),
        )

    def test_single_name_goes_to_last_name(self):
        self.assertEqual(
            '<Article><AuthorList><Author><FirstName EmptyYN="Y"/><LastName>VIVIANA ALDER</LastName>'
            "</Author></AuthorList></Article>",
            author_list(
                '<contrib-group><contrib contrib-type="author"><name><surname/>'
                "<given-names>VIVIANA ALDER</given-names></name></contrib></contrib-group>"
            ),
        )

    def test_only_surname(self):
        self.assertEqual(
            '<Article><AuthorList><Author><FirstName EmptyYN="Y"/><LastName>Silva</LastName>'
            "</Author></AuthorList></Article>",
            author_list(
                '<contrib-group><contrib contrib-type="author"><name><surname>Silva</surname>'
                "</name></contrib></contrib-group>"
            ),
        )

    def test_anonymous_is_skipped(self):
        self.assertEqual(
            "<Article/>",
            author_list('<contrib-group><contrib contrib-type="author"><anonymous/></contrib></contrib-group>'),
        )

    def test_suffix(self):
        self.assertEqual(
            "<Article><AuthorList><Author><FirstName>Antonio</FirstName><LastName>Pazin</LastName>"
            "<Suffix>Filho</Suffix></Author></AuthorList></Article>",
            author_list(
                '<contrib-group><contrib contrib-type="author"><name><surname>Pazin</surname>'
                "<given-names>Antonio</given-names><suffix>Filho</suffix></name></contrib></contrib-group>"
            ),
        )
