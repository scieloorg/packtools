from packtools.sps.models.article_and_subarticles import iter_fulltexts
from packtools.sps.models.graphic import Graphic
from packtools.sps.models.label_and_caption import LabelAndCaption
from packtools.sps.models.media import Media


class SupplementaryMaterial(LabelAndCaption):
    """<supplementary-material>: dados do media (ou, sem ele, do graphic) + label/caption."""

    @property
    def data(self):
        node = self.node
        visual_elem, cls = ("media", Media) if node.find("media") is not None else ("graphic", Graphic)
        visual = node.find(visual_elem)
        if visual is None:
            visual_elem = None
        parent = node.getparent()
        parent_tag = parent.tag if parent is not None else None
        return {
            **(cls(visual).data if visual is not None else {}),
            **super().data,
            "id": node.get("id"),
            "parent_suppl_mat": parent_tag,
            "sec_type": parent.get("sec-type") if parent_tag == "sec" else None,
            "visual_elem": visual_elem,
        }


class XmlSupplementaryMaterials:
    """supplementary-material do article e sub-articles.

    Não considera <inline-supplementary-material>, proibido no SPS 1.10.
    """

    def __init__(self, xml_tree):
        self.xml_tree = xml_tree

    @property
    def items(self):
        for fulltext in iter_fulltexts(self.xml_tree):
            parent = fulltext.attribs_parent_prefixed
            for node in fulltext.content_nodes("supplementary-material"):
                yield {**SupplementaryMaterial(node).data, **parent}
