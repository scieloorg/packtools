"""Resumos (<abstract>, <trans-abstract>) do article e dos sub-articles, por tipo.

O scms-upload usa `XMLAbstracts(xmltree).get_abstracts()` (chaves text e lang);
a validação usa os demais dados.
"""
from packtools.sps.models.article_and_subarticles import XML_LANG
from packtools.sps.models.base_text_node import text_item
from packtools.sps.utils.xml_utils import node_plain_text


def _raw_text_excluding_title(node):
    # XML legado: texto direto em <abstract>, fora de <p>/<sec>
    text = " ".join(t.strip() for t in node.itertext() if t.strip())
    title = node.find("title")
    if title is not None:
        title_text = " ".join(t.strip() for t in title.itertext() if t.strip())
        if title_text and text.startswith(title_text):
            text = text[len(title_text):].strip()
    return text


def _text(node):
    """Texto do resumo: títulos e p das seções, ou os p, ou o texto solto (sem o título)."""
    sections = node.xpath("sec")
    if sections:
        parts = [node_plain_text(sec.find(tag)) for sec in sections for tag in ("title", "p")]
    else:
        parts = [node_plain_text(p) for p in node.xpath("p")] or [_raw_text_excluding_title(node)]
    return " ".join(part for part in parts if part)


def abstract_data(node, lang):
    item = lambda n: text_item(n, lang)
    title = item(node.find("title"))
    graphic = node.find(".//graphic")
    kwd_groups = node.getparent().xpath(f'kwd-group[@xml:lang="{lang}"]') if node.getparent() is not None else []
    return {
        "xml": f'<{node.tag} xml:lang="{lang}">' if lang else f"<{node.tag}>",
        "abstract_type": node.get("abstract-type"),
        "lang": lang,
        "title": {"html_text": title["html_text"], "plain_text": title["plain_text"]},
        "p": [item(p) for p in node.xpath("p")],
        "list_items": [item(i) for i in node.xpath(".//list//item")],
        "kwds": [item(kwd) for group in kwd_groups for kwd in group.xpath("kwd")],
        "text": _text(node),
        "graphic_href": graphic.get("{http://www.w3.org/1999/xlink}href") if graphic is not None else None,
    }


class XMLAbstracts:
    def __init__(self, xmltree):
        self.xmltree = xmltree
        self.lang = xmltree.find(".").get(XML_LANG)

    def get_abstracts(self, abstract_type=None):
        """Resumos do tipo dado (None: sem @abstract-type); primeiro os do article, depois os dos sub-articles.

        Nos sub-articles, o idioma vem do nó ou do sub-article, nunca do article.
        """
        type_filter = f'[@abstract-type="{abstract_type}"]' if abstract_type else "[not(@abstract-type)]"
        for node in self.xmltree.xpath(
            f".//abstract{type_filter}[not(ancestor::sub-article)] | "
            f".//trans-abstract{type_filter}[not(ancestor::sub-article)]"
        ):
            yield abstract_data(node, node.get(XML_LANG) or self.lang)
        for node in self.xmltree.xpath(
            f".//sub-article//abstract{type_filter} | .//sub-article//trans-abstract{type_filter}"
        ):
            yield abstract_data(node, node.get(XML_LANG) or node.xpath("ancestor::sub-article[1]")[0].get(XML_LANG))
