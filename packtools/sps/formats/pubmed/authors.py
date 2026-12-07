"""<AuthorList>: nome, afiliações e ORCID de cada autor do article."""
from lxml import etree as ET

from packtools.sps.formats.pubmed.utils import add_text
from packtools.sps.models.article_contribs import contrib_data
from packtools.sps.utils.xml_utils import get_node_without_subtag


# contrib-type dos autores; sem contrib-type, o contrib é tomado como autor
AUTHOR_TYPES = (None, "author")


def get_aff_originals(xml_tree):
    """{id: texto de institution[@content-type="original"]} de todos os <aff>,
    com os espaços e quebras de linha normalizados.

    Com id repetido (article e sub-article), fica o primeiro."""
    originals = {}
    for node in xml_tree.xpath(".//aff[@id]"):
        original = node.find('institution[@content-type="original"]')
        text = get_node_without_subtag(original) or ""
        originals.setdefault(node.get("id"), " ".join(text.split()))
    return originals


def add_name(author, contrib):
    """FirstName e LastName ou, para <collab>, CollectiveName.

    Com um nome só, ele vai em LastName e FirstName fica vazio (EmptyYN="Y")."""
    if contrib.get("collab"):
        add_text(author, "CollectiveName", contrib["collab"])
        return
    name = contrib.get("contrib_name", {})
    first, last = name.get("given-names"), name.get("surname")
    if not last:
        first, last = None, first
    if first:
        add_text(author, "FirstName", first)
    else:
        ET.SubElement(author, "FirstName", EmptyYN="Y")
    add_text(author, "LastName", last)
    add_text(author, "Suffix", name.get("suffix"))


def add_author(author_list, contrib, aff_originals):
    author = ET.SubElement(author_list, "Author")
    add_name(author, contrib)
    affiliations = [
        aff_originals[xref["rid"]] for xref in contrib.get("contrib_xref") or [] if xref["rid"] in aff_originals
    ]
    for affiliation in affiliations:
        # com mais de uma afiliação, cada uma vai num <AffiliationInfo>
        parent = ET.SubElement(author, "AffiliationInfo") if len(affiliations) > 1 else author
        add_text(parent, "Affiliation", affiliation)
    orcid = contrib.get("contrib_ids", {}).get("orcid")
    if orcid:
        add_text(author, "Identifier", "http://orcid.org/" + orcid, Source="orcid")


def add_author_list(article, xml_tree):
    """<AuthorList> com os contrib autores do article (sem os dos sub-articles)."""
    author_list = None
    for node in xml_tree.xpath("./front/article-meta//contrib-group//contrib"):
        contrib = contrib_data(node)
        if contrib.get("contrib_type") not in AUTHOR_TYPES:
            # tradutor, editor etc. não são autores
            continue
        name = contrib.get("contrib_name") or {}
        if not (name.get("surname") or name.get("given-names") or contrib.get("collab")):
            # <anonymous/>, contrib sem nome ou só com prefix: não há o que declarar
            continue
        if author_list is None:
            author_list = ET.SubElement(article, "AuthorList")
            aff_originals = get_aff_originals(xml_tree)
        add_author(author_list, contrib, aff_originals)
