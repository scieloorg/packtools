from unittest import TestCase

from lxml import etree

from packtools.sps.models.article_contribs import (
    ArticleContribs,
    Contrib,
    TextContribs,
    XMLContribs,
    add_contrib_affs,
    contrib_data,
)

XML = """
<article article-type="research-article" xml:lang="en">
<front>
<article-meta>
  <contrib-group>
    <contrib contrib-type="author">
      <contrib-id contrib-id-type="orcid">0000-0001-8528-2091</contrib-id>
      <contrib-id contrib-id-type="scopus">24771926600</contrib-id>
      <name>
        <surname>Einstein</surname>
        <given-names>Albert</given-names>
        <prefix>Prof</prefix>
        <suffix>Nieto</suffix>
      </name>
      <email>albert@x.org</email>
      <xref ref-type="aff" rid="aff1">1</xref>
      <xref ref-type="aff" rid="aff2">2</xref>
      <role content-type="https://credit.niso.org/contributor-roles/data-curation/">Data curation</role>
      <role specific-use="reviewer">Reviewer</role>
    </contrib>
    <contrib contrib-type="author">
      <collab>The MARS Group</collab>
      <xref ref-type="aff" rid="aff2">2</xref>
    </contrib>
  </contrib-group>
  <contrib-group content-type="collab-list">
    <contrib contrib-type="author">
      <name><surname>Curie</surname><given-names>Marie</given-names></name>
    </contrib>
  </contrib-group>
  <aff id="aff1">
    <label>1</label>
    <institution content-type="original">Univ A, Dep B, São Paulo, SP, Brasil</institution>
    <institution content-type="orgname">Univ A</institution>
    <institution content-type="orgdiv1">Dep B</institution>
    <addr-line>
      <named-content content-type="city">São Paulo</named-content>
      <named-content content-type="state">SP</named-content>
    </addr-line>
    <country country="BR">Brasil</country>
    <email>aff1@x.org</email>
  </aff>
  <aff id="aff2">
    <institution content-type="orgname">Univ C</institution>
    <country country="PT">Portugal</country>
  </aff>
</article-meta>
</front>
<sub-article article-type="translation" xml:lang="pt" id="s1">
  <front-stub>
    <contrib-group>
      <contrib contrib-type="translator">
        <contrib-id contrib-id-type="orcid">0000-0001-8528-2091</contrib-id>
        <name><surname>Einstein</surname><given-names>A.</given-names></name>
        <xref ref-type="aff" rid="aff1">1</xref>
      </contrib>
    </contrib-group>
  </front-stub>
</sub-article>
</article>
"""

PARENT = {
    "parent": "article",
    "parent_id": None,
    "parent_lang": "en",
    "parent_article_type": "research-article",
    "original_article_type": "research-article",
}


class ContribDataTest(TestCase):
    def setUp(self):
        self.xmltree = etree.fromstring(XML)
        self.node = self.xmltree.find(".//contrib")

    def test_contrib_data(self):
        expected = {
            "contrib_type": "author",
            "contrib_ids": {"orcid": "0000-0001-8528-2091", "scopus": "24771926600"},
            "contrib_name": {
                "surname": "Einstein",
                "given-names": "Albert",
                "prefix": "Prof",
                "suffix": "Nieto",
            },
            "contrib_full_name": "Prof Albert Einstein Nieto",
            "contrib_xref": [
                {"rid": "aff1", "ref_type": "aff", "text": "1"},
                {"rid": "aff2", "ref_type": "aff", "text": "2"},
            ],
            "contrib_role": [
                {
                    "text": "Data curation",
                    "content-type": "https://credit.niso.org/contributor-roles/data-curation/",
                    "specific-use": None,
                },
                {"text": "Reviewer", "content-type": None, "specific-use": "reviewer"},
            ],
        }
        self.assertEqual(expected, contrib_data(self.node))

    def test_contrib_data_collab_and_anonymous(self):
        node = etree.fromstring(
            '<contrib><collab>The <italic>MARS</italic> Group</collab><anonymous/></contrib>'
        )
        self.assertEqual(
            {"collab": "The MARS Group", "anonymous": "anonymous"}, contrib_data(node)
        )

    def test_contrib_class_adds_parent_data(self):
        data = Contrib(self.node, {"parent": "sub-article"}).data
        self.assertEqual("sub-article", data["parent"])
        self.assertEqual("Einstein", data["contrib_name"]["surname"])


