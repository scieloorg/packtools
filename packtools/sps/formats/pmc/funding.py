# PMC: cada award-group com uma só funding-source.
# https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/dobs/#dob-fundinfo
import copy


def xml_pmc_funding(xml_tree):
    """
    Divide o award-group com várias funding-source em um award-group por
    funding-source, cada um com os award-id do original.
    """
    for award_group in xml_tree.xpath(".//award-group[count(funding-source) > 1]"):
        sources = award_group.findall("funding-source")
        for source in sources[1:]:
            award_group.remove(source)
        for source in reversed(sources[1:]):
            new_group = copy.deepcopy(award_group)
            new_group.attrib.pop("id", None)
            new_group.replace(new_group.find("funding-source"), source)
            award_group.addnext(new_group)
