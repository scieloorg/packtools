"""Helpers comuns aos módulos do formato PubMed."""
from lxml import etree as ET

DATE_PARTS = ("year", "month", "day", "season")


def add_text(parent, tag, text, **attribs):
    """Acrescenta <tag **attribs>text</tag> a parent, se text não é None."""
    if text is not None:
        ET.SubElement(parent, tag, attribs).text = text


def add_pub_date(parent, date, status):
    """Acrescenta <PubDate PubStatus=status> com Year, Month, Day e Season não vazios de date."""
    pub_date = ET.SubElement(parent, "PubDate", PubStatus=status)
    for part in DATE_PARTS:
        if date.get(part):
            ET.SubElement(pub_date, part.capitalize()).text = date[part]
