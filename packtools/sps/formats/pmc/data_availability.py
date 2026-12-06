# PMC: a declaração de disponibilidade de dados é um sec sec-type="data-availability"
# no back. https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/dobs/#dob-das
from lxml import etree as ET


def xml_pmc_data_availability(xml_tree):
    """
    Troca cada fn[@fn-type='data-availability'] de um fn-group do back por um
    sec[@sec-type='data-availability'] posto antes do fn-group; o label vira
    title. fn-group que fica vazio sai.
    """
    for fn in xml_tree.xpath(".//back/fn-group/fn[@fn-type='data-availability']"):
        fn_group = fn.getparent()
        fn_group.addprevious(to_sec(fn))
        if fn_group.find("fn") is None:
            fn_group.getparent().remove(fn_group)


def to_sec(fn):
    sec = ET.Element("sec", {"sec-type": "data-availability"})
    for name in ("id", "specific-use"):
        if fn.get(name):
            sec.set(name, fn.get(name))
    sec.text = fn.text
    label = fn.find("label")
    if label is not None:
        label.tag = "title"
    sec.extend(fn)
    sec.tail = fn.tail
    fn.getparent().remove(fn)
    return sec
