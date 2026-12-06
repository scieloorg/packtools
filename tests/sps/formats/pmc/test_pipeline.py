import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc import pipeline_pmc

XML = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink">'
    '<front><article-meta>'
    '<aff id="aff1"><label>1</label>'
    '<institution content-type="original">Universidade X, São Paulo, Brasil</institution>'
    '<institution content-type="orgname">Universidade X</institution>'
    '<addr-line><named-content content-type="city">São Paulo</named-content></addr-line>'
    '<country country="BR">Brasil</country>'
    '</aff>'
    '</article-meta></front>'
    '<back><ref-list><ref id="B1">'
    '<mixed-citation>Autor. Título. 2020.</mixed-citation>'
    '<element-citation publication-type="journal"><source>Título</source></element-citation>'
    '</ref></ref-list></back>'
    '</article>'
)

EXPECTED = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink">'
    '<front><article-meta>'
    '<aff id="aff1"><label>1</label>Universidade X, São Paulo, Brasil</aff>'
    '</article-meta></front>'
    '<back><ref-list><ref id="B1">'
    '<element-citation publication-type="journal"><source>Título</source></element-citation>'
    '</ref></ref-list></back>'
    '</article>'
)


class PipelinePmcTest(unittest.TestCase):
    def test_pipeline_pmc_returns_str(self):
        obtained = pipeline_pmc(ET.fromstring(XML), pretty_print=False)
        self.assertEqual(obtained, EXPECTED)

    def test_pipeline_pmc_pretty_print(self):
        obtained = pipeline_pmc(ET.fromstring(XML))
        self.assertIsInstance(obtained, str)
        self.assertIn("\n  <front>", obtained)
        self.assertNotIn("mixed-citation", obtained)
