"""<ObjectList>: palavras-chave em inglês e financiamentos (grant)."""
from lxml import etree as ET

from packtools.sps.models.funding_group import FundingGroup
from packtools.sps.models.kwd_group import KwdGroup


def add_object(object_list, object_type, **params):
    """<Object Type=object_type> com um <Param Name=nome> por parâmetro não vazio."""
    obj = ET.SubElement(object_list, "Object", Type=object_type)
    for name, value in params.items():
        if value:
            ET.SubElement(obj, "Param", Name=name).text = value


def get_grants(xml_tree):
    """(award-id, funding-source) de cada award-id cujo award-group tem uma só
    funding-source; com várias, não se sabe de quem é o número e ele fica de fora.

    Sem repetição: os sub-articles (traduções) repetem o funding-group."""
    grants = []
    for group in FundingGroup(xml_tree).award_groups:
        sources = [source.strip() for source in group["funding-source"] if source and source.strip()]
        if len(sources) != 1:
            continue
        for award_id in group["award-id"]:
            grant = ((award_id or "").strip(), sources[0])
            if grant[0] and grant not in grants:
                grants.append(grant)
    return grants


def add_object_list(article, xml_tree):
    """<ObjectList> com um <Object Type="keyword"> por <kwd> em inglês e um
    <Object Type="grant"> (Param id e grantor) por número de financiamento."""
    objects = [
        ("keyword", {"value": kwd["text"]})
        for kwd in KwdGroup(xml_tree).extract_kwd_data_with_lang_text(subtag=False)
        if kwd["lang"] == "en"
    ]
    objects.extend(("grant", {"id": award_id, "grantor": source}) for award_id, source in get_grants(xml_tree))
    if objects:
        object_list = ET.SubElement(article, "ObjectList")
        for object_type, params in objects:
            add_object(object_list, object_type, **params)
