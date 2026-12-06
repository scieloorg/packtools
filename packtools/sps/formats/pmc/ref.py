def xml_pmc_ref(xml_tree):
    """Remove mixed-citation de cada ref, mantendo element-citation."""
    for mixed_citation in xml_tree.findall(".//ref/mixed-citation"):
        mixed_citation.getparent().remove(mixed_citation)
