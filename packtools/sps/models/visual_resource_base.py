from packtools.sps.models.accessibility_data import AccessibilityData
from packtools.sps.models.article_and_subarticles import iter_fulltexts
from packtools.sps.utils.xml_utils import tostring

XLINK_HREF = "{http://www.w3.org/1999/xlink}href"


class VisualResourceBase:
    """graphic, media e similares: tag, xlink_href, id, xml e acessibilidade."""

    def __init__(self, node):
        self.node = node
        self.accessibility = AccessibilityData(node)

    @property
    def xlink_href(self):
        return self.node.get(XLINK_HREF)

    @property
    def id(self):
        return self.node.get("id")

    @property
    def data(self):
        return {
            "tag": self.node.tag,
            "xlink_href": self.xlink_href,
            "id": self.id,
            "xml": tostring(self.node, xml_declaration=False),
            **self.accessibility.data,
        }


class XmlVisualResource:
    """Recursos visuais do article e sub-articles.

    resource_types: [(xpath, classe)]; cada nó vira classe(nó).data
    somado aos dados do texto em que está (parent, parent_lang...).
    """

    def __init__(self, xmltree, resource_types=None):
        self.xmltree = xmltree
        self.resource_types = resource_types or []

    @property
    def data(self):
        for fulltext in iter_fulltexts(self.xmltree):
            parent = fulltext.attribs_parent_prefixed
            for xpath, resource_class in self.resource_types:
                for node in fulltext.content_nodes(xpath):
                    yield {**resource_class(node).data, **parent}
