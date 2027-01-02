def xml_pmc_ref(xml_tree):
    """Remove mixed-citation de cada ref, mantendo element-citation."""
    refs = xml_tree.findall(".//ref")
    for ref in refs:
        ref.remove(ref.find("./mixed-citation"))
