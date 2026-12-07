# PMC: supplementary-material descreve o arquivo com media ou graphic e pode ter
# label e caption. https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/dobs/#dob-suppm
from lxml import etree as ET

XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
FILE_ATTRIBUTES = (XLINK_HREF, "mimetype", "mime-subtype")


def xml_pmc_supplementary(xml_tree):
    """
    Em cada supplementary-material: o texto solto (sem elementos) vai para
    caption/p, e o arquivo de @xlink:href ganha um media, se não houver
    media nem graphic.
    """
    for supplementary in xml_tree.iter("supplementary-material"):
        if len(supplementary) == 0 and (supplementary.text or "").strip():
            text_to_caption(supplementary)
        if supplementary.get(XLINK_HREF) and supplementary.find("media") is None and supplementary.find("graphic") is None:
            supplementary.append(media(supplementary))


def text_to_caption(supplementary):
    caption = ET.SubElement(supplementary, "caption")
    ET.SubElement(caption, "p").text = supplementary.text.strip()
    supplementary.text = None


def media(supplementary):
    return ET.Element("media", {name: supplementary.get(name) for name in FILE_ATTRIBUTES if supplementary.get(name)})