class TextContribsTest(TestCase):
    def setUp(self):
        self.text = TextContribs(etree.fromstring(XML))

    def test_collab(self):
        self.assertEqual("The MARS Group", self.text.collab)

    def test_contrib_groups(self):
        groups = self.text.contrib_groups
        self.assertEqual([None, "collab-list"], [g["type"] for g in groups])
        self.assertEqual([True, False], [g["has_collab"] for g in groups])
        self.assertEqual([True, True], [g["has_name"] for g in groups])
        self.assertEqual("Curie", groups[1]["contribs"][0]["contrib_name"]["surname"])

    def test_main_contribs_have_parent(self):
        items = list(self.text.main_contribs)
        self.assertEqual(3, len(items))
        for item in items:
            self.assertEqual(PARENT, {k: item[k] for k in PARENT})

    def test_items_include_sub_articles(self):
        items = list(self.text.items)
        self.assertEqual(["article"] * 3 + ["sub-article"], [i["parent"] for i in items])
        self.assertEqual("s1", items[-1]["parent_id"])
        self.assertEqual("translator", items[-1]["contrib_type"])

    def test_without_front(self):
        text = TextContribs(etree.fromstring("<article/>"))
        self.assertIsNone(text.collab)
        self.assertEqual([], text.contrib_groups)
        self.assertEqual([], list(text.items))


class AddContribAffsTest(TestCase):
    def test_add_contrib_affs(self):
        affs = {"aff1": {"id": "aff1"}, "aff2": {"id": "aff2"}}
        contrib = {"contrib_xref": [{"rid": "aff2"}, {"rid": "x"}]}
        self.assertEqual([{"id": "aff2"}], add_contrib_affs(contrib, affs)["affs"])

    def test_add_contrib_affs_without_match(self):
        self.assertEqual({}, add_contrib_affs({}, {"aff1": {}}))
        self.assertEqual(
            {"contrib_xref": [{"rid": "aff1"}]},
            add_contrib_affs({"contrib_xref": [{"rid": "aff1"}]}, {}),
        )


class XMLContribsTest(TestCase):
    """Chaves usadas por core (XMLContribs e ArticleContribs) e scms (ArticleContribs)."""

    def setUp(self):
        self.xmltree = etree.fromstring(XML)

    def test_contribs_core(self):
        contribs = list(XMLContribs(xmltree=self.xmltree).contribs)
        self.assertEqual(3, len(contribs))

        person = contribs[0]
        self.assertEqual(
            ("Albert", "Einstein", "Nieto"),
            tuple(person["contrib_name"].get(k) for k in ("given-names", "surname", "suffix")),
        )
        self.assertEqual("0000-0001-8528-2091", person["contrib_ids"].get("orcid"))
        self.assertIsNone(person.get("email"))
        self.assertEqual(["aff1", "aff2"], [a["id"] for a in person["affs"]])
        aff = person["affs"][0]
        self.assertEqual(
            {
                "original": "Univ A, Dep B, São Paulo, SP, Brasil",
                "orgname": "Univ A",
                "orgdiv1": "Dep B",
                "orgdiv2": None,
                "country_name": "Brasil",
                "country_code": "BR",
                "state": "SP",
                "city": "São Paulo",
                "email": "aff1@x.org",
            },
            {k: aff.get(k) for k in (
                "original", "orgname", "orgdiv1", "orgdiv2", "country_name",
                "country_code", "state", "city", "email",
            )},
        )

        collab = contribs[1]
        self.assertIsNone(collab.get("contrib_name"))
        self.assertEqual("The MARS Group", collab["collab"])
        self.assertEqual("Univ C", collab["affs"][0]["orgname"])
        self.assertEqual("PT", collab["affs"][0]["country_code"])

        self.assertNotIn("affs", contribs[2])
        self.assertNotIn("contrib_ids", contribs[2])

    def test_article_contribs_scms(self):
        contribs = list(ArticleContribs(self.xmltree).contribs)
        self.assertEqual(["article"] * 3, [c.get("parent") for c in contribs])
        self.assertIsNone(contribs[1]["affs"][0]["original"])
        self.assertEqual(
            "Univ A, Dep B, São Paulo, SP, Brasil", contribs[0]["affs"][0]["original"]
        )

    def test_all_contribs(self):
        contribs = list(XMLContribs(self.xmltree).all_contribs)
        self.assertEqual(4, len(contribs))
        self.assertEqual("aff1", contribs[-1]["affs"][0]["id"])

    def test_contrib_full_name_by_orcid(self):
        self.assertEqual(
            {"0000-0001-8528-2091": {"Prof Albert Einstein Nieto", "A. Einstein"}},
            XMLContribs(self.xmltree).contrib_full_name_by_orcid,
        )

    def test_aff_by_id(self):
        self.assertEqual({"aff1", "aff2"}, set(XMLContribs(self.xmltree).aff))
