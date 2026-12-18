from packtools.sps.models.fig import alternative_elements, by_text_type, child_text
from packtools.sps.models.label_and_caption import LabelAndCaption
from packtools.sps.models.visual_resource_base import XLINK_HREF
from packtools.sps.utils.xml_utils import tostring


class TableWrap(LabelAndCaption):
    """<table-wrap>: label, caption, attrib, table, graphic e a estrutura da tabela."""

    @property
    def data(self):
        node = self.node
        table = node.find(".//table")
        graphic = node.find(".//graphic")
        alt_graphic = node.find(".//alternatives/graphic")

        def count(xpath):
            return len(table.findall(xpath))

        return {
            "alternative_parent": "table-wrap",
            "table_wrap_id": node.get("id"),
            **super().data,
            "caption_has_title": node.find("caption/title") is not None,
            "alternative_elements": alternative_elements(node),
            "table": tostring(table, xml_declaration=False) if table is not None else None,
            "graphic": graphic.get(XLINK_HREF) if graphic is not None else None,
            "graphic_alt_text": child_text(alt_graphic, "alt-text"),
            "graphic_long_desc": child_text(alt_graphic, "long-desc"),
            "has_tr_in_table": table is not None and table.find("tr") is not None,
            "has_th_outside_thead": table is not None and count(".//th") > count(".//thead//th"),
            "has_td_outside_tbody": table is not None and count(".//td") > count(".//tbody//td"),
            "has_tbody": table is not None and table.find(".//tbody") is not None,
        }


class ArticleTableWrappers:
    """table-wrap do article, das traduções e dos demais sub-articles, nesta ordem."""

    def __init__(self, xml_tree):
        self.xml_tree = xml_tree

    @property
    def get_all_table_wrappers(self):
        for fulltext in by_text_type(self.xml_tree):
            parent = fulltext.attribs_parent_prefixed
            for node in fulltext.content_nodes("table-wrap"):
                yield {**TableWrap(node).data, **parent}
