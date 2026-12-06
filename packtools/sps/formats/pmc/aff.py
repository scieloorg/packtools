def xml_pmc_aff(xml_tree):
    """
    Em cada aff, troca institution, addr-line e country pelo texto de
    institution[@content-type='original'], posto depois do label.
    """
    affs = xml_tree.findall(".//aff")
    for aff in affs:
        aff_institution = aff.find("./institution[@content-type='original']").text

        for institution in aff.findall(".//institution"):
            aff.remove(institution)

        aff.remove(aff.find("./addr-line"))

        aff.remove(aff.find("./country"))

        node_label = aff.find("./label")

        if node_label is not None:
            node_label.tail = aff_institution
        else:
            aff.text = aff_institution
