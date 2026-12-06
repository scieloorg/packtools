# PMC: na DTD Publishing 1.2 ou mais nova, fn de conflito de interesses usa
# fn-type="coi-statement". https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/dobs/#dob-coi


def xml_pmc_fn(xml_tree):
    """Troca fn-type="conflict" por "coi-statement"."""
    for fn in xml_tree.findall(".//fn[@fn-type='conflict']"):
        fn.set("fn-type", "coi-statement")
