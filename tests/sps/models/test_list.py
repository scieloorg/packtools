from unittest import TestCase

from lxml import etree

from packtools.sps.models.list import ArticleLists


XML = """
<article article-type="research-article" xml:lang="en">
<body>
<list list-type="order"><title>Steps</title>
<list-item><label>1</label><p>A</p></list-item>
<list-item/>
</list>
</body>
<sub-article article-type="translation" id="s1" xml:lang="pt">
<body><list list-type="bullet"><list-item><p>B</p></list-item></list></body>
<sub-article article-type="reviewer-report" id="s2" xml:lang="pt">
<body><list><list-item><p>C</p></list-item></list></body>
</sub-article>
</sub-article>
</article>
"""


class ArticleListsTest(TestCase):
    def setUp(self):
        self.items = list(ArticleLists(etree.fromstring(XML)).get_all_lists)

    def test_one_item_per_list_without_duplicates(self):
        self.assertEqual(
            [(i["parent"], i["parent_id"], i["list_type"]) for i in self.items],
            [("article", None, "order"), ("sub-article", "s1", "bullet"), ("sub-article", "s2", None)],
        )

    def test_data(self):
        item = self.items[0]
        self.assertEqual(item["title"], "Steps")
        self.assertEqual(item["list_items_count"], 2)
        self.assertTrue(item["has_label_in_items"])
        self.assertEqual(item["empty_list_items_count"], 1)
        self.assertEqual(item["parent_lang"], "en")
        self.assertEqual(item["parent_article_type"], "research-article")
        self.assertFalse(self.items[1]["has_label_in_items"])
        self.assertIsNone(self.items[1]["title"])
