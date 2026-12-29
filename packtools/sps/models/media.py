from packtools.sps.models.label_and_caption import LabelAndCaption
from packtools.sps.models.visual_resource_base import (
    VisualResourceBase,
    XmlVisualResource,
)


class InlineMedia(VisualResourceBase):
    """<inline-media>: os dados de acessibilidade já trazem mimetype e mime_subtype."""


class Media(InlineMedia):
    """<media>: dados de InlineMedia + label, caption e attrib."""

    @property
    def data(self):
        return {**super().data, **LabelAndCaption(self.node).data}


class XmlMedias(XmlVisualResource):
    """media (fora de supplementary-material) e inline-media do article e sub-articles."""

    def __init__(self, xmltree):
        super().__init__(
            xmltree,
            resource_types=[
                ("*[name()!='supplementary-material']/media", Media),
                ("inline-media", InlineMedia),
            ],
        )
