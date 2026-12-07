from lxml import etree as ET

from packtools.sps.formats.crossref.utils import add_text
from packtools.sps.models import references

FIELDS = (
    ("volume", "volume"),
    ("issue", "issue"),
    ("first_page", "fpage"),
    ("cYear", "year"),
)


def _first_author(item):
    """Sobrenome e prenome da primeira pessoa ou o primeiro collab."""
    author = (item.get("all_authors") or [{}])[0]
    if author.get("surname"):
        return " ".join(filter(None, (author["surname"], author.get("given-names"))))
    return (author.get("collab") or [None])[0]


def citation(item, key):
    """<citation> de uma referência."""
    node = ET.Element("citation", key=key)
    is_journal = item.get("publication_type") == "journal"
    # periódico: source é o título do periódico; nos demais (livro, tese...), o título da obra
    add_text(node, "journal_title", item.get("source") if is_journal else None)
    add_text(node, "author", _first_author(item))
    for tag, field in FIELDS:
        add_text(node, tag, item.get(field))
    add_text(node, "volume_title", None if is_journal else item.get("source"))
    add_text(node, "article_title", item.get("article_title"))
    return node


def citation_list(xml_tree):
    """<citation_list> com as referências, ou None se não houver."""
    node = ET.Element("citation_list")
    for index, item in enumerate(references.XMLReferences(xml_tree).items, 1):
        node.append(citation(item, f"ref{index}"))
    return node if len(node) else None
