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


def validate_fig(fig, rules):
    """Valida um ``<fig>``."""
    yield checks.required_attribute(
        fig, "id", rules["id_error_level"], example='<fig id="f1">'
    )
    yield checks.required_element(
        fig,
        ".//graphic",
        rules["graphic_error_level"],
        example='<graphic xlink:href="image.jpg"/>',
    )
    response = checks.allowed_value(
        fig,
        "fig-type",
        rules["allowed_fig_types"],
        rules["fig_type_error_level"],
        required=False,
    )
    if response:
        yield response
    if fig.getparent().tag == "fig-group":
        yield checks.required_attribute(
            fig,
            "xml:lang",
            rules["xml_lang_in_fig_group_error_level"],
            example='<fig xml:lang="en">',
            title="@xml:lang in fig-group",
            problem=N_("{element} is inside <fig-group> and does not have the attribute {attribute}, which identifies the language of each version of the figure"),
        )


class ArticleFigValidation:
    """Valida os ``<fig>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xml_tree, rules=None):
        self.xml_tree = xml_tree
        self.rules = {**DEFAULT_RULES, **(rules or {})}

    def validate(self):
        figs = [fig for doc in documents(self.xml_tree) for fig in own(doc, ".//fig")]
        for fig in figs:
            yield from validate_fig(fig, self.rules)

        root = root_of(self.xml_tree)
        if not figs and article_type(root) in self.rules["article_types_requires"]:
            yield checks.required_element(
                root,
                ".//fig",
                self.rules["absent_error_level"],
                title="fig presence",
                item="fig",
                problem=N_("{element} has no <fig>, but documents of type {article_type} usually have figures"),
                advice=N_("If the document has figures, identify each one with <fig>. If it has none, check whether article-type=\"{article_type}\" is correct"),
                params={"article_type": article_type(root)},
            )
