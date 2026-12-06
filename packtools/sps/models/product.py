"""
<product> de <article-meta> (resenha de livro ou capítulo, article-type="book-review").

    <product product-type="book">
        <person-group person-group-type="author">
            <name><surname>ONFRAY</surname><given-names>Michel</given-names></name>
        </person-group>
        <source>La comunidad filosófica</source>
        <publisher-name>Gedisa</publisher-name>
        <year>2008</year>
    </product>
"""
from packtools.sps.models.article_and_subarticles import XML_LANG


def _full_text(node):
    # itertext preserva o texto de marcação inline (<italic>, <bold>)
    return "".join(node.itertext()).strip() if node is not None else None


def product_data(node):
    """{product_type, source, has_author, has_publisher_name, has_year}"""
    year = node.find("year")
    return {
        "product_type": node.get("product-type"),
        "source": _full_text(node.find("source")),
        "has_author": node.find("person-group[@person-group-type='author']") is not None,
        "has_publisher_name": bool(_full_text(node.find("publisher-name"))),
        "has_year": year is not None and bool((year.text or "").strip()),
    }


class ArticleProducts:
    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def products(self):
        """product_data de cada <product> do article-meta, com parent, parent_id,
        parent_article_type e parent_lang."""
        parent = {
            "parent": "article",
            "parent_id": None,
            "parent_article_type": self.xmltree.get("article-type"),
            "parent_lang": self.xmltree.get(XML_LANG),
        }
        for node in self.xmltree.xpath(".//front/article-meta/product"):
            yield {**product_data(node), **parent}
