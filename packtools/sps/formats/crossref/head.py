import uuid
from datetime import datetime

from lxml import etree as ET


def get_timestamp():
    return datetime.now().strftime("%Y%m%d%H%M%S")


def get_doi_batch_id():
    return uuid.uuid4().hex


def setup_doi_batch_pipe():
    """
    Cria o elemento XML inicial padronizado.

    Returns
    -------
    lxml.etree._Element
        <doi_batch xmlns:ai="http://www.crossref.org/AccessIndicators.xsd"
        xmlns:jats="http://www.ncbi.nlm.nih.gov/JATS1"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xmlns="http://www.crossref.org/schema/4.4.0"
        xsi:schemaLocation="http://www.crossref.org/schema/4.4.0
        http://www.crossref.org/schemas/crossref4.4.0.xsd"/>
    """

    nsmap = {
        "ai": "http://www.crossref.org/AccessIndicators.xsd",
        "jats": "http://www.ncbi.nlm.nih.gov/JATS1",
        "xsi": "http://www.w3.org/2001/XMLSchema-instance",
        "xml": "http://www.w3.org/XML/1998/namespace",
    }

    el = ET.Element("doi_batch", nsmap=nsmap)
    el.set("version", "4.4.0")
    el.set("xmlns", "http://www.crossref.org/schema/4.4.0")
    el.set(
        "{http://www.w3.org/2001/XMLSchema-instance}schemaLocation",
        "http://www.crossref.org/schema/4.4.0 http://www.crossref.org/schemas/crossref4.4.0.xsd",
    )

    return el


def xml_crossref_head_pipe(xml_crossref):
    """
    Adiciona o elemento 'head' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    Returns
    -------
    lxml.etree._Element
        <?xml version="1.0" encoding="UTF-8"?>
        <doi_batch ...>
            <head />
        </doi_batch>
    """
    head = ET.Element("head")

    xml_crossref.append(head)


def xml_crossref_doi_batch_id_pipe(xml_crossref):
    """
    Adiciona o elemento 'doi_batch_id' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    Returns
    -------
    lxml.etree._Element
        <?xml version="1.0" encoding="UTF-8"?>
        <doi_batch ...>
            <head>
                <doi_batch_id>49d374553c5d48c0bdd54d25080e0045</doi_batch_id>
            </head>
        </doi_batch>
    """
    doi_batch_id = ET.Element("doi_batch_id")
    doi_batch_id.text = get_doi_batch_id()

    xml_crossref.find("./head").append(doi_batch_id)


def xml_crossref_timestamp_pipe(xml_crossref):
    """
    Adiciona o elemento 'timestamp' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    Returns
    -------
    lxml.etree._Element
        <?xml version="1.0" encoding="UTF-8"?>
        <doi_batch ...>
            <head>
                <timestamp>20230405112328</timestamp>
            </head>
        </doi_batch>
    """
    timestamp = ET.Element("timestamp")
    timestamp.text = get_timestamp()

    xml_crossref.find("./head").append(timestamp)


def xml_crossref_depositor_pipe(xml_crossref, data):
    """
    Adiciona o elemento 'depositor' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    data : dict
        Dicionário com dados suplementares para a criação do xml_crossref como, por exemplo:
        data = {
                    "depositor_name": depositor,
                    "depositor_email_address": name@domain.com
                }

    Returns
    -------
    lxml.etree._Element
        <?xml version="1.0" encoding="UTF-8"?>
        <doi_batch ...>
            <head>
                <depositor>
                    <depositor_name>depositor</depositor_name>
                    <email_address>name@domain.com</email_address>
                </depositor>
            </head>
        </doi_batch>
    """
    depositor = ET.Element("depositor")
    depositor_name = ET.Element("depositor_name")
    email_address = ET.Element("email_address")

    depositor_name.text = data.get("depositor_name")
    email_address.text = data.get("depositor_email_address")

    depositor.append(depositor_name)
    depositor.append(email_address)

    xml_crossref.find("./head").append(depositor)


def xml_crossref_registrant_pipe(xml_crossref, data):
    """
    Adiciona o elemento 'registrant' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    data : dict
        Dicionário com dados suplementares para a criação do xml_crossref como, por exemplo:
        data = {
                    "registrant": registrant
                }

    Returns
    -------
    lxml.etree._Element
        <?xml version="1.0" encoding="UTF-8"?>
        <doi_batch ...>
            <head>
                <registrant>registrant</registrant>
            </head>
        </doi_batch>
    """
    registrant = ET.Element("registrant")
    registrant.text = data.get("registrant")

    xml_crossref.find("./head").append(registrant)
