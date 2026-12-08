"""
Validação da declaração de disponibilidade de dados
(``<sec sec-type="data-availability">`` ou ``<fn fn-type="data-availability">``
em ``<body>`` ou ``<back>``), SPS 1.10.

A declaração só pode estar no ``<article>`` e nas traduções do artigo
(``<sub-article article-type="translation">`` filhos diretos de
``<article>``). Nesses documentos, verifica, conforme o tipo do artigo
(``article-types``), se a declaração é obrigatória (``required``), opcional
(``optional``) ou não esperada (``unexpected``); e, em cada declaração, o
valor de ``@specific-use``. Em qualquer outro documento (parecer, resposta,
tradução de parecer, ``<response>`` etc.), a declaração é um erro.

``article-types`` vale para o ``@article-type`` de ``<article>`` (e de suas
traduções); entradas como ``reviewer-report`` se aplicam a um
``<article article-type="reviewer-report">``.

A falta da declaração é informada só por este módulo: o ``sec.py``
refatorado (#1583) não tem mais essa verificação.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    article_type,
    documents,
    own,
    root_of,
    start_tag,
    translations,
)

DEFAULT_RULES = {
    "error_level": "CRITICAL",
    "specific_use_list": [
        "data-available",
        "data-available-upon-request",
        "data-not-available",
        "uninformed",
        "data-in-article",
    ],
    "article-types": {
        "data-article": "required",
        "brief-report": "required",
        "case-report": "required",
        "rapid-communication": "required",
        "research-article": "required",
        "review-article": "required",
        "letter": "optional",
        "article-commentary": "optional",
        "clinical-instruction": "optional",
        "oration": "optional",
        "discussion": "optional",
        "editorial": "optional",
        "obituary": "optional",
        "reviewer-report": "optional",
        "book-review": "optional",
        "product-review": "optional",
        "reply": "optional",
        "other": "optional",
        "addendum": "unexpected",
        "correction": "unexpected",
        "retraction": "unexpected",
        "partial-retraction": "unexpected",
        "expression-of-concern": "unexpected",
    },
}

STATEMENT_XPATH = (
    'body//sec[@sec-type="data-availability"]'
    ' | body//fn[@fn-type="data-availability"]'
    ' | back//sec[@sec-type="data-availability"]'
    ' | back//fn[@fn-type="data-availability"]'
)

EXAMPLE = (
    '<sec sec-type="data-availability" specific-use="data-available">'
    "<title>Data availability</title><p>...</p></sec>"
)


def statements(document):
    """Retorna as declarações de disponibilidade de dados do documento."""
    return own(document, STATEMENT_XPATH)


def target_documents(xmltree):
    """
    Retorna o artigo e as traduções do artigo (``<sub-article
    article-type="translation">`` filhos diretos de ``<article>``).
    """
    root = root_of(xmltree)
    return [root] + translations(root)


def other_documents(xmltree):
    """
    Retorna os documentos em que a declaração não pode estar: cada
    ``<sub-article>`` que não é tradução do artigo (parecer, resposta, tradução
    de parecer etc.) e cada ``<response>``.
    """
    targets = target_documents(xmltree)
    return [doc for doc in documents(xmltree) if not any(doc is t for t in targets)]


def validate_document_has_data_availability_statement(document, rules):
    """
    Presença da declaração de disponibilidade de dados no documento.

    A declaração é obrigatória, opcional ou não esperada conforme o tipo do
    documento (para uma tradução, o tipo do documento traduzido). Tipo que
    não está em ``article-types`` é tratado como obrigatório.
    """
    doc_type = article_type(document)
    demand = rules["article-types"].get(doc_type, "required")
    found = statements(document)
    if demand in ("required", None):
        yield result(
            found[0] if found else document,
            title="data availability statement",
            item=document.tag,
            sub_item="data-availability",
            validation_type="exist",
            is_valid=bool(found),
            error_level=rules["error_level"],
            problem=N_("{element} has no data availability statement, which is required in documents of type {article_type}"),
            advice=N_('Add the data availability statement in <back> as a section or as a footnote <fn fn-type="data-availability" specific-use="...">. Example: {example}. In specific-use, use one of: {allowed}'),
            params={
                "article_type": doc_type,
                "example": EXAMPLE,
                "allowed": ", ".join(rules["specific_use_list"]),
            },
            expected="data availability statement",
            obtained=start_tag(found[0]) if found else None,
        )
    elif demand == "unexpected":
        if not found:
            yield result(
                document,
                title="data availability statement",
                item=document.tag,
                sub_item="data-availability",
                validation_type="exist",
                is_valid=True,
                error_level=rules["error_level"],
                problem="",
                advice="",
                expected=None,
                obtained=None,
            )
        for node in found:
            yield result(
                node,
                title="data availability statement",
                item=node.tag,
                sub_item="data-availability",
                validation_type="exist",
                is_valid=False,
                error_level=rules["error_level"],
                problem=N_("{element} is a data availability statement, which is not expected in documents of type {article_type}"),
                advice=N_("Remove {element}, or check whether article-type=\"{article_type}\" is correct"),
                params={"article_type": doc_type},
                expected=None,
                obtained=start_tag(node),
                related=[document],
            )


def validate_statement_is_in_article_or_translation(document, rules):
    """
    Declaração fora do artigo e das traduções do artigo (em parecer, resposta,
    tradução de parecer, ``<response>`` etc.) não é esperada.
    """
    for node in statements(document):
        yield result(
            node,
            title="data availability statement",
            item=node.tag,
            sub_item="data-availability",
            validation_type="unexpected",
            is_valid=False,
            error_level=rules["error_level"],
            problem=N_("{element} is a data availability statement in {document}, which is not expected: the statement belongs only to the article and its translations"),
            advice=N_('Move {element} to <back> of <article> or of the article translation (<sub-article article-type="translation">), or remove it'),
            params={"document": start_tag(document)},
            expected=None,
            obtained=start_tag(node),
            related=[document],
        )


def validate_data_availability_specific_use_is_allowed(node, rules):
    """``@specific-use`` da declaração é obrigatório e deve estar em ``specific_use_list``."""
    allowed = rules["specific_use_list"]
    if not node.get("specific-use"):
        return checks.required_attribute(
            node,
            "specific-use",
            rules["error_level"],
            title="data availability mode",
            problem=N_("{element} does not have the attribute {attribute}, which tells whether the data are available"),
            advice=N_('Add to {element} the attribute specific-use with one of: {allowed}. Example: specific-use="data-available"'),
            params={"allowed": ", ".join(allowed)},
        )
    return checks.allowed_value(
        node,
        "specific-use",
        allowed,
        rules["error_level"],
        title="data availability mode",
        problem=N_('In {element}, the value "{value}" of {attribute} is not one of the types of data availability'),
    )


class DataAvailabilityValidation:
    """
    Valida a declaração de disponibilidade de dados do artigo e das traduções
    do artigo, e aponta a declaração em qualquer outro documento.
    """

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}
        self.specific_use_list = self.params["specific_use_list"]

    def validate_data_availability_exist(self):
        for doc in target_documents(self.xmltree):
            yield from validate_document_has_data_availability_statement(doc, self.params)

    def validate_data_availability_mode(self):
        for doc in target_documents(self.xmltree):
            for node in statements(doc):
                yield validate_data_availability_specific_use_is_allowed(node, self.params)

    def validate_data_availability_location(self):
        for doc in other_documents(self.xmltree):
            yield from validate_statement_is_in_article_or_translation(doc, self.params)

    def validate_data_availability(self):
        yield from self.validate_data_availability_exist()
        yield from self.validate_data_availability_mode()
        yield from self.validate_data_availability_location()

    validate = validate_data_availability
