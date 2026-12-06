from packtools.sps.models.article_and_subarticles import XML_LANG, iter_fulltexts
from packtools.sps.models.label_and_caption import LabelAndCaption
from packtools.sps.models.visual_resource_base import XLINK_HREF


def alternative_elements(node):
    """Tags dos filhos do primeiro <alternatives> de node."""
    alternatives = node.find(".//alternatives")
    return [child.tag for child in alternatives] if alternatives is not None else []


def child_text(node, tag):
    """Texto do filho tag de node (None se node ou o filho não existem)."""
    child = node.find(tag) if node is not None else None
    return child.text if child is not None else None


def by_text_type(xmltree):
    """Textos na ordem: article, traduções e demais sub-articles."""
    return sorted(
        iter_fulltexts(xmltree),
        key=lambda ft: 0 if ft.tag == "article" else 1 if ft.article_type == "translation" else 2,
    )


class Fig(LabelAndCaption):
    """<fig>: label, caption, attrib e dados do primeiro <graphic>."""

    @property
    def data(self):
        node = self.node
        graphic = node.find(".//graphic")
        href = graphic.get(XLINK_HREF) if graphic is not None else None
        parent = node.getparent()
        return {
            "alternative_parent": "fig",
            "id": node.get("id"),
            "type": node.get("fig-type"),
            **super().data,
            "alternative_elements": alternative_elements(node),
            "has_graphic": graphic is not None,
            "graphic": href,
            "graphic_is_in_alternatives": graphic is not None
            and graphic.getparent().tag == "alternatives",
            "file_extension": href.split(".")[-1].lower() if href and "." in href else None,
            "graphic_alt_text": child_text(graphic, "alt-text"),
            "graphic_long_desc": child_text(graphic, "long-desc"),
            "xml_lang": node.get(XML_LANG),
            "parent_name": parent.tag if parent is not None else None,
        }


class ArticleFigs:
    """fig do article, das traduções e dos demais sub-articles, nesta ordem."""

    def __init__(self, xml_tree):
        self.xml_tree = xml_tree

    @property
    def get_all_figs(self):
        for fulltext in by_text_type(self.xml_tree):
            parent = fulltext.attribs_parent_prefixed
            for node in fulltext.content_nodes("fig"):
                yield {**Fig(node).data, **parent}
