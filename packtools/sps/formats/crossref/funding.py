from lxml import etree as ET

FR = "{http://www.crossref.org/fundref.xsd}"


def _texts(award_group, tag):
    return [text for node in award_group.findall(tag) if (text := " ".join("".join(node.itertext()).split()))]


def funding(xml_tree):
    """<fr:program> com um fundgroup (funder_name e award_number) por <award-group> do artigo, ou None."""
    program = ET.Element(f"{FR}program", name="fundref")
    # só o funding-group do artigo: o das traduções repete os mesmos financiamentos
    for award_group in xml_tree.xpath("front/article-meta/funding-group/award-group"):
        funders = _texts(award_group, "funding-source")
        if not funders:
            continue
        group = ET.SubElement(program, f"{FR}assertion", name="fundgroup")
        for name, values in (("funder_name", funders), ("award_number", _texts(award_group, "award-id"))):
            for value in values:
                ET.SubElement(group, f"{FR}assertion", name=name).text = value
    return program if len(program) else None
