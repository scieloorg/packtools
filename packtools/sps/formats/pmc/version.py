# PMC: XML conforme à JATS Journal Publishing 1.3, associada pelo DOCTYPE.
# https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/genprac/
DTD_VERSION = "1.3"
DOCTYPE = (
    '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) Journal Publishing DTD v1.3 20210610//EN" '
    '"https://jats.nlm.nih.gov/publishing/1.3/JATS-journalpublishing1-3.dtd">'
)


def xml_pmc_version(root):
    """Declara a JATS 1.3 em @dtd-version e devolve o DOCTYPE dela."""
    root.set("dtd-version", DTD_VERSION)
    return DOCTYPE
