import unittest

from lxml import etree as ET

from packtools.sps.formats.pubmed.authors import add_author_list, add_group_list, get_affiliations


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


class GetAffiliationsTest(unittest.TestCase):
    def test_text_of_original_with_subtags(self):
        self.assertEqual(
            {"aff1": ("Museu Goeldi, Belém", []), "aff2": ("", [])},
            get_affiliations(
                xml_tree(aff("aff1", "Museu <bold>Goeldi</bold>,\n   Belém") + '<aff id="aff2"/>')
            ),
        )

    def test_institution_id(self):
        self.assertEqual(
            {"aff1": ("UNESP", [("ROR", "00987cb86")])},
            get_affiliations(
                xml_tree(
                    '<aff id="aff1"><institution content-type="original">UNESP</institution>'
                    '<institution-wrap><institution-id institution-id-type="ror">00987cb86</institution-id>'
                    "</institution-wrap></aff>"
                )
            ),
        )

    def test_aff_anywhere_first_id_wins(self):
        tree = ET.fromstring(
            '<article><front><article-meta><contrib-group><contrib>'
            + aff("aff1", "Primeira")
            + "</contrib></contrib-group></article-meta></front>"
            '<sub-article><front-stub>' + aff("aff1", "Segunda") + "</front-stub></sub-article></article>"
        )
        self.assertEqual({"aff1": ("Primeira", [])}, get_affiliations(tree))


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

    def test_aff_inside_contrib(self):
        self.assertEqual(
            "<Article><AuthorList><Author><FirstName>Ana</FirstName><LastName>Silva</LastName>"
            "<Affiliation>Inst X</Affiliation></Author></AuthorList></Article>",
            author_list(
                "<contrib-group>"
                + contrib("Silva", "Ana", ["aff1"]).replace("</contrib>", aff("aff1", "Inst X") + "</contrib>")
                + "</contrib-group>"
            ),
        )

    def test_unknown_aff_is_skipped(self):
        self.assertEqual(
            "<Article><AuthorList><Author><FirstName>Ana</FirstName>"
            "<LastName>Silva</LastName></Author></AuthorList></Article>",
            author_list("<contrib-group>" + contrib("Silva", "Ana", ["aff9"]) + "</contrib-group>"),
        )

    def test_affiliation_identifier(self):
        self.assertEqual(
            "<Article><AuthorList><Author><FirstName>Ana</FirstName><LastName>Silva</LastName>"
            '<AffiliationInfo><Affiliation>UNESP</Affiliation><Identifier Source="ROR">00987cb86</Identifier>'
            "</AffiliationInfo></Author></AuthorList></Article>",
            author_list(
                "<contrib-group>"
                + contrib("Silva", "Ana", ["aff1"])
                + "</contrib-group>"
                '<aff id="aff1"><institution content-type="original">UNESP</institution>'
                '<institution-id institution-id-type="ror">00987cb86</institution-id></aff>'
            ),
        )

    def test_translator_is_not_author(self):
        self.assertEqual(
            "<Article><AuthorList><Author><FirstName>Ana</FirstName>"
            "<LastName>Silva</LastName></Author></AuthorList></Article>",
            author_list(
                "<contrib-group>"
                + contrib("Silva", "Ana")
                + contrib("Sousa", "Adriano").replace("author", "translator")
                + "</contrib-group>"
            ),
        )

    def test_contrib_without_contrib_type_is_author(self):
        self.assertEqual(
            "<Article><AuthorList><Author><FirstName>Ana</FirstName>"
            "<LastName>Silva</LastName></Author></AuthorList></Article>",
            author_list("<contrib-group>" + contrib("Silva", "Ana").replace(' contrib-type="author"', "") + "</contrib-group>"),
        )

    def test_only_prefix_is_skipped(self):
        self.assertEqual(
            "<Article/>",
            author_list(
                '<contrib-group><contrib contrib-type="author"><name><prefix>Dr.</prefix></name>'
                "</contrib></contrib-group>"
            ),
        )

    def test_equal_contrib(self):
        self.assertEqual(
            '<Article><AuthorList><Author EqualContrib="Y"><FirstName>Ana</FirstName><LastName>Silva</LastName></Author>'
            '<Author EqualContrib="N"><FirstName>Rui</FirstName><LastName>Costa</LastName></Author>'
            "<Author><FirstName>Lia</FirstName><LastName>Reis</LastName></Author>"
            "</AuthorList></Article>",
            author_list(
                "<contrib-group>"
                + contrib("Silva", "Ana").replace('type="author"', 'type="author" equal-contrib="yes"')
                + contrib("Costa", "Rui").replace('type="author"', 'type="author" equal-contrib="no"')
                + contrib("Reis", "Lia")
                + "</contrib-group>"
            ),
        )


COLLAB_LIST = (
    '<contrib-group><contrib contrib-type="author" id="collab"><collab>ICV 2020 Group</collab></contrib>'
    "</contrib-group>"
    '<contrib-group content-type="collab-list">'
    + contrib("Silva", "Adriana", ["aff1"], orcid="0000-0001-8698-5768").replace('type="author"', 'type="author" rid="collab"')
    + contrib("Ramos", "Alberto").replace('type="author"', 'type="author" rid="collab"')
    + "</contrib-group>"
    + aff("aff1", "UFES, Vitória, ES, Brazil")
)


def group_list(article_meta):
    xml_pubmed = ET.Element("Article")
    add_group_list(xml_pubmed, xml_tree(article_meta))
    return ET.tostring(xml_pubmed, encoding="unicode")


class AddGroupListTest(unittest.TestCase):
    maxDiff = None

    def test_members_of_collab_list(self):
        self.assertEqual(
            "<Article><GroupList><Group><GroupName>ICV 2020 Group</GroupName>"
            "<IndividualName><FirstName>Adriana</FirstName><LastName>Silva</LastName>"
            "<Affiliation>UFES, Vitória, ES, Brazil</Affiliation>"
            '<Identifier Source="orcid">http://orcid.org/0000-0001-8698-5768</Identifier></IndividualName>'
            "<IndividualName><FirstName>Alberto</FirstName><LastName>Ramos</LastName></IndividualName>"
            "</Group></GroupList></Article>",
            group_list(COLLAB_LIST),
        )

    def test_members_are_not_in_author_list(self):
        self.assertEqual(
            "<Article><AuthorList><Author><CollectiveName>ICV 2020 Group</CollectiveName>"
            "</Author></AuthorList></Article>",
            author_list(COLLAB_LIST),
        )

    def test_without_collab_list(self):
        self.assertEqual("<Article/>", group_list("<contrib-group>" + contrib("Silva", "Ana") + "</contrib-group>"))
