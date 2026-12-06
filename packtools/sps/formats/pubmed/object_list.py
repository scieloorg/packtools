"""<ObjectList>: palavras-chave em inglês."""
from lxml import etree as ET

from packtools.sps.models.kwd_group import KwdGroup


def add_object_list(article, xml_tree):
    """<ObjectList>, se o artigo tem <kwd>, com um <Object Type="keyword"> por <kwd> em inglês."""
    keywords = KwdGroup(xml_tree).extract_kwd_data_with_lang_text(subtag=False)
    if keywords:
        object_list = ET.SubElement(article, "ObjectList")
        for kwd in keywords:
            if kwd["lang"] == "en":
                obj = ET.SubElement(object_list, "Object", Type="keyword")
                ET.SubElement(obj, "Param", Name="value").text = kwd["text"]
