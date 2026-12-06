class LabelAndCaption:
    """label, caption (texto) e attrib de um elemento (fig, media, app...)."""

    def __init__(self, node):
        self.node = node

    @property
    def label(self):
        return self.node.findtext("label")

    @property
    def caption(self):
        caption = self.node.find("caption")
        return "".join(caption.itertext()).strip() if caption is not None else None

    @property
    def attrib(self):
        return self.node.findtext("attrib")

    @property
    def data(self):
        return {"label": self.label, "caption": self.caption, "attrib": self.attrib}
