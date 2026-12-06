import unittest
from lxml import etree as ET

from packtools.sps.formats.pmc.aff import xml_pmc_aff


class PmcAffTest(unittest.TestCase):

    def test_xml_pmc_aff(self):
        self.maxDiff = None
        expected = (
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<front>'
            '<article-meta>'
            '<article-id specific-use="scielo-v3" pub-id-type="publisher-id">ZwzqmpTpbhTmtwR9GfDzP7c</article-id>'
            '<article-id specific-use="scielo-v2" pub-id-type="publisher-id">S0080-62342022000100445</article-id>'
            '<article-id pub-id-type="doi">10.1590/1980-220X-REEUSP-2021-0569en</article-id>'
            '<article-id pub-id-type="other">00445</article-id>'
            '<contrib-group>'
            '<contrib contrib-type="author">'
            '<contrib-id contrib-id-type="orcid">0000-0003-0843-6485</contrib-id>'
            '<name>'
            '<surname>Boni</surname>'
            '<given-names>Fernanda Guarilha</given-names>'
            '</name>'
            '<xref ref-type="aff" rid="aff1">'
            '<sup>1</sup>'
            '</xref>'
            '</contrib>'
            '</contrib-group>'
            '<aff id="aff1">'
            '<label>1</label>'
            'Universidade Federal do Rio Grande do Sul, Escola de Enfermagem, Programa de Pós-Graduação em Enfermagem, Porto Alegre, RS, Brazil.'
            '</aff>'
            '</article-meta>'
            '</front>'
            '</article>'

        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<front>'
            '<article-meta>'
            '<article-id specific-use="scielo-v3" pub-id-type="publisher-id">ZwzqmpTpbhTmtwR9GfDzP7c</article-id>'
            '<article-id specific-use="scielo-v2" pub-id-type="publisher-id">S0080-62342022000100445</article-id>'
            '<article-id pub-id-type="doi">10.1590/1980-220X-REEUSP-2021-0569en</article-id>'
            '<article-id pub-id-type="other">00445</article-id>'
            '<contrib-group>'
            '<contrib contrib-type="author">'
            '<contrib-id contrib-id-type="orcid">0000-0003-0843-6485</contrib-id>'
            '<name>'
            '<surname>Boni</surname>'
            '<given-names>Fernanda Guarilha</given-names>'
            '</name>'
            '<xref ref-type="aff" rid="aff1">'
            '<sup>1</sup>'
            '</xref>'
            '</contrib>'
            '</contrib-group>'
            '<aff id="aff1">'
            '<label>1</label>'
            '<institution content-type="original">Universidade Federal do Rio Grande do Sul, Escola de Enfermagem, Programa de Pós-Graduação em Enfermagem, Porto Alegre, RS, Brazil.</institution>'
            '<institution content-type="orgname">Universidade Federal do Rio Grande do Sul</institution>'
            '<institution content-type="orgdiv1">Escola de Enfermagem</institution>'
            '<institution content-type="orgdiv2">Programa de Pós-Graduação em Enfermagem</institution>'
            '<addr-line>'
            '<named-content content-type="city">Porto Alegre</named-content>'
            '<named-content content-type="state">RS</named-content>'
            '</addr-line>'
            '<country country="BR">Brazil</country>'
            '</aff>'
            '</article-meta>'
            '</front>'
            '</article>'
        )

        xml_pmc_aff(xml_tree)

        obtained = ET.tostring(xml_tree, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pmc_aff_without_xref(self):
        self.maxDiff = None
        expected = (
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<front>'
            '<article-meta>'
            '<article-id specific-use="scielo-v3" pub-id-type="publisher-id">ZwzqmpTpbhTmtwR9GfDzP7c</article-id>'
            '<article-id specific-use="scielo-v2" pub-id-type="publisher-id">S0080-62342022000100445</article-id>'
            '<article-id pub-id-type="doi">10.1590/1980-220X-REEUSP-2021-0569en</article-id>'
            '<article-id pub-id-type="other">00445</article-id>'
            '<contrib-group>'
            '<contrib contrib-type="author">'
            '<contrib-id contrib-id-type="orcid">0000-0003-0843-6485</contrib-id>'
            '<name>'
            '<surname>Boni</surname>'
            '<given-names>Fernanda Guarilha</given-names>'
            '</name>'
            '</contrib>'
            '</contrib-group>'
            '<aff id="aff1">'
            '<label>1</label>'
            'Universidade Federal do Rio Grande do Sul, Escola de Enfermagem, Programa de Pós-Graduação em Enfermagem, Porto Alegre, RS, Brazil.'
            '</aff>'
            '</article-meta>'
            '</front>'
            '</article>'

        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<front>'
            '<article-meta>'
            '<article-id specific-use="scielo-v3" pub-id-type="publisher-id">ZwzqmpTpbhTmtwR9GfDzP7c</article-id>'
            '<article-id specific-use="scielo-v2" pub-id-type="publisher-id">S0080-62342022000100445</article-id>'
            '<article-id pub-id-type="doi">10.1590/1980-220X-REEUSP-2021-0569en</article-id>'
            '<article-id pub-id-type="other">00445</article-id>'
            '<contrib-group>'
            '<contrib contrib-type="author">'
            '<contrib-id contrib-id-type="orcid">0000-0003-0843-6485</contrib-id>'
            '<name>'
            '<surname>Boni</surname>'
            '<given-names>Fernanda Guarilha</given-names>'
            '</name>'
            '</contrib>'
            '</contrib-group>'
            '<aff id="aff1">'
            '<label>1</label>'
            '<institution content-type="original">Universidade Federal do Rio Grande do Sul, Escola de Enfermagem, Programa de Pós-Graduação em Enfermagem, Porto Alegre, RS, Brazil.</institution>'
            '<institution content-type="orgname">Universidade Federal do Rio Grande do Sul</institution>'
            '<institution content-type="orgdiv1">Escola de Enfermagem</institution>'
            '<institution content-type="orgdiv2">Programa de Pós-Graduação em Enfermagem</institution>'
            '<addr-line>'
            '<named-content content-type="city">Porto Alegre</named-content>'
            '<named-content content-type="state">RS</named-content>'
            '</addr-line>'
            '<country country="BR">Brazil</country>'
            '</aff>'
            '</article-meta>'
            '</front>'
            '</article>'
        )

        xml_pmc_aff(xml_tree)

        obtained = ET.tostring(xml_tree, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pmc_aff_without_label(self):
        self.maxDiff = None
        expected = (
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<front>'
            '<article-meta>'
            '<article-id specific-use="scielo-v3" pub-id-type="publisher-id">ZwzqmpTpbhTmtwR9GfDzP7c</article-id>'
            '<article-id specific-use="scielo-v2" pub-id-type="publisher-id">S0080-62342022000100445</article-id>'
            '<article-id pub-id-type="doi">10.1590/1980-220X-REEUSP-2021-0569en</article-id>'
            '<article-id pub-id-type="other">00445</article-id>'
            '<contrib-group>'
            '<contrib contrib-type="author">'
            '<contrib-id contrib-id-type="orcid">0000-0003-0843-6485</contrib-id>'
            '<name>'
            '<surname>Boni</surname>'
            '<given-names>Fernanda Guarilha</given-names>'
            '</name>'
            '<xref ref-type="aff" rid="aff1">'
            '<sup>1</sup>'
            '</xref>'
            '</contrib>'
            '</contrib-group>'
            '<aff id="aff1">'
            'Universidade Federal do Rio Grande do Sul, Escola de Enfermagem, Programa de Pós-Graduação em Enfermagem, Porto Alegre, RS, Brazil.'
            '</aff>'
            '</article-meta>'
            '</front>'
            '</article>'

        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<front>'
            '<article-meta>'
            '<article-id specific-use="scielo-v3" pub-id-type="publisher-id">ZwzqmpTpbhTmtwR9GfDzP7c</article-id>'
            '<article-id specific-use="scielo-v2" pub-id-type="publisher-id">S0080-62342022000100445</article-id>'
            '<article-id pub-id-type="doi">10.1590/1980-220X-REEUSP-2021-0569en</article-id>'
            '<article-id pub-id-type="other">00445</article-id>'
            '<contrib-group>'
            '<contrib contrib-type="author">'
            '<contrib-id contrib-id-type="orcid">0000-0003-0843-6485</contrib-id>'
            '<name>'
            '<surname>Boni</surname>'
            '<given-names>Fernanda Guarilha</given-names>'
            '</name>'
            '<xref ref-type="aff" rid="aff1">'
            '<sup>1</sup>'
            '</xref>'
            '</contrib>'
            '</contrib-group>'
            '<aff id="aff1">'
            '<institution content-type="original">Universidade Federal do Rio Grande do Sul, Escola de Enfermagem, Programa de Pós-Graduação em Enfermagem, Porto Alegre, RS, Brazil.</institution>'
            '<institution content-type="orgname">Universidade Federal do Rio Grande do Sul</institution>'
            '<institution content-type="orgdiv1">Escola de Enfermagem</institution>'
            '<institution content-type="orgdiv2">Programa de Pós-Graduação em Enfermagem</institution>'
            '<addr-line>'
            '<named-content content-type="city">Porto Alegre</named-content>'
            '<named-content content-type="state">RS</named-content>'
            '</addr-line>'
            '<country country="BR">Brazil</country>'
            '</aff>'
            '</article-meta>'
            '</front>'
            '</article>'
        )

        xml_pmc_aff(xml_tree)

        obtained = ET.tostring(xml_tree, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pmc_aff_without_addr_line_and_country(self):
        xml_tree = ET.fromstring(
            '<article><aff id="aff1"><label>1</label>'
            '<institution content-type="original">Universidade X, Brasil</institution>'
            '<institution content-type="orgname">Universidade X</institution>'
            '</aff></article>'
        )
        xml_pmc_aff(xml_tree)
        self.assertEqual(
            ET.tostring(xml_tree, encoding="unicode"),
            '<article><aff id="aff1"><label>1</label>Universidade X, Brasil</aff></article>',
        )

    def test_xml_pmc_aff_institution_inside_institution_wrap(self):
        xml_tree = ET.fromstring(
            '<article><aff id="aff1"><label>1</label>'
            '<institution content-type="original">Universidade X, Brasil</institution>'
            '<institution-wrap>'
            '<institution content-type="orgname">Universidade X</institution>'
            '<institution-id institution-id-type="ror">00987cb86</institution-id>'
            '</institution-wrap>'
            '<country country="BR">Brasil</country>'
            '</aff></article>'
        )
        xml_pmc_aff(xml_tree)
        self.assertEqual(
            ET.tostring(xml_tree, encoding="unicode"),
            '<article><aff id="aff1"><label>1</label>Universidade X, Brasil</aff></article>',
        )

    def test_xml_pmc_aff_without_original_joins_parts(self):
        xml_tree = ET.fromstring(
            '<article><aff id="aff1">'
            '<institution content-type="orgname">Universidade X</institution>'
            '<institution content-type="normalized">Univ. X</institution>'
            '<addr-line><named-content content-type="city">São Paulo</named-content>'
            '<named-content content-type="state">SP</named-content></addr-line>'
            '<country country="BR">Brasil</country>'
            '</aff></article>'
        )
        xml_pmc_aff(xml_tree)
        self.assertEqual(
            ET.tostring(xml_tree, encoding="unicode"),
            '<article><aff id="aff1">Universidade X, São Paulo, SP, Brasil</aff></article>',
        )

    def test_xml_pmc_aff_without_text_is_kept(self):
        xml = '<article><aff id="aff1"><label>1</label></aff></article>'
        xml_tree = ET.fromstring(xml)
        xml_pmc_aff(xml_tree)
        self.assertEqual(ET.tostring(xml_tree, encoding="unicode"), xml)

    def test_xml_pmc_aff_email_in_original_text_is_tagged_once(self):
        xml_tree = ET.fromstring(
            '<article><aff id="aff1"><label>1</label>'
            '<institution content-type="original">Universidade X, Brasil. E-mail: a@x.br</institution>'
            '<country country="BR">Brasil</country>'
            '<email>a@x.br</email>'
            '</aff></article>'
        )
        xml_pmc_aff(xml_tree)
        self.assertEqual(
            ET.tostring(xml_tree, encoding="unicode"),
            '<article><aff id="aff1"><label>1</label>Universidade X, Brasil. E-mail: '
            '<email>a@x.br</email></aff></article>',
        )

    def test_xml_pmc_aff_email_not_in_original_text_goes_after_it(self):
        xml_tree = ET.fromstring(
            '<article><aff id="aff1">'
            '<institution content-type="original">Universidade X, Brasil</institution>'
            '<email>a@x.br</email>'
            '</aff></article>'
        )
        xml_pmc_aff(xml_tree)
        self.assertEqual(
            ET.tostring(xml_tree, encoding="unicode"),
            '<article><aff id="aff1">Universidade X, Brasil<email>a@x.br</email></aff></article>',
        )
