from lxml import etree as ET

from packtools.sps.formats.pmc.aff import xml_pmc_aff
from packtools.sps.formats.pmc.article_type import xml_pmc_article_type
from packtools.sps.formats.pmc.contrib import xml_pmc_contrib
from packtools.sps.formats.pmc.data_availability import xml_pmc_data_availability
from packtools.sps.formats.pmc.floats import xml_pmc_floats
from packtools.sps.formats.pmc.fn import xml_pmc_fn
from packtools.sps.formats.pmc.funding import xml_pmc_funding
from packtools.sps.formats.pmc.ids import xml_pmc_ids
from packtools.sps.formats.pmc.license import ALI, xml_pmc_license
from packtools.sps.formats.pmc.pub_date import xml_pmc_pub_date
from packtools.sps.formats.pmc.ref import xml_pmc_ref
from packtools.sps.formats.pmc.related_article import xml_pmc_related_article
from packtools.sps.formats.pmc.supplementary import xml_pmc_supplementary
from packtools.sps.formats.pmc.version import xml_pmc_version


def pipeline_pmc(xml_tree, pretty_print=True):
    """Converte xml_tree (alterando-o) para PMC (JATS 1.3) e devolve o XML como str."""
    root = xml_tree.getroot() if hasattr(xml_tree, "getroot") else xml_tree
    xml_pmc_aff(root)
    xml_pmc_ref(root)
    xml_pmc_fn(root)
    xml_pmc_data_availability(root)
    xml_pmc_contrib(root)
    xml_pmc_article_type(root)
    xml_pmc_related_article(root)
    xml_pmc_pub_date(root)
    xml_pmc_funding(root)
    xml_pmc_supplementary(root)
    xml_pmc_floats(root)
    xml_pmc_ids(root)
    if xml_pmc_license(root):
        # declara xmlns:ali uma vez, na raiz
        ET.cleanup_namespaces(root, top_nsmap={"ali": ALI}, keep_ns_prefixes=list(root.nsmap))
    doctype = xml_pmc_version(root)
    return ET.tostring(root, pretty_print=pretty_print, encoding="utf-8", doctype=doctype).decode("utf-8")
