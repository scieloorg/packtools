from packtools.sps.models.article_and_subarticles import XML_LANG


class Rendition:
    def __init__(self, node, is_main_language=False):
        self.node = node
        self.is_main_language = is_main_language

    @property
    def language(self):
        return self.node.get(XML_LANG)


class ArticleRenditions:
    """Uma rendition para o article e uma para cada sub-article de tradução."""

    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def article_renditions(self):
        translations = self.xmltree.xpath(".//sub-article[@article-type='translation']")
        return [Rendition(self.xmltree.find("."), True)] + [Rendition(n) for n in translations]
