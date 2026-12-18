from packtools.sps.models.article_and_subarticles import iter_fulltexts
from packtools.sps.models.fig import alternative_elements
from packtools.sps.models.visual_resource_base import XLINK_HREF

MML_MATH = "{http://www.w3.org/1998/Math/MathML}math"


def _text_and_id(node):
    if node is None:
        return None, None
    return "".join(node.itertext()).strip(), node.get("id")


class Formula:
    """<disp-formula> ou <inline-formula>: id, label, mml:math, tex-math e graphics."""

    def __init__(self, node):
        self.node = node

    @property
    def data(self):
        node = self.node
        mml_math, mml_math_id = _text_and_id(node.find(f".//{MML_MATH}"))
        tex_math, _ = _text_and_id(node.find(".//tex-math"))
        return {
            "alternative_parent": node.tag,
            "id": node.get("id"),
            "label": node.findtext("label"),
            "alternative_elements": alternative_elements(node),
            "mml_math": mml_math,
            "mml_math_id": mml_math_id,
            "tex_math": tex_math,
            "graphic": [g.get(XLINK_HREF).strip() for g in node.findall(".//graphic") if g.get(XLINK_HREF) is not None],
        }


class ArticleFormulas:
    """disp-formula e inline-formula do article e sub-articles."""

    def __init__(self, xml_tree):
        self.xml_tree = xml_tree

    def _items(self, tag):
        for fulltext in iter_fulltexts(self.xml_tree):
            parent = fulltext.attribs_parent_prefixed
            for node in fulltext.content_nodes(tag):
                yield {**Formula(node).data, **parent}

    @property
    def disp_formula_items(self):
        return self._items("disp-formula")

    @property
    def inline_formula_items(self):
        return self._items("inline-formula")
