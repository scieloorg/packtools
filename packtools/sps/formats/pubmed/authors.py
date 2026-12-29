"""<AuthorList>: nome, afiliações e ORCID de cada contrib do article."""
from lxml import etree as ET

from packtools.sps.formats.pubmed.utils import add_text
from packtools.sps.models.article_contribs import XMLContribs
from packtools.sps.utils.xml_utils import get_node_without_subtag


def get_aff_originals(xml_tree):
    """{id: texto de institution[@content-type="original"]} dos <aff> filhos
    do primeiro article-meta, front-stub e contrib-group."""
    originals = {}
    for xpath in (".//article-meta", ".//front-stub", ".//contrib-group"):
        parent = xml_tree.find(xpath)
        for node in [] if parent is None else parent.findall("aff"):
            original = node.find('institution[@content-type="original"]')
            originals[node.get("id")] = get_node_without_subtag(original) or ""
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
    affiliations = [aff_originals[aff["id"]] for aff in contrib.get("affs") or []]
    for affiliation in affiliations:
        # com mais de uma afiliação, cada uma vai num <AffiliationInfo>
        parent = ET.SubElement(author, "AffiliationInfo") if len(affiliations) > 1 else author
        add_text(parent, "Affiliation", affiliation)
    orcid = contrib.get("contrib_ids", {}).get("orcid")
    if orcid:
        add_text(author, "Identifier", "http://orcid.org/" + orcid, Source="orcid")


def add_author_list(article, xml_tree):
    author_list = None
    for contrib in XMLContribs(xml_tree).contribs:
        if not contrib.get("contrib_name") and not contrib.get("collab"):
            # <anonymous/> ou contrib sem nome: não há o que declarar
            continue
        if author_list is None:
            author_list = ET.SubElement(article, "AuthorList")
            aff_originals = get_aff_originals(xml_tree)
        add_author(author_list, contrib, aff_originals)
