"""
Validação de ``<related-article>`` (SPS 1.10).

Cada ``<related-article>`` de ``<article-meta>`` (artigo) ou ``<front-stub>``
(``<sub-article>``, ``<response>``) deve ter:

- ``@related-article-type`` com um dos valores permitidos e, se há regra para
  o tipo do documento, um valor esperado para esse tipo;
- ``@id``;
- ``@ext-link-type`` ("doi" ou "uri"); "uri" só é recomendado para
  "reviewer-report" e "preprint";
- ``@xlink:href`` com um DOI ou URI válido, conforme ``@ext-link-type``;
- os atributos na ordem recomendada (``attrib_order``).

Por documento: os tipos de ``<related-article>`` obrigatórios para o tipo do
artigo (``article-types-and-related-article-types``), verificados no
``<article>`` e nas suas traduções.

Referência: https://docs.google.com/document/d/1GTv4Inc2LS_AXY-ToHT3HmO66UT0VAHWJNOIqzBNSgA/edit?tab=t.0#heading=h.relatedarticle
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.utils import is_valid_url_format, validate_doi_format
from packtools.sps.validation.xml_node import (
    article_type,
    documents,
    get_attribute,
    is_translation,
    metadata,
    own,
    qualified_name,
    root_of,
)

ALLOWED_RELATED_ARTICLE_TYPES = [
    "corrected-article",
    "correction-forward",
    "retracted-article",
    "retraction-forward",
    "partial-retraction",
    "addended-article",
    "addendum",
    "expression-of-concern",
    "object-of-concern",
    "commentary-article",
    "commentary",
    "reply",
    "letter",
    "article",
    "reviewed-article",
    "reviewer-report",
    "preprint",
    "peer-reviewed-material",
]

ALLOWED_EXT_LINK_TYPES = ["doi", "uri"]

URI_ALLOWED_RELATED_ARTICLE_TYPES = ["reviewer-report", "preprint"]

DEFAULT_RULES = {
    "related_article_type_presence_error_level": "CRITICAL",
    "related_article_type_value_error_level": "ERROR",
    "type_error_level": "CRITICAL",
    "id_error_level": "CRITICAL",
    "ext_link_type_presence_error_level": "CRITICAL",
    "ext_link_type_value_error_level": "ERROR",
    "xlink_href_presence_error_level": "ERROR",
    "doi_format_error_level": "CRITICAL",
    "uri_format_error_level": "CRITICAL",
    "doi_preference_error_level": "WARNING",
    "attrib_order_error_level": "INFO",
    "required_related_articles_error_level": "CRITICAL",
    "related_article_type_list": ALLOWED_RELATED_ARTICLE_TYPES,
    "ext_link_type_list": ALLOWED_EXT_LINK_TYPES,
    "uri_related_article_types": URI_ALLOWED_RELATED_ARTICLE_TYPES,
    "attrib_order": [],
    "article-types-and-related-article-types": {},
}

DOI_EXAMPLE = "10.1590/0101-3173.2022.v45n1.p139"
URI_EXAMPLE = "https://www.example.org/article"


def _is_doi(value):
    return (validate_doi_format(value) or {}).get("valido")


def _type_rules(rules, doc_type):
    return rules["article-types-and-related-article-types"].get(doc_type) or {}


# ---------------------------------------------------------------------------
# cada <related-article>
# ---------------------------------------------------------------------------


def _validate_attribute(node, attribute, allowed, presence_level, value_level, example):
    """Presença (``presence_level``) e valor permitido (``value_level``)."""
    if not get_attribute(node, attribute):
        return checks.required_attribute(node, attribute, presence_level, example=example)
    return checks.allowed_value(node, attribute, allowed, value_level)


def validate_related_article_has_xlink_href(node, rules):
    """``<related-article>`` tem ``@xlink:href``."""
    if get_attribute(node, "xlink:href"):
        return
    yield checks.required_attribute(
        node,
        "xlink:href",
        rules["xlink_href_presence_error_level"],
        example=f'<related-article xlink:href="{DOI_EXAMPLE}" ext-link-type="doi">',
    )


def validate_related_article_xlink_href_format(node, rules):
    """``@xlink:href``, conforme ``@ext-link-type``, é DOI ou URI."""
    if not get_attribute(node, "xlink:href"):
        return
    ext_link_type = node.get("ext-link-type")
    if ext_link_type == "doi":
        yield checks.valid_format(
            node,
            "xlink:href",
            _is_doi,
            rules["doi_format_error_level"],
            expected_format="DOI",
            example=DOI_EXAMPLE,
            advice=N_('Write in {attribute} only the DOI, starting with "10." and without "https://doi.org/". Example: {example}'),
        )
    elif ext_link_type == "uri":
        yield checks.valid_format(
            node,
            "xlink:href",
            is_valid_url_format,
            rules["uri_format_error_level"],
            expected_format="URI",
            example=URI_EXAMPLE,
        )


def validate_related_article_uses_doi(node, rules):
    """
    "uri" só é recomendado para os tipos em ``uri_related_article_types``;
    para os demais, use DOI.
    """
    ext_link_type = node.get("ext-link-type")
    related_type = node.get("related-article-type")
    if (
        ext_link_type not in rules["ext_link_type_list"]
        or related_type not in rules["related_article_type_list"]
    ):
        # ausentes ou não permitidos: já informado
        return None
    uri_types = rules["uri_related_article_types"]
    return result(
        node,
        title="Related article doi preference",
        item="related-article",
        sub_item="@ext-link-type",
        validation_type="value",
        is_valid=ext_link_type != "uri" or related_type in uri_types,
        error_level=rules["doi_preference_error_level"],
        expected="doi",
        obtained=ext_link_type,
        problem=N_('{element} has ext-link-type="uri", but for related-article-type="{related_type}" the link should be a DOI'),
        advice=N_('If the related document has a DOI, write it in @xlink:href and use ext-link-type="doi". Example: xlink:href="{example}" ext-link-type="doi". The value "uri" is recommended only for: {uri_types}'),
        params={
            "related_type": related_type,
            "uri_types": ", ".join(uri_types),
            "example": DOI_EXAMPLE,
        },
    )


def validate_related_article_attributes_order(node, rules):
    """Os atributos devem estar na ordem de ``attrib_order``."""
    expected_order = [qualified_name(node, name) for name in rules["attrib_order"]]
    if not expected_order:
        return None
    present = [qualified_name(node, name) for name in node.attrib.keys()]
    obtained = [name for name in present if name in expected_order]
    expected = [name for name in expected_order if name in obtained]
    return result(
        node,
        title="Related article attribute order",
        item="related-article",
        sub_item="attributes",
        validation_type="value",
        is_valid=obtained == expected,
        error_level=rules["attrib_order_error_level"],
        expected=expected,
        obtained=obtained,
        problem=N_("The attributes of {element} are not in the recommended order: {expected_order}"),
        advice=N_("Write the attributes of {element} in this order: {expected_order}"),
        params={"expected_order": ", ".join(expected_order)},
    )


def validate_related_article_type_matches_article_type(node, doc_type, rules):
    """
    ``@related-article-type`` deve ser um dos esperados para o tipo do
    documento. Só se aplica se há regra para esse tipo.
    """
    related_type = node.get("related-article-type")
    if related_type not in rules["related_article_type_list"]:
        # ausente ou não permitido: já informado
        return None
    type_rules = _type_rules(rules, doc_type)
    expected = []
    for key in (
        "required_related_article_types",
        "required_one_of_related_article_types",
        "acceptable_related_article_types",
    ):
        expected.extend(t for t in type_rules.get(key) or [] if t not in expected)
    if not expected:
        return None
    return result(
        node,
        title="Related article type",
        item="related-article",
        sub_item="@related-article-type",
        validation_type="match",
        is_valid=related_type in expected,
        error_level=rules["type_error_level"],
        expected=expected,
        obtained=related_type,
        problem=N_('{element} has related-article-type="{value}", which is not expected in documents of type {article_type}'),
        advice=N_('Check whether related-article-type="{value}" is correct. In documents of type {article_type}, use one of: {allowed}'),
        params={
            "value": related_type,
            "article_type": doc_type,
            "allowed": ", ".join(expected),
        },
    )


def validate_related_article_type_is_allowed(node, rules):
    """``@related-article-type`` presente e em ``related_article_type_list``."""
    return _validate_attribute(
        node,
        "related-article-type",
        rules["related_article_type_list"],
        rules["related_article_type_presence_error_level"],
        rules["related_article_type_value_error_level"],
        example='<related-article related-article-type="corrected-article">',
    )


def validate_related_article_has_id(node, rules):
    """``<related-article>`` tem ``@id``."""
    return checks.required_attribute(
        node, "id", rules["id_error_level"], example='<related-article id="ra1">'
    )


def validate_related_article_ext_link_type_is_allowed(node, rules):
    """``@ext-link-type`` presente e em ``ext_link_type_list``."""
    return _validate_attribute(
        node,
        "ext-link-type",
        rules["ext_link_type_list"],
        rules["ext_link_type_presence_error_level"],
        rules["ext_link_type_value_error_level"],
        example='<related-article ext-link-type="doi">',
    )


def validate_related_article(node, doc_type, rules):
    """
    Valida um ``<related-article>``: ``@related-article-type`` (presença,
    valor permitido e adequação ao tipo do documento), ``@id``,
    ``@ext-link-type`` (presença e valor permitido), preferência por DOI,
    ``@xlink:href`` (presença e formato) e a ordem dos atributos.
    """
    responses = [
        validate_related_article_type_is_allowed(node, rules),
        validate_related_article_type_matches_article_type(node, doc_type, rules),
        validate_related_article_has_id(node, rules),
        validate_related_article_ext_link_type_is_allowed(node, rules),
        validate_related_article_uses_doi(node, rules),
        *validate_related_article_has_xlink_href(node, rules),
        *validate_related_article_xlink_href_format(node, rules),
        validate_related_article_attributes_order(node, rules),
    ]
    yield from (response for response in responses if response)


# ---------------------------------------------------------------------------
# por documento: tipos obrigatórios
# ---------------------------------------------------------------------------


def _requires_related_articles(doc):
    """
    Os ``<related-article>`` obrigatórios se aplicam ao ``<article>`` e às
    suas traduções, não aos demais ``<sub-article>`` (parecer, resposta)
    publicados no mesmo documento.
    """
    return doc.getparent() is None or (
        is_translation(doc) and doc.getparent().getparent() is None
    )


def _container_and_by_type(doc, related_articles):
    container = metadata(doc)
    if container is None:
        container = doc
    by_type = {}
    for node in related_articles:
        by_type.setdefault(node.get("related-article-type"), node)
    return container, by_type


def validate_document_has_required_related_articles(doc, related_articles, doc_type, rules):
    """
    O documento tem um ``<related-article>`` de cada tipo de
    ``required_related_article_types`` do seu tipo de documento.
    """
    type_rules = _type_rules(rules, doc_type)
    container, by_type = _container_and_by_type(doc, related_articles)
    error_level = rules["required_related_articles_error_level"]
    for related_type in type_rules.get("required_related_article_types") or []:
        found = by_type.get(related_type)
        yield result(
            found if found is not None else container,
            title="Required related articles",
            item="related-article",
            sub_item="@related-article-type",
            validation_type="exist",
            is_valid=found is not None,
            error_level=error_level,
            expected=related_type,
            obtained=related_type if found is not None else None,
            problem=N_('{element} has no <related-article> with related-article-type="{related_type}", which is required in documents of type {article_type}'),
            advice=N_('Add inside {element} the reference to the related document. Example: <related-article related-article-type="{related_type}" id="ra1" xlink:href="{example}" ext-link-type="doi"/>'),
            params={
                "related_type": related_type,
                "article_type": doc_type,
                "example": DOI_EXAMPLE,
            },
        )


def validate_document_has_one_of_related_articles(doc, related_articles, doc_type, rules):
    """
    O documento tem um ``<related-article>`` de pelo menos um dos tipos de
    ``required_one_of_related_article_types`` do seu tipo de documento.
    """
    one_of = _type_rules(rules, doc_type).get("required_one_of_related_article_types") or []
    if one_of:
        container, by_type = _container_and_by_type(doc, related_articles)
        error_level = rules["required_related_articles_error_level"]
        found = [by_type[t] for t in one_of if t in by_type]
        yield result(
            found[0] if found else container,
            title="Required related articles",
            item="related-article",
            sub_item="@related-article-type",
            validation_type="exist",
            is_valid=bool(found),
            error_level=error_level,
            expected=one_of,
            obtained=found[0].get("related-article-type") if found else None,
            problem=N_("{element} has no <related-article> of the types {types}, but documents of type {article_type} require one of them"),
            advice=N_("Add inside {element} a <related-article> with @related-article-type equal to one of: {types}"),
            params={"types": ", ".join(one_of), "article_type": doc_type},
        )


def related_articles_of(doc):
    """Os ``<related-article>`` dos metadados do próprio documento."""
    return own(doc, "front/article-meta//related-article|front-stub//related-article")


class XMLRelatedArticlesValidation:
    """Valida os ``<related-article>`` do artigo, dos ``<sub-article>`` e dos ``<response>``."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        for doc in documents(root_of(self.xmltree)):
            doc_type = article_type(doc)
            related_articles = related_articles_of(doc)
            if _requires_related_articles(doc):
                yield from validate_document_has_required_related_articles(
                    doc, related_articles, doc_type, self.params
                )
                yield from validate_document_has_one_of_related_articles(
                    doc, related_articles, doc_type, self.params
                )
            for node in related_articles:
                yield from validate_related_article(node, doc_type, self.params)
