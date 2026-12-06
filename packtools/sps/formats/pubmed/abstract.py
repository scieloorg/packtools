"""<Abstract> (resumo principal) e <OtherAbstract> (os demais idiomas)."""
from lxml import etree as ET

from packtools.sps.models.article_abstract import get_abstracts


def abstract_element(tag, abstract, **attribs):
    """<tag> com um <AbstractText Label> por seção ou, sem seções, com o texto do resumo."""
    element = ET.Element(tag, attribs)
    if abstract.get("sections"):
        for section in abstract["sections"]:
            # "OBJECTIVE:" -> Label="OBJECTIVE"
            label = section.get("title").upper()[:-1]
            ET.SubElement(element, "AbstractText", Label=label).text = section.get("p")
    else:
        element.text = abstract.get("p")
    return element


def add_abstracts(article, xml_tree):
    abstracts = get_abstracts(xml_tree)
    main = next(abstracts)
    if main is None:
        return
    try:
        article.append(abstract_element("Abstract", main["abstract"]))
    except AttributeError:
        # seção sem <title>: o resumo fica de fora
        pass
    try:
        for item in abstracts:
            if item["lang"] != main["lang"]:
                article.append(
                    abstract_element("OtherAbstract", item["abstract"], Language=item["lang"])
                )
    except AttributeError:
        # seção sem <title>: este resumo e os seguintes ficam de fora
        pass
