from lxml import etree as ET


def add(parent, tag, text=None, **attrib):
    """Acrescenta a `parent` o elemento `tag`, com texto e atributos, e o devolve."""
    element = ET.SubElement(parent, tag, attrib)
    element.text = text
    return element


def add_text(parent, tag, text, **attrib):
    """Como add, mas só cria o elemento se houver texto."""
    if text:
        return add(parent, tag, text, **attrib)


def add_date(parent, tag, date, **attrib):
    """Elemento de data (month, day, year) a partir de um dates.Date; nada se não houver ano."""
    if date is None or not date.year:
        return None
    element = add(parent, tag, **attrib)
    add_text(element, "month", date.month and date.month.zfill(2))
    add_text(element, "day", date.day and date.day.zfill(2))
    add(element, "year", date.year)
    return element
