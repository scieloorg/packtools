from packtools.sps.models.article_and_subarticles import iter_fulltexts
from packtools.sps.models.graphic import Graphic
from packtools.sps.models.label_and_caption import LabelAndCaption
from packtools.sps.models.media import Media


class App(LabelAndCaption):
    """<app>: label, caption, attrib, id e os dados dos graphic e media contidos."""

    @property
    def data(self):
        return {
            **super().data,
            "id": self.node.get("id"),
            "graphics": [Graphic(node).data for node in self.node.xpath(".//graphic")],
            "media": [Media(node).data for node in self.node.xpath(".//media")],
        }


class XmlAppGroup:
    """app do back do article e sub-articles."""

    def __init__(self, xml_tree):
        self.xml_tree = xml_tree

    @property
    def data(self):
        for fulltext in iter_fulltexts(self.xml_tree):
            if fulltext.back is None:
                continue
            parent = fulltext.attribs_parent_prefixed
            for node in fulltext.back.xpath(".//app"):
                yield {**App(node).data, **parent}
