"""<ReferenceList>: título da ref-list e uma <Reference> por <ref> do article."""
import re

from lxml import etree as ET

from packtools.sps.models.references import XMLReferences

# pub-id-type -> IdType aceito pela DTD PubMed (art.id.type); os demais ficam de fora
ID_TYPES = {
    "doi": "doi",
    "pii": "pii",
    "pmcpid": "pmcpid",
    "pmpid": "pmpid",
    "pmid": "pubmed",
    "pubmed": "pubmed",
    "medline": "medline",
    "pmcid": "pmcid",
}

# DOI no link da referência (https://doi.org/10...., http://dx.doi.org/10....)
DOI_URL = re.compile(r"doi\.org/(10\.[^\s]+)")


def get_citation_ids(ref):
    """pub-id da referência e, sem pub-id doi, o DOI do ext-link (doi.org)."""
    ids = dict(ref.get("citation_ids") or {})
    if "doi" not in ids:
        match = DOI_URL.search(ref.get("ext_link_uri") or "")
        if match:
            ids["doi"] = match.group(1)
    return ids


def add_reference(reference_list, ref):
    reference = ET.SubElement(reference_list, "Reference")
    ET.SubElement(reference, "Citation").text = ref.get("mixed_citation")
    id_list = None
    for pub_id_type, value in get_citation_ids(ref).items():
        if pub_id_type in ID_TYPES:
            if id_list is None:
                id_list = ET.SubElement(reference, "ArticleIdList")
            ET.SubElement(id_list, "ArticleId", IdType=ID_TYPES[pub_id_type]).text = value


def add_reference_list(article, xml_tree):
    """<ReferenceList> se a ref-list tem <title> ou há referências; <Title> é opcional."""
    reference_list = None
    title = xml_tree.find("./back/ref-list/title")
    if title is not None:
        reference_list = ET.SubElement(article, "ReferenceList")
        ET.SubElement(reference_list, "Title").text = title.text
    for ref in XMLReferences(xml_tree).main_references:
        if reference_list is None:
            reference_list = ET.SubElement(article, "ReferenceList")
        add_reference(reference_list, ref)
