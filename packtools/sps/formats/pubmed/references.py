"""<ReferenceList>: título da ref-list e uma <Reference> por <ref> do article."""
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


def add_reference(reference_list, ref):
    reference = ET.SubElement(reference_list, "Reference")
    ET.SubElement(reference, "Citation").text = ref.get("mixed_citation")
    id_list = None
    for pub_id_type, value in (ref.get("citation_ids") or {}).items():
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
