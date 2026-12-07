from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.crossmark import crossmark
from packtools.sps.models.dates import ArticleDates

POLICY = "10.1590/crossmark-policy"


def article(article_meta):
    return ET.fromstring(
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
        f"<front><article-meta>{article_meta}</article-meta></front>"
        "</article>"
    )


def related(article_type, doi):
    return (
        f'<related-article related-article-type="{article_type}" '
        f'xlink:href="{doi}" ext-link-type="doi"/>'
    )


def build(article_meta, policy=POLICY):
    xml_tree = article(article_meta)
    return crossmark(xml_tree, ArticleDates(xml_tree), policy)


def updates(node):
    return [(u.get("type"), u.get("date"), u.text) for u in node.find("updates")]


PUB_DATE = '<pub-date date-type="pub"><day>5</day><month>9</month><year>2023</year></pub-date>'
HISTORY = (
    "<history>"
    '<date date-type="corrected"><day>10</day><month>07</month><year>2025</year></date>'
    '<date date-type="retracted"><month>08</month><year>2025</year></date>'
    "</history>"
)


class CrossmarkTest(TestCase):
    def test_crossmark(self):
        node = build(PUB_DATE + HISTORY + related("corrected-article", "10.1590/erratum"))
        self.assertEqual(
            "<crossmark>"
            "<crossmark_version>1</crossmark_version>"
            f"<crossmark_policy>{POLICY}</crossmark_policy>"
            '<updates><update type="correction" date="2025-07-10">10.1590/erratum</update></updates>'
            "</crossmark>",
            ET.tostring(node, encoding="unicode"),
        )

    def test_multiple_updates_with_history_dates(self):
        node = build(
            PUB_DATE + HISTORY
            + related("corrected-article", "10.1590/c")
            + related("retracted-article", "10.1590/r")
        )
        self.assertEqual(
            [("correction", "2025-07-10", "10.1590/c"), ("retraction", "2025-08-01", "10.1590/r")],
            updates(node),
        )

    def test_update_types(self):
        for article_type, update_type in (
            ("expression-of-concern", "expression_of_concern"),
            ("withdrawn-article", "withdrawal"),
            ("partial-retraction", "partial_retraction"),
            ("updated-article", "new_version"),
            ("addendum", "addendum"),
        ):
            with self.subTest(article_type):
                node = build(PUB_DATE + related(article_type, "10.1590/x"))
                self.assertEqual([(update_type, "2023-09-05", "10.1590/x")], updates(node))

    def test_date_falls_back_to_epub_pub_type(self):
        node = build(
            '<pub-date pub-type="epub"><month>09</month><year>2023</year></pub-date>'
            + related("corrected-article", "10.1590/c")
        )
        self.assertEqual([("correction", "2023-09-01", "10.1590/c")], updates(node))

    def test_date_falls_back_to_collection(self):
        node = build(
            '<pub-date pub-type="epub-ppub"><month>04</month><year>2014</year></pub-date>'
            + related("corrected-article", "10.1590/c")
        )
        self.assertEqual([("correction", "2014-04-01", "10.1590/c")], updates(node))

    def test_none_without_policy(self):
        self.assertIsNone(build(PUB_DATE + related("corrected-article", "10.1590/c"), policy=None))

    def test_none_without_mappable_related_article(self):
        self.assertIsNone(build(PUB_DATE))
        self.assertIsNone(build(PUB_DATE + related("commentary-article", "10.1590/c")))

    def test_none_with_forward_related_article(self):
        # correction-forward está no artigo corrigido e aponta a errata: não é atualização dele
        for article_type in ("correction-forward", "retraction-forward", "partial-retraction-forward"):
            with self.subTest(article_type):
                self.assertIsNone(build(PUB_DATE + HISTORY + related(article_type, "10.1590/errata")))

    def test_none_without_date(self):
        self.assertIsNone(build(related("corrected-article", "10.1590/c")))
