def xml_pmc_aff(xml_tree):
    """
    Em cada aff, troca institution, addr-line e country pelo texto de
    institution[@content-type='original'], posto depois do label.
    aff sem institution original fica como está.
    """
    affs = xml_tree.findall(".//aff")
    for aff in affs:
        original = aff.find("./institution[@content-type='original']")
        if original is None:
            continue
        aff_institution = original.text

        for institution in aff.findall(".//institution"):
            institution.getparent().remove(institution)

        for node in aff.findall("./addr-line") + aff.findall("./country"):
            aff.remove(node)

        node_label = aff.find("./label")

        if node_label is not None:
            node_label.tail = aff_institution
        else:
            aff.text = aff_institution
