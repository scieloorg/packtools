from lxml import etree as ET

JATS = "{http://www.ncbi.nlm.nih.gov/JATS1}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

# resumo do artigo, trans-abstract e resumo das traduções; sem os de outros tipos (graphical, key-points...)
XPATH = (
    "front/article-meta/abstract[not(@abstract-type)]"
    " | front/article-meta/trans-abstract[not(@abstract-type)]"
    " | sub-article[@article-type='translation']/front-stub/abstract[not(@abstract-type)]"
)


def _text(node):
    return " ".join("".join(node.itertext()).split())


def _add_content(target, source):
    """Copia title, sec (recursivo) e p para jats:title, jats:sec e jats:p, só com o texto."""
    for child in source:
        if child.tag in ("title", "p"):
            text = _text(child)
            if text:
                ET.SubElement(target, f"{JATS}{child.tag}").text = text
        elif child.tag == "sec":
            # o JATS da Crossref exige title em sec; sem ele, o conteúdo fica no nível de cima
            title = child.find("title")
            has_title = title is not None and _text(title)
            _add_content(ET.SubElement(target, f"{JATS}sec") if has_title else target, child)


def abstracts(xml_tree):
    """<jats:abstract> de cada resumo (do artigo, trans-abstract e das traduções)."""
    article_lang = xml_tree.find(".").get(XML_LANG)
    items = []
    for source in xml_tree.xpath(XPATH):
        lang = source.get(XML_LANG) or source.getparent().getparent().get(XML_LANG) or article_lang
        node = ET.Element(f"{JATS}abstract", {XML_LANG: lang})
        _add_content(node, source)
        if len(node):
            items.append(node)
    return items
