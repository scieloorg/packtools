from lxml import etree as ET

from packtools.sps.models import article_abstract

JATS = "{http://www.ncbi.nlm.nih.gov/JATS1}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def _text(abstract):
    parts = [abstract.get("title")]
    for section in abstract.get("sections") or ():
        parts += [section.get("title"), section.get("p")]
    parts.append(abstract.get("p"))
    return " ".join(filter(None, parts))


def abstracts(xml_tree):
    """<jats:abstract> de cada resumo (do artigo, trans-abstract e das traduções)."""
    items = []
    for item in article_abstract.get_abstracts(xml_tree):
        if item and item.get("abstract"):
            node = ET.Element(f"{JATS}abstract", {XML_LANG: item["lang"]})
            ET.SubElement(node, f"{JATS}p").text = _text(item["abstract"])
            items.append(node)
    return items
