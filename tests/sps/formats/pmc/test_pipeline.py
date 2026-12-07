import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc import pipeline_pmc
from packtools.sps.formats.pmc.version import DOCTYPE

XML = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" dtd-version="1.1" article-type="rapid-communication">'
    '<front><article-meta>'
    '<contrib-group><contrib><contrib-id contrib-id-type="orcid">0000-0003-0843-6485</contrib-id></contrib></contrib-group>'
    '<aff id="aff1"><label>1</label>'
    '<institution content-type="original">Universidade X, São Paulo, Brasil</institution>'
    '<institution content-type="orgname">Universidade X</institution>'
    '<addr-line><named-content content-type="city">São Paulo</named-content></addr-line>'
    '<country country="BR">Brasil</country>'
    '</aff>'
    '<pub-date pub-type="epub-ppub"><year>2020</year></pub-date>'
    '<permissions><license xlink:href="http://creativecommons.org/licenses/by/4.0/"><license-p>CC BY</license-p></license></permissions>'
    '</article-meta></front>'
    '<back><ref-list><ref id="B1">'
    '<mixed-citation>Autor. Título. 2020.</mixed-citation>'
    '<element-citation publication-type="journal"><source>Título</source></element-citation>'
    '</ref></ref-list>'
    '<fn-group><fn fn-type="conflict"><p>Nenhum.</p></fn>'
    '<fn fn-type="data-availability"><label>Dados</label><p>Sob pedido.</p></fn></fn-group></back>'
    '</article>'
)

EXPECTED = (
    DOCTYPE + "\n"
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:ali="http://www.niso.org/schemas/ali/1.0/" dtd-version="1.3" article-type="brief-report">'
    '<front><article-meta>'
    '<contrib-group><contrib><contrib-id contrib-id-type="orcid">http://orcid.org/0000-0003-0843-6485</contrib-id></contrib></contrib-group>'
    '<aff id="aff1"><label>1</label>Universidade X, São Paulo, Brasil</aff>'
    '<pub-date date-type="collection" publication-format="electronic"><year>2020</year></pub-date>'
    '<permissions><ali:free_to_read/><license xlink:href="https://creativecommons.org/licenses/by/4.0/">'
    '<ali:license_ref>https://creativecommons.org/licenses/by/4.0/</ali:license_ref><license-p>CC BY</license-p></license></permissions>'
    '</article-meta></front>'
    '<back><ref-list><ref id="B1"><citation-alternatives>'
    '<element-citation publication-type="journal"><source>Título</source></element-citation>'
    '<mixed-citation>Autor. Título. 2020.</mixed-citation>'
    '</citation-alternatives></ref></ref-list>'
    '<sec sec-type="data-availability"><title>Dados</title><p>Sob pedido.</p></sec>'
    '<fn-group><fn fn-type="coi-statement" id="fn1"><p>Nenhum.</p></fn></fn-group></back>'
    '</article>'
)


class PipelinePmcTest(unittest.TestCase):
    def test_pipeline_pmc(self):
        self.assertEqual(pipeline_pmc(ET.fromstring(XML), pretty_print=False), EXPECTED)

    def test_pipeline_pmc_pretty_print(self):
        obtained = pipeline_pmc(ET.fromstring(XML))
        self.assertIsInstance(obtained, str)
        self.assertIn("\n  <front>", obtained)

    def test_pipeline_pmc_accepts_element_tree(self):
        obtained = pipeline_pmc(ET.ElementTree(ET.fromstring(XML)), pretty_print=False)
        self.assertEqual(obtained, EXPECTED)
