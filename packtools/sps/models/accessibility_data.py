import re

ACCESSIBLE_TAGS = ("graphic", "inline-graphic", "media", "inline-media")


def _description(node, tag):
    """<alt-text> ou <long-desc>: texto, content-type e o xml reconstruído."""
    elem = node.find(tag)
    if elem is None:
        return {}
    key = tag.replace("-", "_")
    content_type = elem.get("content-type")
    attr = f' content-type="{content_type}"' if content_type else ""
    return {
        key: elem.text,
        f"{key}_content_type": content_type,
        f"{key}_xml": f"<{tag}{attr}>{elem.text}</{tag}>",
    }


def transcript(node):
    """<sec sec-type="transcript">: texto completo e falas."""
    text = re.sub(r"\s+", " ", " ".join(node.itertext()).strip()) or None
    return {
        "transcript": text,
        "speakers": [
            {"speaker": speech.findtext("speaker"), "speech": " ".join(speech.xpath("p//text()"))}
            for speech in node.xpath(".//speech")
        ],
    }


def transcripts(xmltree):
    """{id: transcript(sec)} das seções de transcrição."""
    return {
        sec.get("id"): transcript(sec)
        for sec in xmltree.xpath(".//sec[@sec-type='transcript']")
    }


class AccessibilityData:
    """Dados de acessibilidade de graphic/media; transcript vem de transcripts()."""

    def __init__(self, node, transcript=None):
        self.node = node
        self.transcript = transcript

    @property
    def xref_sec_rid(self):
        return next(iter(self.node.xpath('xref[@ref-type="sec"]/@rid')), None)

    @property
    def data(self):
        node = self.node
        d = {
            "tag": node.tag,
            "xref_sec_rid": self.xref_sec_rid,
            "long_desc_count": len(node.findall("long-desc")),
            **_description(node, "long-desc"),
            **_description(node, "alt-text"),
        }
        parent = node.getparent()
        if parent is not None:
            d["parent_tag"] = parent.tag
            d["parent_label"] = parent.findtext("label")
            d["parent_caption_title"] = parent.findtext("caption/title")
        if node.tag in ("media", "inline-media"):
            d["mimetype"] = node.get("mimetype")
            d["mime_subtype"] = node.get("mime-subtype")
        d.update(self.transcript or {})
        return d
