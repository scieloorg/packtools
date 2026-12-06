"""<ObjectList>: palavras-chave em inglês."""
from lxml import etree as ET

from packtools.sps.models.kwd_group import KwdGroup


def add_object_list(article, xml_tree):
    """<ObjectList> com um <Object Type="keyword"> por <kwd> em inglês, se houver."""
    object_list = None
    for kwd in KwdGroup(xml_tree).extract_kwd_data_with_lang_text(subtag=False):
        if kwd["lang"] == "en":
            if object_list is None:
                object_list = ET.SubElement(article, "ObjectList")
            obj = ET.SubElement(object_list, "Object", Type="keyword")
            ET.SubElement(obj, "Param", Name="value").text = kwd["text"]
