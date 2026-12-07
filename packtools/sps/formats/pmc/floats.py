# DTD JATS 1.3: em fig, table-wrap, boxed-text, supplementary-material, graphic e
# media, attrib e permissions vêm por último, depois do conteúdo.
LAST = ("attrib", "permissions")
TAGS = ("fig", "table-wrap", "boxed-text", "supplementary-material", "graphic", "media")


def xml_pmc_floats(xml_tree):
    """Leva attrib e permissions para o fim do elemento, se houver conteúdo depois deles."""
    for node in xml_tree.iter(*TAGS):
        children = [child for child in node if isinstance(child.tag, str)]
        first_last = next((i for i, child in enumerate(children) if child.tag in LAST), None)
        if first_last is None:
            continue
        if any(child.tag not in LAST for child in children[first_last:]):
            for child in children[first_last:]:
                if child.tag in LAST:
                    node.append(child)
