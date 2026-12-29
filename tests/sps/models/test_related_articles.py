from unittest import TestCase

from lxml import etree

from packtools.sps.models.related_articles import RelatedItems

XML = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="en">'
    "<front><article-meta>"
    '<related-article ext-link-type="doi" id="A01" related-article-type="commentary-article"'
    ' xlink:href="10.1590/example1">First <italic>reference</italic></related-article>'
    '<related-article ext-link-type="doi" id="A02" related-article-type="corrected-article"'
    ' xlink:href="10.1590/example2" specific-use="x">Second reference</related-article>'
    "</article-meta></front>"
    "<body><p>"
    '<related-article ext-link-type="uri" id="A03" related-article-type="preprint" xlink:href="https://x.org"/>'
    "</p></body>"
    '<sub-article article-type="translation" xml:lang="pt" id="tr2"><front-stub>'
    '<related-article ext-link-type="doi" id="B01" related-article-type="translated-article"'
    ' xlink:href="10.1590/example3">Third reference</related-article>'
    "</front-stub></sub-article>"
    "<response><front-stub>"
    '<related-article ext-link-type="doi" id="R01" related-article-type="x" xlink:href="10.1590/r"/>'
    "</front-stub></response>"
    "</article>"
)


class RelatedItemsTest(TestCase):
    def setUp(self):
        self.items = list(RelatedItems(etree.ElementTree(etree.fromstring(XML))).related_articles)

    def test_related_articles_order(self):
        # article (front, body, back) e sub-articles; response fica de fora
        self.assertEqual(["A01", "A02", "A03", "B01"], [item["id"] for item in self.items])

    def test_keys_used_by_scms(self):
        self.assertEqual(
            {
                "ext-link-type": "doi",
                "id": "A01",
                "href": "10.1590/example1",
                "related-article-type": "commentary-article",
            },
            self.items[0],
        )

    def test_other_attributes_are_kept(self):
        self.assertEqual("x", self.items[1]["specific-use"])

    def test_no_related_articles(self):
        self.assertEqual([], list(RelatedItems(etree.fromstring("<article/>")).related_articles))
