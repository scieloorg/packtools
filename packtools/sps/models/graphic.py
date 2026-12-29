from packtools.sps.models.visual_resource_base import (
    VisualResourceBase,
    XmlVisualResource,
)


class Graphic(VisualResourceBase):
    """<graphic>: data = {tag, xlink_href, id, xml, ...acessibilidade}."""


class InlineGraphic(Graphic):
    """<inline-graphic>"""


class XmlGraphic(XmlVisualResource):
    """graphic e inline-graphic do article e sub-articles (o core faz subclasse)."""

    def __init__(self, xmltree):
        super().__init__(
            xmltree,
            resource_types=[("graphic", Graphic), ("inline-graphic", InlineGraphic)],
        )
