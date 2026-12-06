"""Resumos (<abstract>, <trans-abstract>) do article e dos sub-articles.

- `ArticleAbstract`: resumos sem @abstract-type como {lang, plain_text, html_text}.
- `get_main_abstract`, `get_abstracts`, `get_abstracts_by_lang`: usados pelos
  formatos (crossref, pubmed, oai_dc, oai_dc_agris, am); `style="inline"` dá
  o texto do resumo numa str, `style=None` dá {title, lang, sections, p}.
"""
from packtools.sps.models.article_and_subarticles import XML_LANG
from packtools.sps.models.base_text_node import text_item
from packtools.sps.utils.xml_utils import get_node_without_subtag

STANDARD = "[not(@abstract-type)]"


class ArticleAbstract:
    """Resumos sem @abstract-type: o do article, os dos sub-articles e os trans-abstracts."""

    def __init__(self, xmltree):
        self._xmltree = xmltree
        self.configure()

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

    def _nodes(self):
        main_lang = self._xmltree.find(".").get(XML_LANG)
        for node in self._xmltree.xpath(f".//article-meta//abstract{STANDARD}")[:1]:
            yield node, node.get(XML_LANG) or main_lang
        # Comportamento herdado (o core depende da saída): cada sub-article
        # recebe o PRIMEIRO abstract de front-stub do documento inteiro, não o seu.
        for node in self._xmltree.xpath(f".//front-stub//abstract{STANDARD}")[:1]:
            for sub_article in self._xmltree.xpath(".//sub-article"):
                yield node, sub_article.get(XML_LANG) or node.get(XML_LANG)
        for node in self._xmltree.xpath(f".//article-meta//trans-abstract{STANDARD}"):
            yield node, node.get(XML_LANG) or main_lang

    def get_abstracts(self):
        """{lang, plain_text, html_text} de cada resumo."""
        for node, lang in self._nodes():
            yield text_item(node, lang, **self.html_params)

    def get_abstracts_by_lang(self):
        return {item["lang"]: item for item in self.get_abstracts()}


def _structured(node):
    out = {"title": get_node_without_subtag(node.find("title")), "lang": node.get(XML_LANG)}
    sections = node.xpath("sec")
    if sections:
        out["sections"] = [
            {
                "title": get_node_without_subtag(sec.find("title")),
                "p": get_node_without_subtag(sec.find("p")),
            }
            for sec in sections
        ]
    p = node.find("p")
    if p is not None:
        out["p"] = get_node_without_subtag(p).strip()
    return out


def _item(node, lang, style):
    if style == "inline":
        return {"lang": lang, "abstract": get_node_without_subtag(node, remove_extra_spaces=True)}
    abstract = _structured(node)
    abstract["lang"] = lang
    return {"lang": lang, "abstract": abstract}


def get_main_abstract(xmltree, style=None):
    """{lang, abstract} do primeiro <abstract> sem @abstract-type, ou None."""
    for node in xmltree.xpath(f".//abstract{STANDARD}")[:1]:
        lang = node.get(XML_LANG) or xmltree.find(".").get(XML_LANG)
        return _item(node, lang, style)


def get_abstracts(xmltree, style=None):
    """{lang, abstract}: o principal (None se não houver), os trans-abstracts e os dos sub-articles."""
    yield get_main_abstract(xmltree, style)
    for node in xmltree.xpath(".//trans-abstract"):
        yield _item(node, node.get(XML_LANG), style)
    for sub_article in xmltree.xpath(".//sub-article"):
        for node in sub_article.xpath(f".//abstract{STANDARD}")[:1]:
            yield _item(node, node.get(XML_LANG) or sub_article.get(XML_LANG), style)


def get_abstracts_by_lang(xmltree, style=None):
    """{lang: abstract}"""
    return {item["lang"]: item["abstract"] for item in get_abstracts(xmltree, style) if item}
