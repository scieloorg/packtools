from lxml import etree as ET


def add(parent, tag, text=None, **attrib):
    """Acrescenta a `parent` o elemento `tag`, com texto e atributos, e o devolve."""
    element = ET.SubElement(parent, tag, attrib)
    element.text = text
    return element
