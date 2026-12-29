from packtools.sps.models.accessibility_data import (
    ACCESSIBLE_TAGS,
    AccessibilityData,
    transcripts,
)


class XMLAccessibilityData:

    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def transcripts(self):
        if not getattr(self, "_transcripts", None):
            self._transcripts = transcripts(self.xmltree)
        return self._transcripts

    @property
    def misplaced_alt_texts(self):
        """
        Detecta elementos <alt-text> que estão fora dos elementos permitidos.
        Segundo SPS 1.9/1.10, <alt-text> só pode estar dentro de:
        <graphic>, <inline-graphic>, <media>, <inline-media>
        """
        valid_parents = ("graphic", "inline-graphic", "media", "inline-media")
        misplaced = []

        for alt_text in self.xmltree.xpath(".//alt-text"):
            parent = alt_text.getparent()
            if parent is not None and parent.tag not in valid_parents:
                misplaced.append({
                    "tag": "alt-text",
                    "parent_tag": parent.tag,
                    "parent_id": parent.get("id"),
                    "alt_text": alt_text.text,
                    "alt_text_length": len(alt_text.text or ""),
                    "expected_location": valid_parents,
                    "current_location": parent.tag,
                })

        return misplaced

    @property
    def data(self):
        for item in self.xmltree.xpath("|".join(f".//{tag}" for tag in ACCESSIBLE_TAGS)):
            model = AccessibilityData(item)
            model.transcript = self.transcripts.get(model.xref_sec_rid)
            yield model.data

        for misplaced in self.misplaced_alt_texts:
            yield misplaced
