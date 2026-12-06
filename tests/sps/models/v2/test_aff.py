from unittest import TestCase

from lxml import etree

from packtools.sps.models.aff import aff_data, extract_node_text_cleaned
from packtools.sps.models.v2.aff import FulltextAffiliations, XMLAffiliations

AFF = """
<aff id="aff1">
    <label>I</label>
    <institution content-type="orgname">Universidade Federal de Pelotas</institution>
    <institution content-type="orgdiv1">Faculdade de Medicina</institution>
    <institution content-type="orgdiv2">Programa de Epidemiologia</institution>
    <addr-line>
        <named-content content-type="city">Pelotas</named-content>
        <named-content content-type="state">RS</named-content>
    </addr-line>
    <country country="BR">Brasil</country>
    <institution content-type="original">UFPel. Faculdade de Medicina. CEP 96. 020. Pelotas, RS, Brasil</institution>
    <email>exemplo@ufpel.edu.br</email>
</aff>
"""

XML = f"""
<article article-type="research-article" xml:lang="en">
<front><article-meta>{AFF}</article-meta></front>
<sub-article article-type="translation" xml:lang="pt" id="s1">
  <front-stub><aff id="aff2"><institution content-type="original">Orig PT</institution></aff></front-stub>
  <sub-article article-type="reviewer-report" xml:lang="pt" id="s2">
    <front-stub><aff id="aff3"><addr-line><city>Rio</city><state>RJ</state></addr-line></aff></front-stub>
  </sub-article>
</sub-article>
<sub-article article-type="reviewer-report" xml:lang="en" id="s3">
  <front-stub><aff id="aff4"/></front-stub>
</sub-article>
</article>
"""


class AffDataTest(TestCase):
    def test_aff_data(self):
        expected = {
            "id": "aff1",
            "label": "I",
            "original": "UFPel. Faculdade de Medicina. CEP 96. 020. Pelotas, RS, Brasil",
            "orgname": "Universidade Federal de Pelotas",
            "orgdiv1": "Faculdade de Medicina",
            "orgdiv2": "Programa de Epidemiologia",
            "country_name": "Brasil",
            "country_code": "BR",
            "state": "RS",
            "city": "Pelotas",
            "email": "exemplo@ufpel.edu.br",
        }
        self.assertEqual(expected, aff_data(etree.fromstring(AFF)))

    def test_aff_data_addr_line_without_named_content(self):
        node = etree.fromstring("<aff><addr-line><city>Rio</city><state>RJ</state></addr-line></aff>")
        data = aff_data(node)
        self.assertEqual(("Rio", "RJ"), (data["city"], data["state"]))
        self.assertIsNone(data["country_code"])

    def test_extract_node_text_cleaned(self):
        node = etree.fromstring("<aff><label>1</label>  <institution>CEP 85. 040</institution>\n<country>Brasil &amp; X</country></aff>")
        self.assertEqual("1 CEP 85.040 Brasil & X", extract_node_text_cleaned(node))


class FulltextAffiliationsTest(TestCase):
    def setUp(self):
        self.fulltext = FulltextAffiliations(etree.fromstring(XML))

    def test_affiliations(self):
        affs = self.fulltext.affiliations()
        self.assertEqual(["aff1"], [a["id"] for a in affs])
        self.assertEqual("article", affs[0]["parent"])
        self.assertEqual("en", affs[0]["parent_lang"])

    def test_items(self):
        items = list(self.fulltext.items)
        self.assertEqual(["aff1", "aff2", "aff3", "aff4"], [a["id"] for a in items])
        self.assertEqual(
            [None, "s1", "s2", "s3"], [a["parent_id"] for a in items]
        )

    def test_translations_data_by_lang(self):
        data = self.fulltext.translations_data_by_lang
        self.assertEqual(["pt"], list(data))
        self.assertEqual("Orig PT", data["pt"][0]["original"])

    def test_without_front(self):
        self.assertEqual([], FulltextAffiliations(etree.fromstring("<article/>")).affiliations())


class XMLAffiliationsTest(TestCase):
    def test_article_affs_and_by_ids(self):
        xml_affs = XMLAffiliations(etree.fromstring(XML))
        self.assertEqual(["aff1"], [a["id"] for a in xml_affs.article_affs])
        self.assertEqual({"aff1", "aff2", "aff3", "aff4"}, set(xml_affs.by_ids))
        self.assertEqual("s2", xml_affs.by_ids["aff3"]["parent_id"])
