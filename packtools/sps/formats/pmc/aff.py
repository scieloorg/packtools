# PMC: aff é texto simples, com label e email como únicos elementos
# https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/tags/#el-aff
PARTS = ".//institution[not(@content-type='normalized')] | addr-line/* | addr-line[not(*)] | country"


def xml_pmc_aff(xml_tree):
    """
    Deixa cada aff como texto simples: label, o texto de
    institution[@content-type='original'] e os email.
    Sem institution original, o texto junta instituição, endereço e país.
    """
    for aff in xml_tree.findall(".//aff"):
        text = affiliation_text(aff)
        if text:
            replace_content(aff, text)


def affiliation_text(aff):
    original = aff.find("institution[@content-type='original']")
    if original is not None:
        return "".join(original.itertext())
    parts = (" ".join("".join(node.itertext()).split()) for node in aff.xpath(PARTS))
    return ", ".join(part for part in parts if part)


def replace_content(aff, text):
    label = aff.find("label")
    emails = aff.findall(".//email")
    for child in list(aff):
        aff.remove(child)
    last = None
    if label is not None:
        aff.append(label)
        last = label
    for email in emails:
        before, found, after = text.partition(email.text or "\0")
        if not found:
            before, after = text, ""
        set_text_after(aff, last, before)
        aff.append(email)
        last, text = email, after
    set_text_after(aff, last, text)


def set_text_after(aff, node, text):
    if node is None:
        aff.text = text
    else:
        node.tail = text or None
