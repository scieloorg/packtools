from unittest import TestCase

from lxml import etree

from packtools.sps.models.article_authors import Authors

XML = """
<article>
<front><article-meta><contrib-group>
  <contrib contrib-type="author">
    <contrib-id contrib-id-type="orcid">0000-0001-8528-2091</contrib-id>
    <name><surname>Einstein</surname><given-names>Albert</given-names><prefix>Prof</prefix><suffix>Jr</suffix></name>
    <xref ref-type="aff" rid="aff1">1</xref>
  </contrib>
  <contrib contrib-type="author"><collab>The MARS Group</collab></contrib>
</contrib-group></article-meta></front>
<sub-article article-type="translation" id="s1"><front-stub><contrib-group>
  <contrib><name><surname>Curie</surname><given-names>Marie</given-names></name></contrib>
</contrib-group></front-stub></sub-article>
</article>
"""


class AuthorsTest(TestCase):
    def test_contribs(self):
        expected = [
            {
                "surname": "Einstein",
                "given_names": "Albert",
                "prefix": "Prof",
                "suffix": "Jr",
                "orcid": "0000-0001-8528-2091",
                "contrib-type": "author",
            },
            {"collab": "The MARS Group", "contrib-type": "author"},
            {"surname": "Curie", "given_names": "Marie"},
        ]
        self.assertEqual(expected, Authors(etree.fromstring(XML)).contribs)

    def test_contribs_scms_keys(self):
        first = Authors(etree.fromstring(XML)).contribs[0]
        self.assertEqual(("Einstein", "Albert"), (first.get("surname"), first.get("given_names")))
