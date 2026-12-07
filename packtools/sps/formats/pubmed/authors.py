"""<AuthorList>: nome, afiliações e ORCID de cada autor do article."""
from lxml import etree as ET

from packtools.sps.formats.pubmed.utils import add_text
from packtools.sps.models.article_contribs import contrib_data
from packtools.sps.utils.xml_utils import get_node_without_subtag


# contrib-type dos autores; sem contrib-type, o contrib é tomado como autor
AUTHOR_TYPES = (None, "author")
# @equal-contrib do <contrib> -> Author/@EqualContrib
EQUAL_CONTRIB = {"yes": "Y", "no": "N"}


def get_affiliations(xml_tree):
    """{id: (texto, [(Source, id)])} de todos os <aff>.

    texto: o de institution[@content-type="original"], com os espaços e
    quebras de linha normalizados; ids: os institution-id do <aff>, com
    Source = institution-id-type em maiúsculas (ROR, ISNI...).
    Com id repetido (article e sub-article), fica o primeiro."""
    affiliations = {}
    for node in xml_tree.xpath(".//aff[@id]"):
        original = node.find('institution[@content-type="original"]')
        text = " ".join((get_node_without_subtag(original) or "").split())
        ids = [
            (item.get("institution-id-type").upper(), item.text.strip())
            for item in node.iterfind(".//institution-id")
            if item.get("institution-id-type") and item.text and item.text.strip()
        ]
        affiliations.setdefault(node.get("id"), (text, ids))
    return affiliations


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


def add_affiliations(author, affiliations):
    """Affiliation direto no autor, se é uma só e sem identificador; senão,
    um <AffiliationInfo> (Affiliation, Identifier*) para cada.

    affiliations: [(texto, [(Source, id)])]."""
    if len(affiliations) == 1 and not affiliations[0][1]:
        add_text(author, "Affiliation", affiliations[0][0])
        return
    for text, ids in affiliations:
        info = ET.SubElement(author, "AffiliationInfo")
        add_text(info, "Affiliation", text)
        for source, value in ids:
            add_text(info, "Identifier", value, Source=source)


def add_author(author_list, contrib, affiliations, equal_contrib=None):
    """affiliations: get_affiliations; equal_contrib: @equal-contrib do <contrib>."""
    author = ET.SubElement(author_list, "Author")
    if equal_contrib in EQUAL_CONTRIB:
        author.set("EqualContrib", EQUAL_CONTRIB[equal_contrib])
    add_name(author, contrib)
    add_affiliations(
        author,
        [affiliations[xref["rid"]] for xref in contrib.get("contrib_xref") or [] if xref["rid"] in affiliations],
    )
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
            affiliations = get_affiliations(xml_tree)
        add_author(author_list, contrib, affiliations, node.get("equal-contrib"))
