from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.contributors import contributors

XML = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">'
    "<front><article-meta>"
    "<contrib-group>"
    '<contrib contrib-type="author">'
    '<contrib-id contrib-id-type="orcid">0000-0002-8274-3101</contrib-id>'
    "<name><surname>Ferreira</surname><given-names>Maria</given-names></name>"
    '<xref ref-type="aff" rid="aff1">1</xref>'
    "</contrib>"
    '<contrib contrib-type="compiler">'
    "<name><surname>Souza</surname></name>"
    "</contrib>"
    '<contrib contrib-type="author"><collab>Grupo de Estudos</collab></contrib>'
    "</contrib-group>"
    '<aff id="aff1">'
    '<institution content-type="orgname">Universidade de Lisboa</institution>'
    "<addr-line><city>Lisboa</city></addr-line>"
    '<country country="PT">Portugal</country>'
    "</aff>"
    "</article-meta></front>"
    '<sub-article article-type="reviewer-report" id="s1" xml:lang="pt">'
    "<front-stub><contrib-group>"
    '<contrib contrib-type="author"><name><surname>Revisor</surname></name></contrib>'
    "</contrib-group></front-stub>"
    "</sub-article>"
    "</article>"
)


class ContributorsTest(TestCase):
    def test_contributors(self):
        self.assertEqual(
            "<contributors>"
            '<person_name contributor_role="author" sequence="first">'
            "<given_name>Maria</given_name>"
            "<surname>Ferreira</surname>"
            "<affiliations><institution>"
            "<institution_name>Universidade de Lisboa</institution_name>"
            "<institution_place>Lisboa, Portugal</institution_place>"
            "</institution></affiliations>"
            "<ORCID>https://orcid.org/0000-0002-8274-3101</ORCID>"
            "</person_name>"
            '<person_name contributor_role="author" sequence="additional">'
            "<surname>Souza</surname>"
            "</person_name>"
            '<organization contributor_role="author" sequence="additional">Grupo de Estudos</organization>'
            "</contributors>",
            ET.tostring(contributors(ET.fromstring(XML)), encoding="unicode"),
        )

    def test_without_contributors(self):
        self.assertIsNone(contributors(ET.fromstring('<article xml:lang="pt"><front><article-meta/></front></article>')))
