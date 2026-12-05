"""
Validação de ``<media>`` e ``<inline-media>`` (SPS 1.10).

- ``@id`` obrigatório em ``<media>`` (em ``<supplementary-material>``, o
  ``@id`` é do ``<supplementary-material>``);
- ``@xlink:href`` obrigatório, com extensão aceita;
- combinação ``@mimetype``/``@mime-subtype`` aceita.

Vale para todo ``<media>``, inclusive os de ``<supplementary-material>``.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.visual_resource_base import validate_xlink_href_file_extension
from packtools.sps.validation.xml_node import root_of

DEFAULT_RULES = {
    "media_attributes_error_level": "CRITICAL",
    "xlink_href_error_level": "CRITICAL",
    "mime_type_error_level": "CRITICAL",
    "valid_extension": [
        "mp3", "mp4", "zip", "pdf", "xlsx", "docx", "pptx",
        "csv", "txt", "tsv", "html", "xml", "json", "rtf",
    ],
    "mime_types_and_subtypes": [
        {"mimetype": "video", "mime-subtype": "mp4"},
        {"mimetype": "audio", "mime-subtype": "mp3"},
        {"mimetype": "application", "mime-subtype": "zip"},
        {"mimetype": "application", "mime-subtype": "pdf"},
        {"mimetype": "application", "mime-subtype": "xlsx"},
        {"mimetype": "application", "mime-subtype": "docx"},
        {"mimetype": "application", "mime-subtype": "pptx"},
        {"mimetype": "text", "mime-subtype": "csv"},
        {"mimetype": "text", "mime-subtype": "plain"},
        {"mimetype": "text", "mime-subtype": "tab-separated-values"},
        {"mimetype": "text", "mime-subtype": "html"},
        {"mimetype": "application", "mime-subtype": "xml"},
        {"mimetype": "application", "mime-subtype": "json"},
        {"mimetype": "application", "mime-subtype": "rtf"},
    ],
}


def _mime(mimetype, mime_subtype):
    return f"{mimetype}/{mime_subtype}"


def validate_media_has_id(media, rules):
    """
    ``<media>`` deve ter ``@id``, exceto em ``<supplementary-material>``, que
    tem o seu próprio ``@id``.
    """
    if media.tag == "media" and media.getparent().tag != "supplementary-material":
        yield checks.required_attribute(
            media,
            "id",
            rules["media_attributes_error_level"],
            example='<media id="m1">',
        )


def validate_media_file_extension(media, rules):
    """``@xlink:href`` obrigatório, com extensão aceita."""
    yield validate_xlink_href_file_extension(
        media, rules, example=f'<{media.tag} xlink:href="video.mp4"/>'
    )


def validate_media_mime_type_is_allowed(media, rules):
    """A combinação ``@mimetype``/``@mime-subtype`` deve ser uma das aceitas."""
    allowed = [
        _mime(item["mimetype"], item["mime-subtype"])
        for item in rules["mime_types_and_subtypes"]
    ]
    mimetype = media.get("mimetype")
    mime_subtype = media.get("mime-subtype")
    obtained = _mime(mimetype, mime_subtype)
    yield result(
        media,
        title="mime type and subtype",
        item=media.tag,
        sub_item="@mimetype @mime-subtype",
        validation_type="value in list",
        is_valid=obtained in allowed,
        error_level=rules["mime_type_error_level"],
        expected=allowed,
        obtained=obtained,
        problem=N_('In {element}, the file type mimetype="{mimetype}" mime-subtype="{mime_subtype}" is not accepted'),
        advice=N_("Fill in @mimetype and @mime-subtype with one of the accepted combinations (mimetype/mime-subtype): {allowed}. Example: {example}"),
        params={
            "mimetype": mimetype or "",
            "mime_subtype": mime_subtype or "",
            "allowed": ", ".join(allowed),
            "example": '<media mimetype="video" mime-subtype="mp4" xlink:href="video.mp4"/>',
        },
    )


class XMLMediaValidation:
    """Valida todos os ``<media>`` e ``<inline-media>`` do documento."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        for media in root_of(self.xmltree).iter("media", "inline-media"):
            yield from validate_media_has_id(media, self.params)
            yield from validate_media_file_extension(media, self.params)
            yield from validate_media_mime_type_is_allowed(media, self.params)
