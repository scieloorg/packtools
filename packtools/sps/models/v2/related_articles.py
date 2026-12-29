from packtools.sps.models.article_and_subarticles import XML_LANG
from packtools.sps.utils.xml_utils import process_subtags

XLINK_HREF = "{http://www.w3.org/1999/xlink}href"


def related_article_data(node):
    return {
        "ext-link-type": node.get("ext-link-type"),
        "id": node.get("id"),
        "related-article-type": node.get("related-article-type"),
        "href": node.get(XLINK_HREF),
        "text": process_subtags(node),
    }


class RelatedArticlesByNode:
    """<related-article> de article-meta (article) ou de front-stub (sub-article)."""

    def __init__(self, node):
        self.node = node

    def related_articles(self):
        node = self.node
        parent = {
            "parent": node.tag,
            "parent_id": node.get("id"),
            "parent_lang": node.get(XML_LANG),
            "parent_article_type": node.get("article-type"),
        }
        path = "article-meta" if node.tag == "article" else "front-stub"
        for item in node.xpath(f".//{path}//related-article"):
            yield {**related_article_data(item), **parent}


class RelatedArticles:
    """<related-article> do article e de todos os sub-articles."""

    def __init__(self, xml_tree):
        self.xml_tree = xml_tree

    def related_articles(self):
        for node in self.xml_tree.xpath(". | .//sub-article"):
            yield from RelatedArticlesByNode(node).related_articles()
