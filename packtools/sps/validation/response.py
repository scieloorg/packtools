"""
Validação de ``<response>`` (SPS 1.10).

``<response>`` reúne a resposta a uma carta ou comentário e é publicado junto
com ele, como filho de ``<article>`` ou de ``<sub-article>``. Cada
``<response>`` deve ter ``@response-type="reply"``, ``@xml:lang`` e ``@id``
(único entre os ``<response>``), além de ``<front-stub>`` e ``<body>``.

``<response>`` só aparece em carta ou comentário (``allowed_article_types``;
num ``<sub-article>``, vale o ``@article-type`` do ``<article>``) e só quando
há mais de uma resposta: uma resposta só é ``<sub-article
article-type="reply">`` (#1662).
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import context, documents, own

# usados quando as regras não os trazem (response_rules.json os traz)
ALLOWED_ARTICLE_TYPES = ["letter", "article-commentary"]
REPLY_EXAMPLE = '<sub-article article-type="reply" xml:lang="pt" id="S1">'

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


def _article_type_error_level(rules):
    return rules.get("article_type_error_level") or rules["response_type_value_error_level"]


def _count_error_level(rules):
    return rules.get("response_count_error_level") or rules["response_type_value_error_level"]


def validate_response_article_type(responses, rules):
    """
    ``<response>`` só em carta ou comentário: ``@article-type`` do
    ``<article>`` em ``allowed_article_types``. Um resultado por documento
    que tem ``<response>``.
    """
    allowed = rules.get("allowed_article_types") or ALLOWED_ARTICLE_TYPES
    for response in responses:
        article_type = response.getroottree().getroot().get("article-type")
        yield from _in_parent_context(
            [
                result(
                    response,
                    title="response article type",
                    item="response",
                    sub_item="@article-type",
                    validation_type="value in list",
                    is_valid=article_type in allowed,
                    error_level=_article_type_error_level(rules),
                    problem=N_('{element} is in a document with @article-type="{article_type}", but <response> is only used in {allowed}'),
                    advice=N_("Check @article-type of <article>. <response> groups the replies to a letter or commentary"),
                    params={"article_type": article_type, "allowed": ", ".join(f'"{item}"' for item in allowed)},
                    expected=allowed,
                    obtained=article_type,
                )
            ],
            response,
        )
        # um resultado por documento: o primeiro <response> representa os demais
        break


def validate_response_has_more_than_one(responses, rules):
    """
    ``<response>`` é um conjunto de respostas: só se usa quando o documento
    tem mais de uma. Com uma só, use ``<sub-article article-type="reply">``.
    """
    if not responses:
        return
    response = responses[0]
    yield from _in_parent_context(
        [
            result(
                response,
                title="response count",
                item="response",
                sub_item="count",
                validation_type="exist",
                is_valid=len(responses) > 1,
                error_level=_count_error_level(rules),
                problem=N_("{element} is the only response of the document, but <response> is only used for two or more responses"),
                advice=N_("Replace {element} with <sub-article article-type=\"reply\">. Example: {example}"),
                params={"example": REPLY_EXAMPLE},
                expected="2 or more <response>",
                obtained=f"{len(responses)} <response>",
            )
        ],
        response,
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

    def responses_by_document(self):
        """``<response>`` agrupados pelo ``<article>``/``<sub-article>`` que os contém."""
        groups = {}
        for response in self.responses():
            parent = response.getparent()
            groups.setdefault(parent.getroottree().getpath(parent), []).append(response)
        return list(groups.values())

    def validate(self):
        responses = self.responses()
        for response in responses:
            yield from validate_response(response, self.params)
        yield from validate_response_id_is_unique(responses, self.params)
        for group in self.responses_by_document():
            yield from validate_response_article_type(group, self.params)
            yield from validate_response_has_more_than_one(group, self.params)
