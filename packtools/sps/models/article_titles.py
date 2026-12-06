"""Títulos do artigo: article-title, trans-title e os article-title das traduções."""
from packtools.sps.models.article_and_subarticles import XML_LANG
from packtools.sps.models.base_text_node import text_item
from packtools.sps.utils.xml_utils import node_text_without_fn_xref


class ArticleTitles:
    """Itens {lang, text, plain_text, html_text}; `text` mantém as subtags, exceto xref."""

    def __init__(self, xmltree, **html_params):
        # html_params: tags_to_keep, tags_to_keep_with_content,
        # tags_to_remove_with_content, tags_to_convert_to_html
        self.xmltree = xmltree
        self.html_params = html_params

    def _items(self, parent_xpath, title_xpath):
        for parent in self.xmltree.xpath(parent_xpath):
            node = parent.find(title_xpath)
            if node is not None:
                lang = parent.get(XML_LANG)
                yield {"text": node_text_without_fn_xref(node), **text_item(node, lang, **self.html_params)}

    @property
    def article_title(self):
        """Título principal ou None."""
        return next(self._items(".", ".//article-meta//article-title"), None)

    @property
    def article_title_list(self):
        """Título principal (ou None) seguido dos trans-title e dos títulos das traduções."""
        return [
            self.article_title,
            *self._items(".//article-meta//trans-title-group", "trans-title"),
            *self._items(".//sub-article[@article-type='translation']", ".//front-stub//article-title"),
        ]

    @property
    def article_title_dict(self):
        return {item["lang"]: item for item in self.article_title_list if item and item["lang"]}
