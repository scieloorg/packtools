XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def _text(node, xpath):
    elem = node.find(xpath)
    return elem.text if elem is not None else None


class Fulltext:
    """<article>, <sub-article> ou <response>: atributos e partes do texto."""

    def __init__(self, node, original_article_type=None):
        self.node = node
        self.tag = node.tag
        self.id = node.get("id")
        self.lang = node.get(XML_LANG)
        self.article_type = node.get("article-type")
        if not original_article_type:
            parent = node.getparent()
            source = parent if self.article_type == "translation" and parent is not None else node
            original_article_type = source.get("article-type")
        self.original_article_type = original_article_type

    @property
    def front(self):
        return self.node.find("front" if self.tag == "article" else "front-stub")

    @property
    def body(self):
        return self.node.find("body")

    @property
    def back(self):
        return self.node.find("back")

    @property
    def sub_articles(self):
        return self.node.xpath("sub-article")

    @property
    def translations(self):
        return self.node.xpath("sub-article[@article-type='translation']")

    @property
    def not_translations(self):
        return self.node.xpath("sub-article[@article-type!='translation']")

    @property
    def responses(self):
        return self.node.xpath("response")

    def content_nodes(self, xpath):
        """Nós `xpath` em front, front-stub, body e back deste texto (não dos sub-articles)."""
        return self.node.xpath(
            " | ".join(f"./{part}//{xpath}" for part in ("front", "front-stub", "body", "back"))
        )

    @property
    def attribs(self):
        return {
            "tag": self.tag,
            "id": self.id,
            "lang": self.lang,
            "article_type": self.article_type,
        }

    @property
    def attribs_parent_prefixed(self):
        return {
            "parent": self.tag,
            "parent_id": self.id,
            "parent_lang": self.lang,
            "parent_article_type": self.article_type,
            "original_article_type": self.original_article_type,
        }


def iter_fulltexts(xmltree, translations_only=False):
    """Fulltext do article e dos sub-articles (de qualquer nível) ou só das traduções."""
    xpath = (
        ". | ./sub-article[@article-type='translation']"
        if translations_only
        else ". | .//sub-article"
    )
    for node in xmltree.xpath(xpath):
        yield Fulltext(node)


class ArticleAndSubArticles:
    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def main_article_type(self):
        return self.xmltree.find(".").get("article-type")

    @property
    def main_lang(self):
        return self.xmltree.find(".").get(XML_LANG)

    @property
    def specific_use(self):
        return self.xmltree.find(".").get("specific-use")

    @property
    def dtd_version(self):
        return self.xmltree.find(".").get("dtd-version")

    @property
    def data(self):
        """Um dict por article (se tiver @article-type) e por sub-article."""
        items = []
        if self.main_article_type:
            items.append(
                {
                    "parent_name": "article",
                    "article_id": None,
                    "article_type": self.main_article_type,
                    "lang": self.main_lang,
                    "doi": _text(self.xmltree, './/article-meta/article-id[@pub-id-type="doi"]'),
                }
            )
        for node in self.xmltree.xpath(".//sub-article"):
            items.append(
                {
                    "parent_name": "sub-article",
                    "article_id": node.get("id"),
                    "article_type": node.get("article-type"),
                    "lang": node.get(XML_LANG),
                    "doi": _text(node, './/article-id[@pub-id-type="doi"]'),
                }
            )
        return items
