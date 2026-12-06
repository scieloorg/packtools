# PMC: element-citation sem pontuação; a mesma citação em dois formatos vai em
# citation-alternatives. https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/tags/#el-citation-alternatives
from lxml import etree as ET


def xml_pmc_ref(xml_tree):
    """
    Em cada ref com um element-citation e um mixed-citation, põe os dois em
    citation-alternatives. Tira do element-citation o texto solto (pontuação)
    entre os elementos.
    """
    for ref in xml_tree.findall(".//ref"):
        element_citations = ref.findall("element-citation")
        for element_citation in element_citations:
            remove_loose_text(element_citation)
        mixed_citations = ref.findall("mixed-citation")
        if len(element_citations) == len(mixed_citations) == 1:
            wrap(ref, element_citations[0], mixed_citations[0])


def remove_loose_text(element_citation):
    for node in (element_citation, *element_citation.iter("person-group")):
        if node.text and node.text.strip():
            node.text = None
        for child in node:
            if child.tail and child.tail.strip():
                child.tail = None


def wrap(ref, element_citation, mixed_citation):
    first = min(element_citation, mixed_citation, key=ref.index)
    alternatives = ET.Element("citation-alternatives")
    alternatives.tail = first.tail
    first.addprevious(alternatives)
    alternatives.extend((element_citation, mixed_citation))
