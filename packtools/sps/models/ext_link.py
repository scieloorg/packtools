"""<ext-link> do article e dos sub-articles."""
from functools import cached_property

from packtools.sps.models.article_and_subarticles import iter_fulltexts
from packtools.sps.utils.xml_utils import node_plain_text

XLINK = "{http://www.w3.org/1999/xlink}"


def ext_link_data(node):
    return {
        "ext_link_type": node.get("ext-link-type"),
        "xlink_href": node.get(f"{XLINK}href"),
        "xlink_title": node.get(f"{XLINK}title"),
        "text": node_plain_text(node) or "",
    }


class ArticleExtLinks:
    def __init__(self, xmltree):
        self.xmltree = xmltree

    @cached_property
    def ext_links(self):
        """Lista de <ext-link> do article e de todos os sub-articles, com o contexto do pai."""
        return [
            {**ext_link_data(node), **ft.attribs_parent_prefixed}
            for ft in iter_fulltexts(self.xmltree)
            for node in ft.content_nodes("ext-link")
        ]
