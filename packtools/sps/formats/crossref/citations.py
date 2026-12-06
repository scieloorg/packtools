from lxml import etree as ET

from packtools.sps.formats.crossref.utils import add_text
from packtools.sps.models import references

FIELDS = (
    ("volume", "volume"),
    ("issue", "issue"),
    ("first_page", "fpage"),
    ("cYear", "year"),
    ("article_title", "article_title"),
)


def _first_author(item):
    author = (item.get("all_authors") or [{}])[0]
    names = (author.get("surname"), author.get("given-names"))
    return " ".join(names) if all(names) else None


def citation_list(xml_tree):
    """<citation_list> com as referências, ou None se não houver."""
    node = ET.Element("citation_list")
    for index, item in enumerate(references.XMLReferences(xml_tree).items, 1):
        citation = ET.SubElement(node, "citation", key=f"ref{index}")
        add_text(citation, "journal_title", item.get("source"))
        add_text(citation, "author", _first_author(item))
        for tag, key in FIELDS:
            add_text(citation, tag, item.get(key))
    return node if len(node) else None
