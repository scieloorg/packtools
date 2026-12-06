def xml_pmc_ref(xml_tree):
    """Remove mixed-citation de cada ref, mantendo element-citation."""
    for node in xml_tree.findall(".//ref/mixed-citation"):
        node.getparent().remove(node)
