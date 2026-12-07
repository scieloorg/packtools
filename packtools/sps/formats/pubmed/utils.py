"""Helpers comuns aos módulos do formato PubMed."""
from lxml import etree as ET

from packtools.sps.utils.xml_utils import process_xref

DATE_PARTS = ("year", "month", "day", "season")
# formatação do SPS -> formatação aceita pelo PubMed (%data da DTD)
INLINE_TAGS = {"italic": "i", "bold": "b", "underline": "u", "sup": "sup", "sub": "inf"}


def add_text(parent, tag, text, **attribs):
    """Acrescenta <tag **attribs>text</tag> a parent, se text não é None."""
    if text is not None:
        ET.SubElement(parent, tag, attribs).text = text


def add_formatted_text(parent, tag, node):
    """Acrescenta <tag> com o conteúdo de node, se node não é None.

    italic, bold, underline, sup e sub viram i, b, u, sup e inf; as demais
    tags e a formatação vazia saem e fica o texto delas; as xref de nota de
    rodapé saem inteiras."""
    if node is None:
        return
    element = process_xref(node)
    ET.strip_elements(element, ET.Comment, ET.PI, with_tail=False)
    for child in element.iterdescendants():
        if child.tag in INLINE_TAGS and (child.text or len(child)):
            child.tag = INLINE_TAGS[child.tag]
            child.attrib.clear()
        else:
            # outra tag ou formatação vazia (<sup/>): sai, fica o texto
            child.tag = "_strip"
    ET.strip_tags(element, "_strip")
    element.tag = tag
    element.attrib.clear()
    element.tail = None
    ET.cleanup_namespaces(element)
    parent.append(element)


def add_pub_date(parent, date, status):
    """Acrescenta <PubDate PubStatus=status> com Year, Month, Day e Season não vazios de date."""
    pub_date = ET.SubElement(parent, "PubDate", PubStatus=status)
    for part in DATE_PARTS:
        if date.get(part):
            ET.SubElement(pub_date, part.capitalize()).text = date[part]


def epub_status(issue):
    """PubStatus da data de publicação do artigo (pub-date pub).

    Sem volume nem número, o artigo ainda não está num fascículo: aheadofprint.
    issue: ArticleMetaIssue."""
    return "epublish" if issue.volume or issue.issue else "aheadofprint"
