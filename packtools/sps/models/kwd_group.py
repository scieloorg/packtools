"""<kwd-group> de <article-meta> e dos <sub-article>."""
from packtools.sps.models.article_and_subarticles import XML_LANG
from packtools.sps.models.base_text_node import text_item
from packtools.sps.utils import xml_utils


def _kwd_groups(xmltree):
    """(article-meta ou sub-article, kwd-group), na ordem do documento."""
    for node in xmltree.xpath(".//article-meta | .//sub-article"):
        for group in node.xpath(".//kwd-group"):
            yield node, group


class KwdGroup:
    def __init__(self, xmltree):
        self._xmltree = xmltree

    def extract_kwd_data_with_lang_text(self, subtag, **html_params):
        """[{"lang", "text"}]; subtag=True: texto com subtags (html_params), senão texto puro."""
        items = []
        for node, group in _kwd_groups(self._xmltree):
            lang = group.get(XML_LANG, node.get(XML_LANG))
            for kwd in group.xpath("kwd"):
                if subtag:
                    text = xml_utils.process_subtags(kwd, **html_params)
                else:
                    text = xml_utils.node_plain_text(kwd)
                items.append({"lang": lang, "text": text})
        return items

    def extract_kwd_extract_data_by_lang(self, subtag, **html_params):
        """{lang: [texto, ...]}"""
        data = {}
        for item in self.extract_kwd_data_with_lang_text(subtag, **html_params):
            data.setdefault(item["lang"], []).append(item["text"])
        return data


class ArticleKeywords:
    def __init__(self, xmltree):
        self._xmltree = xmltree
        self.html_params = {}

    def configure(
        self,
        tags_to_keep=None,
        tags_to_keep_with_content=None,
        tags_to_remove_with_content=None,
        tags_to_convert_to_html=None,
    ):
        self.html_params = dict(
            tags_to_keep=tags_to_keep,
            tags_to_keep_with_content=tags_to_keep_with_content,
            tags_to_remove_with_content=tags_to_remove_with_content,
            tags_to_convert_to_html=tags_to_convert_to_html,
        )
        return self

    @property
    def items(self):
        """Um {"lang", "plain_text", "html_text"} por <kwd>."""
        article_lang = self._xmltree.find(".").get(XML_LANG)
        for node, group in _kwd_groups(self._xmltree):
            lang = group.get(XML_LANG) or node.get(XML_LANG) or article_lang
            for kwd in group.xpath("kwd"):
                yield text_item(kwd, lang, **self.html_params)

    @property
    def items_by_lang(self):
        data = {}
        for item in self.items:
            data.setdefault(item["lang"], []).append(item)
        return data
