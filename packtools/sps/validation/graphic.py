"""
Validação de ``<graphic>`` e ``<inline-graphic>`` (SPS 1.10).

- ``@xlink:href`` obrigatório, com extensão aceita;
- arquivo ``.svg`` só dentro de ``<alternatives>``.

Vale para todo ``<graphic>``, inclusive os de ``<fig>``, ``<table-wrap>`` e
``<supplementary-material>``: cada problema é informado uma só vez, aqui.
"""

from packtools.sps.validation.result import N_, result
from packtools.sps.validation.visual_resource_base import (
    extension,
    validate_xlink_href_file_extension,
)
from packtools.sps.validation.xml_node import get_attribute, root_of

DEFAULT_RULES = {
    "xlink_href_error_level": "ERROR",
    "svg_error_level": "ERROR",
    "valid_extension": ["jpg", "jpeg", "png", "tif", "tiff", "svg"],
}


def validate_graphic_file_extension(graphic, rules):
    """``@xlink:href`` obrigatório, com extensão aceita."""
    yield validate_xlink_href_file_extension(
        graphic, rules, example=f'<{graphic.tag} xlink:href="image.jpg"/>'
    )


def validate_graphic_svg_is_inside_alternatives(graphic, rules):
    """Um ``<graphic>`` com arquivo ``.svg`` deve estar em ``<alternatives>``."""
    href = get_attribute(graphic, "xlink:href")
    if extension(href) != "svg":
        return
    parent = graphic.getparent()
    other_formats = [ext for ext in rules["valid_extension"] if ext != "svg"]
    yield result(
        graphic,
        title="SVG in alternatives",
        item=graphic.tag,
        sub_item="@xlink:href",
        validation_type="format",
        is_valid=parent.tag == "alternatives",
        error_level=rules["svg_error_level"],
        expected="<alternatives>",
        obtained=f"<{parent.tag}>",
        related=[parent],
        problem=N_('{element} uses the SVG file "{value}", but SVG files are accepted only inside <alternatives>'),
        advice=N_("Put {element} inside <alternatives>, together with the same image in another format, or convert the file to one of these formats: {formats}"),
        params={"value": href, "formats": ", ".join(other_formats)},
    )


class XMLGraphicValidation:
    """Valida todos os ``<graphic>`` e ``<inline-graphic>`` do documento."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        for graphic in root_of(self.xmltree).iter("graphic", "inline-graphic"):
            yield from validate_graphic_file_extension(graphic, self.params)
            yield from validate_graphic_svg_is_inside_alternatives(graphic, self.params)
