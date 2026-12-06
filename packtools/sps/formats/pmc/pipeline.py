from lxml import etree as ET

from packtools.sps.formats.pmc.aff import xml_pmc_aff
from packtools.sps.formats.pmc.ref import xml_pmc_ref


def pipeline_pmc(xml_tree, pretty_print=True):
    """Converte xml_tree (alterando-o) para PMC e devolve o XML como str."""
    xml_pmc_aff(xml_tree)
    xml_pmc_ref(xml_tree)
    return ET.tostring(xml_tree, pretty_print=pretty_print, encoding="utf-8").decode("utf-8")
