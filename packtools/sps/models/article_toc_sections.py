"""Seção de sumário (subj-group heading) do article e das traduções.

Módulo antigo, mantido para scms-upload; prefira
:mod:`packtools.sps.models.v2.article_toc_sections`.
"""
from packtools.sps.models.article_and_subarticles import XML_LANG
from packtools.sps.utils.xml_utils import node_text_without_fn_xref

HEADING = "subj-group[@subj-group-type='heading']/subject"


def _section(node, xpath):
    return {
        "lang": node.get(XML_LANG),
        "text": node_text_without_fn_xref(node.find(xpath)),
    }


class ArticleTocSections:
    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def article_section(self):
        """Lista com um item {lang, text} para o article."""
        return [_section(self.xmltree.find("."), f".//article-meta//{HEADING}")]

    @property
    def sub_article_section(self):
        """Lista com um item {lang, text} por sub-article de tradução."""
        return [
            _section(node, f".//front-stub//{HEADING}")
            for node in self.xmltree.xpath(".//sub-article[@article-type='translation']")
        ]
