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

    def test_suffix_roles_without_repetition_departments_and_anonymous(self):
        xml_tree = ET.fromstring(
            '<article xml:lang="pt"><front><article-meta>'
            "<contrib-group>"
            '<contrib contrib-type="author">'
            "<name><surname>Lima</surname><given-names>José</given-names><suffix>Jr.</suffix></name>"
            '<role content-type="https://credit.niso.org/contributor-roles/conceptualization/">Concepção</role>'
            '<role specific-use="reviewer">Revisor</role>'
            "<role>Outro papel</role>"
            '<role content-type="https://credit.niso.org/contributor-roles/conceptualization/">Conceptualization</role>'
            '<xref ref-type="aff" rid="aff1">1</xref>'
            "</contrib>"
            '<contrib contrib-type="reviewer"><anonymous/>'
            '<role content-type="https://credit.niso.org/contributor-roles/validation/">Validação</role>'
            "</contrib>"
            "</contrib-group>"
            '<aff id="aff1">'
            '<institution content-type="orgname">Universidade</institution>'
            '<institution content-type="orgdiv1">Faculdade</institution>'
            '<institution content-type="orgdiv2">Departamento</institution>'
            "</aff>"
            "</article-meta></front></article>"
        )
        self.assertEqual(
            "<contributors>"
            '<person_name contributor_role="author" sequence="first">'
            "<given_name>José</given_name><surname>Lima</surname><suffix>Jr.</suffix>"
            '<role type="conceptualization" vocab="credit"/>'
            '<role type="reviewer" vocab="crossref"/>'
            "<affiliations><institution>"
            "<institution_name>Universidade</institution_name>"
            "<institution_department>Faculdade</institution_department>"
            "<institution_department>Departamento</institution_department>"
            "</institution></affiliations>"
            "</person_name>"
            '<anonymous contributor_role="reviewer" sequence="additional">'
            '<role type="validation" vocab="credit"/>'
            "</anonymous>"
            "</contributors>",
            ET.tostring(contributors(xml_tree), encoding="unicode"),
        )

    def test_without_contributors(self):
        self.assertIsNone(contributors(ET.fromstring('<article xml:lang="pt"><front><article-meta/></front></article>')))
