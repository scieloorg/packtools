"""
Validação de ``<app-group>`` e ``<app>`` (SPS 1.10).

Em ``<back>`` do artigo e de cada ``<sub-article>``/``<response>``:

- no máximo um ``<app-group>``;
- todo ``<app>`` dentro de ``<app-group>``, mesmo que haja um só;
- ``<app>`` com ``@id`` e ``<label>``.

A ausência de ``<app>`` só é informada para os tipos de documento em
``article_types_requires`` (vazio por padrão).
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import article_type, documents, own, root_of, start_tag

DEFAULT_RULES = {
    "app_existence_error_level": "WARNING",
    "app_id_error_level": "CRITICAL",
    "app_label_error_level": "CRITICAL",
    "app_group_wrapper_error_level": "CRITICAL",
    "app_group_occurrence_error_level": "CRITICAL",
    "article_types_requires": [],
}


def validate_wrapper(app, rules):
    """``<app>`` deve estar dentro de ``<app-group>``."""
    parent = app.getparent()
    return result(
        app,
        title="<app-group> wrapper required",
        item="app",
        sub_item="app-group",
        validation_type="wrapper",
        is_valid=parent.tag == "app-group",
        error_level=rules["app_group_wrapper_error_level"],
        expected="<app> inside <app-group>",
        obtained=f"<app> inside <{parent.tag}>",
        related=[parent],
        problem=N_("{element} is inside {container}, but every <app> must be inside <app-group>, even if there is only one"),
        advice=N_("Put {element} inside <app-group>. Example: <app-group><app id=\"app1\"><label>Appendix 1</label>...</app></app-group>"),
        params={"container": start_tag(parent)},
    )


def validate_app(app, rules):
    """Valida um ``<app>``."""
    yield validate_wrapper(app, rules)
    yield checks.required_attribute(
        app,
        "id",
        rules["app_id_error_level"],
        example='<app id="app1">',
        title="<app> @id attribute",
        item="app",
    )
    yield checks.required_element(
        app,
        "label",
        rules["app_label_error_level"],
        example="<label>Appendix 1</label>",
        title="<app> <label> element",
        item="app",
    )


def validate_document(doc, rules):
    """Valida ``<app-group>`` e ``<app>`` de um documento."""
    for back in own(doc, "back"):
        yield from checks.at_most_one(
            back,
            "app-group",
            rules["app_group_occurrence_error_level"],
            title="Single <app-group> allowed",
        )
    for app in own(doc, "back//app"):
        yield from validate_app(app, rules)


class AppValidation:
    """Valida ``<app-group>`` e ``<app>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        for doc in documents(self.xmltree):
            yield from validate_document(doc, self.params)

        root = root_of(self.xmltree)
        if (
            article_type(root) in self.params["article_types_requires"]
            and not root.xpath(".//app")
        ):
            yield checks.required_element(
                root,
                ".//app",
                self.params["app_existence_error_level"],
                title="<app> element",
                item="app-group",
                problem=N_("{element} has no <app>, but documents of type {article_type} usually have appendices"),
                advice=N_("If the document has appendices or annexes, identify each one with <app> inside <app-group>, in <back>. If it has none, check whether article-type=\"{article_type}\" is correct"),
                params={"article_type": article_type(root)},
            )
