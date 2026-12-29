"""<xref> e os elementos que ele aponta (pelo @id)."""
from packtools.sps.utils.xml_utils import tostring


# https://jats.nlm.nih.gov/publishing/tag-library/1.4/attribute/ref-type.html
ELEMENT_NAME = {"table": "table-wrap", "bibr": "ref"}
REF_TYPE = {"table-wrap": "table", "ref": "bibr"}


def get_element_name(ref_type):
    return ELEMENT_NAME.get(ref_type, ref_type)


def get_ref_type(element_name):
    return REF_TYPE.get(element_name, element_name)


def tag_and_attribs(node):
    attribs = " ".join(f'{k}="{v}"' for k, v in node.attrib.items())
    return f"<{node.tag} {attribs}>"


def xref_data(node):
    """<xref ref-type="aff" rid="aff1">1</xref>"""
    rid = node.get("rid")
    elem_name = get_element_name(node.get("ref-type"))
    return {
        "ref-type": node.get("ref-type"),
        "rid": rid,
        "elem_name": elem_name,
        "elem_xml": f'<{elem_name} id="{rid}">' if rid else f"<{elem_name}>",
        "tag_and_attribs": tag_and_attribs(node),
        "has_text_content": bool("".join(node.xpath(".//text()")).strip()),
        "xml": tostring(node),
    }


def element_data(node):
    """<aff id="aff1"><p>affiliation</p></aff>"""
    node_id = node.get("id")
    rid = f' rid="{node_id}"' if node_id else ""
    return {
        "tag": node.tag,
        "id": node_id,
        "xref_xml": f'<xref ref-type="{get_ref_type(node.tag)}"{rid}>',
        "tag_and_attribs": tag_and_attribs(node),
    }
