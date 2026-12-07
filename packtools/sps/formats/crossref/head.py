import uuid
from datetime import datetime

from lxml import etree as ET

from packtools.sps.formats.crossref.utils import add

NSMAP = {
    "ai": "http://www.crossref.org/AccessIndicators.xsd",
    "fr": "http://www.crossref.org/fundref.xsd",
    "jats": "http://www.ncbi.nlm.nih.gov/JATS1",
    "rel": "http://www.crossref.org/relations.xsd",
    "xsi": "http://www.w3.org/2001/XMLSchema-instance",
    "xml": "http://www.w3.org/XML/1998/namespace",
}
VERSION = "5.5.0"
SCHEMA = f"http://www.crossref.org/schema/{VERSION}"
SCHEMA_LOCATION = f"{SCHEMA} https://data.crossref.org/schemas/crossref{VERSION}.xsd"


def get_timestamp():
    return datetime.now().strftime("%Y%m%d%H%M%S")


def get_doi_batch_id():
    return uuid.uuid4().hex


def doi_batch():
    """Raiz do depósito: <doi_batch>, com os namespaces e o schema da Crossref."""
    root = ET.Element("doi_batch", nsmap=NSMAP)
    root.set("version", VERSION)
    root.set("xmlns", SCHEMA)
    root.set(f"{{{NSMAP['xsi']}}}schemaLocation", SCHEMA_LOCATION)
    return root


def add_head(doi_batch, data):
    """<head>: doi_batch_id, timestamp, depositor e registrant (estes vêm de `data`)."""
    head = add(doi_batch, "head")
    add(head, "doi_batch_id", get_doi_batch_id())
    add(head, "timestamp", get_timestamp())
    depositor = add(head, "depositor")
    add(depositor, "depositor_name", data.get("depositor_name"))
    add(depositor, "email_address", data.get("depositor_email_address"))
    add(head, "registrant", data.get("registrant"))
    return head
