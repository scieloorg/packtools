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
    """
    Valida um ``<response>``: presença e valor de ``@response-type``,
    presença de ``@xml:lang`` e ``@id``, presença de ``<front-stub>`` e
    ``<body>``.
    """
    rules = {**DEFAULT_RULES, **(rules or {})}
    yield from _in_parent_context(
        [
            validate_response_has_response_type(response, rules),
            validate_response_type_is_allowed(response, rules),
            validate_response_has_xml_lang(response, rules),
            validate_response_has_id(response, rules),
            validate_response_has_front_stub(response, rules),
            validate_response_has_body(response, rules),
        ],
        response,
    )


def validate_response_has_response_type(response, rules):
    """``<response>`` tem ``@response-type``."""
    rules = {**DEFAULT_RULES, **(rules or {})}
    return checks.required_attribute(
        response,
        "response-type",
        rules["response_type_presence_error_level"],
        example=f'<response response-type="{rules["allowed_response_types"][0]}">',
    )


def validate_response_type_is_allowed(response, rules):
    """``@response-type`` de ``<response>`` tem valor permitido (só quando presente)."""
    rules = {**DEFAULT_RULES, **(rules or {})}
    return checks.allowed_value(
        response,
        "response-type",
        rules["allowed_response_types"],
        rules["response_type_value_error_level"],
        required=False,
    )


def validate_response_has_xml_lang(response, rules):
    """``<response>`` tem ``@xml:lang``."""
    rules = {**DEFAULT_RULES, **(rules or {})}
    return checks.required_attribute(
        response,
        "xml:lang",
        rules["xml_lang_presence_error_level"],
        example='<response xml:lang="en">',
        advice=N_("Add the attribute {attribute} to {element} with the language of the response. Example: {example}"),
    )


def validate_response_has_id(response, rules):
    """``<response>`` tem ``@id``."""
    rules = {**DEFAULT_RULES, **(rules or {})}
    return checks.required_attribute(
        response,
        "id",
        rules["id_presence_error_level"],
        example='<response id="r1">',
    )


def validate_response_has_front_stub(response, rules):
    """``<response>`` tem ``<front-stub>``."""
    rules = {**DEFAULT_RULES, **(rules or {})}
    return checks.required_element(
        response,
        "front-stub",
        rules["front_stub_presence_error_level"],
        advice=N_("Add <front-stub> inside {element}, with the metadata of the response (title, authors, affiliations)"),
    )


def validate_response_has_body(response, rules):
    """``<response>`` tem ``<body>``."""
    rules = {**DEFAULT_RULES, **(rules or {})}
    return checks.required_element(
        response,
        "body",
        rules["body_presence_error_level"],
        advice=N_("Add <body> inside {element}, with the text of the response"),
    )


def validate_response_id_is_unique(responses, rules):
    """``@id`` é único entre os ``<response>``."""
    rules = {**DEFAULT_RULES, **(rules or {})}
    by_xpath = {node.getroottree().getpath(node): node for node in responses}
    for item in checks.unique(
        responses,
        lambda node: (node.get("id") or "").strip(),
        rules["id_uniqueness_error_level"],
        label="@id",
    ):
        yield from _in_parent_context([item], by_xpath[item["xpath"]])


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
        yield from validate_response_id_is_unique(responses, self.params)
