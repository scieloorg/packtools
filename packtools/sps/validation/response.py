"""
Validação de ``<response>`` (SPS 1.10).

``<response>`` reúne a resposta a uma carta ou comentário e é publicado junto
com ele, como filho de ``<article>`` ou de ``<sub-article>``. Cada
``<response>`` deve ter ``@response-type="reply"``, ``@xml:lang`` e ``@id``
(único entre os ``<response>``), além de ``<front-stub>`` e ``<body>``.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_
from packtools.sps.validation.xml_node import context, documents, own

DEFAULT_RULES = {
    "response_type_presence_error_level": "CRITICAL",
    "response_type_value_error_level": "ERROR",
    "xml_lang_presence_error_level": "CRITICAL",
    "id_presence_error_level": "CRITICAL",
    "id_uniqueness_error_level": "ERROR",
    "front_stub_presence_error_level": "WARNING",
    "body_presence_error_level": "WARNING",
    "allowed_response_types": ["reply"],
}


def _in_parent_context(results, response):
    """
    ``<response>`` é ele mesmo um documento; o contexto dos resultados sobre
    o próprio ``<response>`` é o do ``<article>``/``<sub-article>`` que o
    contém.
    """
    parent = context(response.getparent()) if response.getparent() is not None else {}
    for item in results:
        if item is not None:
            item.update(parent)
            yield item


def validate_response(response, rules):
    """Valida um ``<response>``."""
    yield from _in_parent_context(_validate_response(response, rules), response)


def _validate_response(response, rules):
    rules = {**DEFAULT_RULES, **(rules or {})}
    allowed = rules["allowed_response_types"]
    yield checks.required_attribute(
        response,
        "response-type",
        rules["response_type_presence_error_level"],
        example=f'<response response-type="{allowed[0]}">',
    )
    value_result = checks.allowed_value(
        response,
        "response-type",
        allowed,
        rules["response_type_value_error_level"],
        required=False,
    )
    if value_result:
        yield value_result
    yield checks.required_attribute(
        response,
        "xml:lang",
        rules["xml_lang_presence_error_level"],
        example='<response xml:lang="en">',
        advice=N_("Add the attribute {attribute} to {element} with the language of the response. Example: {example}"),
    )
    yield checks.required_attribute(
        response,
        "id",
        rules["id_presence_error_level"],
        example='<response id="r1">',
    )
    yield checks.required_element(
        response,
        "front-stub",
        rules["front_stub_presence_error_level"],
        advice=N_("Add <front-stub> inside {element}, with the metadata of the response (title, authors, affiliations)"),
    )
    yield checks.required_element(
        response,
        "body",
        rules["body_presence_error_level"],
        advice=N_("Add <body> inside {element}, with the text of the response"),
    )


class ResponseValidation:
    """Valida os ``<response>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def responses(self):
        """``<response>`` filhos de ``<article>`` ou ``<sub-article>``."""
        return [
            node
            for doc in documents(self.xmltree)
            if doc.tag != "response"
            for node in own(doc, "response")
        ]

    def validate(self):
        responses = self.responses()
        for response in responses:
            yield from validate_response(response, self.params)
        by_xpath = {node.getroottree().getpath(node): node for node in responses}
        for item in checks.unique(
            responses,
            lambda node: (node.get("id") or "").strip(),
            self.params["id_uniqueness_error_level"],
            label="@id",
        ):
            yield from _in_parent_context([item], by_xpath[item["xpath"]])
