"""<author-notes>: <corresp> e <fn>."""
from packtools.sps.models.fn import notes
from packtools.sps.utils.xml_utils import process_subtags


def author_notes_fns(fulltext):
    return notes(fulltext, "author-notes")


def corresp_data(fulltext):
    """<corresp> de cada <author-notes> do front/front-stub, com o contexto do pai."""
    for node in fulltext.node.xpath("front//author-notes | front-stub//author-notes"):
        yield {
            "corresp": process_subtags(node.find("corresp")),
            "corresp_label": process_subtags(node.find("corresp/label")),
            "corresp_title": process_subtags(node.find("corresp/title")),
            "corresp_bold": process_subtags(node.find("corresp/bold")),
            **fulltext.attribs_parent_prefixed,
        }
