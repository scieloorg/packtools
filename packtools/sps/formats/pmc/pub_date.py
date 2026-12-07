# PMC: em JATS 1.1 ou mais nova, pub-date usa @date-type com @publication-format,
# nunca @pub-type. https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/tags/#el-pubdate
# epub vira "pub" e epub-ppub/collection viram "collection", como em packtools.sps.models.dates.
DATE_TYPES = {"epub": "pub", "epub-ppub": "collection", "collection": "collection"}


def xml_pmc_pub_date(xml_tree):
    """Troca pub-date/@pub-type por @date-type e @publication-format="electronic"."""
    for pub_date in xml_tree.findall(".//pub-date[@pub-type]"):
        date_type = DATE_TYPES.get(pub_date.get("pub-type"))
        if date_type and not pub_date.get("date-type"):
            del pub_date.attrib["pub-type"]
            pub_date.set("date-type", date_type)
            pub_date.set("publication-format", "electronic")
