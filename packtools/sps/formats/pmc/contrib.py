# PMC: ORCID com o identificador completo, "http://orcid.org/" mais os 16 dígitos.
# https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/dobs/#dob-contribid
ORCID_URI = "http://orcid.org/"


def xml_pmc_contrib(xml_tree):
    """Prefixa com http://orcid.org/ o ORCID que só tem os dígitos."""
    for contrib_id in xml_tree.findall(".//contrib-id[@contrib-id-type='orcid']"):
        orcid = (contrib_id.text or "").strip()
        if orcid and "orcid.org/" not in orcid:
            contrib_id.text = ORCID_URI + orcid
