from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref.relations import REL, add_related_item, related_items


def article(article_type, article_meta="", body="", sub_articles=""):
    return ET.fromstring(
        f'<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="{article_type}" xml:lang="pt">'
        f"<front><article-meta>{article_meta}</article-meta></front>"
        f"<body>{body}</body>{sub_articles}"
        "</article>"
    )


def related(article_type, href, link_type="doi"):
    return (
        f'<related-article related-article-type="{article_type}" '
        f'xlink:href="{href}" ext-link-type="{link_type}"/>'
    )


class RelatedItemsTest(TestCase):
    def test_related_article_types(self):
        xml_tree = article(
            "article-commentary",
            related("commentary-article", "10.1590/a")
            + related("commentary-article", "10.1590/a")
            + related("preprint", "https://preprints.scielo.org/x", "uri")
            + related("corrected-article", "10.1590/errata")
            + related("peer-review", "10.1590/parecer"),
            body="<p>" + related("peer-reviewed-material", "10.1590/b") + "</p>",
        )
        self.assertEqual(
            [
                ("inter_work_relation", "isCommentOn", "doi", "10.1590/a"),
                ("intra_work_relation", "hasPreprint", "uri", "https://preprints.scielo.org/x"),
                ("inter_work_relation", "hasReview", "doi", "10.1590/parecer"),
                ("inter_work_relation", "isReviewOf", "doi", "10.1590/b"),
            ],
            related_items(xml_tree),
        )

    def test_commentary_and_letter_depend_on_article_type(self):
        for article_type, related_type, expected in (
            ("research-article", "commentary", [("inter_work_relation", "hasComment", "doi", "10.1590/c")]),
            ("reply", "letter", [("inter_work_relation", "isReplyTo", "doi", "10.1590/c")]),
            ("editorial", "letter", []),
        ):
            with self.subTest(article_type):
                xml_tree = article(article_type, related(related_type, "10.1590/c"))
                self.assertEqual(expected, related_items(xml_tree))

    def test_reviewer_reports_with_doi(self):
        xml_tree = article(
            "research-article",
            sub_articles=(
                '<sub-article article-type="reviewer-report" id="s1" xml:lang="pt"><front-stub>'
                '<article-id pub-id-type="doi">10.1590/parecer1</article-id>'
                "</front-stub></sub-article>"
                '<sub-article article-type="translation" id="s2" xml:lang="en"><front-stub>'
                '<article-id pub-id-type="doi">10.1590/en</article-id>'
                "</front-stub></sub-article>"
            ),
        )
        self.assertEqual([("inter_work_relation", "hasReview", "doi", "10.1590/parecer1")], related_items(xml_tree))

    def test_related_article_of_sub_article_is_ignored(self):
        xml_tree = article(
            "research-article",
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="en"><front-stub>'
                + related("preprint", "10.1590/p")
                + "</front-stub></sub-article>"
            ),
        )
        self.assertEqual([], related_items(xml_tree))


class AddRelatedItemTest(TestCase):
    def test_add_related_item(self):
        program = ET.Element(f"{REL}program")
        add_related_item(program, "intra_work_relation", "hasTranslation", "doi", "10.1590/en", "Title")
        item = program[0]
        self.assertEqual(f"{REL}related_item", item.tag)
        self.assertEqual("Title", item.findtext(f"{REL}description"))
        relation = item.find(f"{REL}intra_work_relation")
        self.assertEqual(
            ({"relationship-type": "hasTranslation", "identifier-type": "doi"}, "10.1590/en"),
            (dict(relation.attrib), relation.text),
        )
