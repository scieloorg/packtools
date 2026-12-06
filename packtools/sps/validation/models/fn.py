from packtools.sps.models.article_and_subarticles import Fulltext
from packtools.sps.models.fn import fn_data, fn_group_notes


class XMLFns:
    def __init__(self, xml_tree):
        self.xml_tree = xml_tree

    def article_fn_groups_notes(self):
        yield from fn_group_notes(Fulltext(self.xml_tree.find(".")))

    def sub_article_fn_groups_notes(self):
        for sub_article in self.xml_tree.xpath(".//sub-article"):
            yield from fn_group_notes(Fulltext(sub_article))

    @property
    def fn_edited_by(self):
        article = self.xml_tree.find(".")
        parent = Fulltext(article).attribs_parent_prefixed
        return [
            {**parent, **fn_data(node)}
            for node in article.xpath(
                "front/article-meta/author-notes/fn[@fn-type='edited-by']"
            )
        ]

ArticleFns = XMLFns
