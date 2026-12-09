"""
Validação de parecer (``@article-type="reviewer-report"``, SPS 1.10).

Valida o que é próprio do parecer: a recomendação do parecerista em
``<custom-meta-group>/<custom-meta>`` (``<meta-name>`` e ``<meta-value>``),
no ``<article>`` ou ``<sub-article>`` do tipo ``reviewer-report`` e nas suas
traduções.

O restante do parecer é validado pelo módulo dono de cada elemento, para que
cada problema seja informado uma só vez:

- ``@article-type``: ``article_and_subarticles.py``;
- contribuidores e ``<role specific-use="reviewer|editor">``:
  ``article_contribs.py``;
- data ``reviewer-report-received`` em ``<history>``: ``dates.py``
  (``required_history_events_for_article_type``) e ``history.py``;
- ``<related-article>``: ``related_articles.py``.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.xml_node import article_type, documents, own

DEFAULT_RULES = {
    "meta_name_error_level": "CRITICAL",
    "meta_value_error_level": "CRITICAL",
    "meta_value_list_error_level": "WARNING",
    "meta_value_list": [
        "revision",
        "major-revision",
        "minor-revision",
        "reject",
        "reject-with-resubmit",
        "accept",
        "formal-accept",
        "accept-in-principle",
    ],
}

CUSTOM_META_XPATH = (
    "front/article-meta/custom-meta-group/custom-meta"
    " | front-stub/custom-meta-group/custom-meta"
)


def validate_custom_meta_has_meta_name(custom_meta, rules):
    """``<custom-meta>`` de parecer tem ``<meta-name>`` preenchido."""
    yield checks.required_element(
        custom_meta,
        "meta-name[normalize-space()]",
        rules["meta_name_error_level"],
        example="<meta-name>peer-review-recommendation</meta-name>",
        title="Review recommendation name",
        item="custom-meta",
    )


def validate_custom_meta_has_meta_value(custom_meta, rules):
    """``<custom-meta>`` de parecer tem ``<meta-value>`` preenchido."""
    yield checks.required_element(
        custom_meta,
        "meta-value[normalize-space()]",
        rules["meta_value_error_level"],
        example="<meta-value>accept</meta-value>",
        title="Review recommendation value",
        item="custom-meta",
    )


def validate_custom_meta_value_is_allowed(custom_meta, rules):
    """``<meta-value>`` do parecer está na lista de recomendações permitidas."""
    meta_value = custom_meta.find("meta-value")
    if meta_value is None:
        return
    response = checks.allowed_value(
        meta_value,
        None,
        rules["meta_value_list"],
        rules["meta_value_list_error_level"],
        required=False,
        title="Review recommendation value list",
        item="custom-meta",
        sub_item="meta-value",
        expected=", ".join(rules["meta_value_list"]),
    )
    if response:
        yield response


def is_reviewer_report(document):
    """``reviewer-report`` ou tradução de um ``reviewer-report``."""
    return article_type(document) == "reviewer-report"


class PeerReviewValidation:
    """Valida um ``<article>`` ou ``<sub-article>`` de parecer."""

    def __init__(self, node, params=None):
        self.node = node
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        if not is_reviewer_report(self.node):
            return
        for custom_meta in own(self.node, CUSTOM_META_XPATH):
            yield from validate_custom_meta_has_meta_name(custom_meta, self.params)
            yield from validate_custom_meta_has_meta_value(custom_meta, self.params)
            yield from validate_custom_meta_value_is_allowed(custom_meta, self.params)


class XMLPeerReviewValidation:
    """Valida os pareceres do documento (artigo, sub-artigos e traduções)."""

    def __init__(self, xml_tree, params=None):
        self.xml_tree = xml_tree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        for doc in documents(self.xml_tree):
            yield from PeerReviewValidation(doc, self.params).validate()
