"""
Validação de ``<fig>`` (SPS 1.10).

Valida o que é próprio da figura. O conteúdo de ``<graphic>`` (``@xlink:href``,
extensão do arquivo, ``.svg`` só em ``<alternatives>``) é validado em
``graphic.py`` e a acessibilidade (``<alt-text>``, ``<long-desc>``) em
``accessibility_data.py``, para que cada problema seja informado uma só vez.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_
from packtools.sps.validation.xml_node import article_type, documents, own, root_of

DEFAULT_RULES = {
    "absent_error_level": "WARNING",
    "id_error_level": "CRITICAL",
    "graphic_error_level": "CRITICAL",
    "fig_type_error_level": "ERROR",
    "xml_lang_in_fig_group_error_level": "ERROR",
    "allowed_fig_types": ["graphic", "chart", "diagram", "drawing", "illustration", "map"],
    "article_types_requires": [],
}


def fig_nodes(xml_tree):
    """``<fig>`` do artigo e de cada ``<sub-article>``, cada um uma só vez."""
    return [fig for doc in documents(xml_tree) for fig in own(doc, ".//fig")]


def validate_fig_has_id(fig, rules):
    """``<fig>`` deve ter ``@id``."""
    yield checks.required_attribute(
        fig, "id", rules["id_error_level"], example='<fig id="f1">'
    )


def validate_fig_has_graphic(fig, rules):
    """``<fig>`` deve ter ``<graphic>``."""
    yield checks.required_element(
        fig,
        ".//graphic",
        rules["graphic_error_level"],
        example='<graphic xlink:href="image.jpg"/>',
    )


def validate_fig_type_is_allowed(fig, rules):
    """``@fig-type``, quando presente, deve ser um dos aceitos."""
    response = checks.allowed_value(
        fig,
        "fig-type",
        rules["allowed_fig_types"],
        rules["fig_type_error_level"],
        required=False,
    )
    if response:
        yield response


def validate_fig_in_fig_group_has_xml_lang(fig, rules):
    """``<fig>`` dentro de ``<fig-group>`` deve ter ``@xml:lang``."""
    if fig.getparent().tag == "fig-group":
        yield checks.required_attribute(
            fig,
            "xml:lang",
            rules["xml_lang_in_fig_group_error_level"],
            example='<fig xml:lang="en">',
            title="@xml:lang in fig-group",
            problem=N_("{element} is inside <fig-group> and does not have the attribute {attribute}, which identifies the language of each version of the figure"),
        )


def validate_document_has_fig(xml_tree, rules):
    """
    Documentos dos tipos em ``rules["article_types_requires"]`` devem ter
    ``<fig>``.
    """
    root = root_of(xml_tree)
    if article_type(root) in rules["article_types_requires"] and not fig_nodes(xml_tree):
        yield checks.required_element(
            root,
            ".//fig",
            rules["absent_error_level"],
            title="fig presence",
            item="fig",
            problem=N_("{element} has no <fig>, but documents of type {article_type} usually have figures"),
            advice=N_("If the document has figures, identify each one with <fig>. If it has none, check whether article-type=\"{article_type}\" is correct"),
            params={"article_type": article_type(root)},
        )


class ArticleFigValidation:
    """Valida os ``<fig>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xml_tree, rules=None):
        self.xml_tree = xml_tree
        self.rules = {**DEFAULT_RULES, **(rules or {})}

    def validate(self):
        for fig in fig_nodes(self.xml_tree):
            yield from validate_fig_has_id(fig, self.rules)
            yield from validate_fig_has_graphic(fig, self.rules)
            yield from validate_fig_type_is_allowed(fig, self.rules)
            yield from validate_fig_in_fig_group_has_xml_lang(fig, self.rules)
        yield from validate_document_has_fig(self.xml_tree, self.rules)
