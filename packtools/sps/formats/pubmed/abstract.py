"""<Abstract> (resumo principal) e <OtherAbstract> (os demais idiomas)."""
from lxml import etree as ET

from packtools.sps.models.article_abstract import get_abstracts


def section_label(section):
    """"Objective:" -> "OBJECTIVE"."""
    return (section.get("title") or "").strip().rstrip(":").strip().upper()


def abstract_element(tag, abstract, **attribs):
    """<tag> com um <AbstractText Label> por seção ou, sem seções com título,
    com o texto do resumo."""
    element = ET.Element(tag, attribs)
    sections = abstract.get("sections") or []
    if any(section.get("title") for section in sections):
        for section in sections:
            label = section_label(section)
            ET.SubElement(element, "AbstractText", Label=label).text = section.get("p")
    elif sections:
        element.text = " ".join(section["p"] for section in sections if section.get("p"))
    else:
        element.text = abstract.get("p")
    return element


def add_abstracts(article, xml_tree):
    """Abstract com o resumo principal e um OtherAbstract para cada um dos
    demais (trans-abstract e resumos dos sub-articles) em outro idioma.

    Fica de fora o resumo sem idioma (OtherAbstract/@Language é obrigatório)."""
    abstracts = get_abstracts(xml_tree)
    main = next(abstracts)
    if main is None:
        return
    article.append(abstract_element("Abstract", main["abstract"]))
    for item in abstracts:
        if item["lang"] not in (main["lang"], None):
            article.append(abstract_element("OtherAbstract", item["abstract"], Language=item["lang"]))
