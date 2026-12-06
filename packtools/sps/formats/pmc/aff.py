def xml_pmc_aff(xml_tree):
    """
    Em cada aff, troca institution, addr-line e country pelo texto de
    institution[@content-type='original'], posto depois do label.
    aff sem institution original fica como está.
    """
    for aff in xml_tree.findall(".//aff"):
        original = aff.find("./institution[@content-type='original']")
        if original is None:
            continue
        text = original.text
        for node in aff.xpath(".//institution | ./addr-line | ./country"):
            node.getparent().remove(node)
        label = aff.find("./label")
        if label is None:
            aff.text = text
        else:
            label.tail = text
