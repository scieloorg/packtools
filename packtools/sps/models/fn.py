"""<fn> agrupados em <fn-group> ou em <author-notes>."""
from packtools.sps.utils.xml_utils import process_subtags


def fn_data(node):
    return {
        "fn_id": node.get("id"),
        "fn_type": node.get("fn-type"),
        "fn_label": node.findtext("label"),
        "fn_text": process_subtags(node),
        "fn_bold": node.findtext("bold"),
        "fn_title": node.findtext("title"),
    }


def notes(fulltext, group_tag):
    """<fn> de cada <group_tag> do texto (Fulltext), com o contexto do pai."""
    for group in fulltext.content_nodes(group_tag):
        for node in group.xpath(".//fn"):
            yield {**fn_data(node), "fn_parent": group.tag, **fulltext.attribs_parent_prefixed}


def fn_group_notes(fulltext):
    return notes(fulltext, "fn-group")
