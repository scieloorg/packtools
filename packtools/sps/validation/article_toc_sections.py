"""
Validação da seção do sumário (``<article-categories>``) do artigo e das
traduções (SPS 1.10).

Cada documento (``<article>`` e cada ``<sub-article article-type="translation">``)
deve ter um só ``<subj-group subj-group-type="heading">`` com a seção do
sumário em ``<subject>``. Desde a SPS 1.10, a subseção vai no mesmo
``<subject>`` da seção ("Seção: Subseção"), e não em ``<subj-group>``
aninhado. O título do documento não deve ser parecido com o nome da seção.
"""

from copy import deepcopy

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.similarity_utils import how_similar
from packtools.sps.validation.xml_node import (
    metadata,
    node_text,
    root_of,
    translations,
)

DEFAULT_RULES = {
    "subj_group_type_error_level": "CRITICAL",
    "unexpected_subj_group_error_level": "CRITICAL",
    "subsection_error_level": "CRITICAL",
    "value_error_level": "CRITICAL",
    "article_title_and_toc_section_are_similar_error_level": "ERROR",
    "article_title_and_toc_section_max_similarity": 0.7,
}

HEADING_EXAMPLE = (
    '<article-categories><subj-group subj-group-type="heading">'
    "<subject>Original Article</subject></subj-group></article-categories>"
)


def _text(node):
    """Texto do nó sem ``<xref>`` e ``<fn>``."""
    if node is None:
        return None
    node = deepcopy(node)
    for item in node.xpath(".//xref | .//fn"):
        parent = item.getparent()
        if item.tail:
            previous = item.getprevious()
            if previous is not None:
                previous.tail = (previous.tail or "") + item.tail
            else:
                parent.text = (parent.text or "") + item.tail
        parent.remove(item)
    return node_text(node)


def validate_subj_group_type_is_allowed(subj_group, rules):
    """``<subj-group>`` tem ``@subj-group-type="heading"``."""
    if not subj_group.get("subj-group-type"):
        return checks.required_attribute(
            subj_group,
            "subj-group-type",
            rules["subj_group_type_error_level"],
            example='<subj-group subj-group-type="heading">',
        )
    return checks.allowed_value(
        subj_group,
        "subj-group-type",
        ["heading"],
        rules["subj_group_type_error_level"],
    )


def validate_subj_group_has_no_nested_subj_group(subj_group, subject, rules):
    """Subseção em ``<subj-group>`` aninhado (SPS 1.9)."""
    for nested in subj_group.xpath("subj-group"):
        subsection = " ".join(
            filter(None, (_text(node) for node in nested.xpath(".//subject")))
        )
        yield result(
            nested,
            title="table of contents section with subsection",
            item="subj-group",
            sub_item="subj-group",
            validation_type="format",
            is_valid=False,
            error_level=rules["subsection_error_level"],
            expected=f"{subject}: {subsection}",
            obtained=subsection,
            problem=N_('{element} marks the subsection "{subsection}" inside another <subj-group>, which is no longer used'),
            advice=N_(
                "Since SPS 1.10, the subsection goes in the same <subject> "
                "as the section, separated by a colon, dash or similar; in "
                "SPS 1.9, it was marked with a nested <subj-group>. Write "
                '<subj-group subj-group-type="heading"><subject>'
                "{subject}: {subsection}</subject></subj-group> and remove "
                "<subj-group><subject>{subsection}</subject></subj-group>"
            ),
            params={"subject": subject, "subsection": subsection},
            related=[subj_group],
        )


def validate_article_title_differs_from_subject(doc, subject_node, subject, rules):
    """O título do documento não deve repetir o nome da seção."""
    meta = metadata(doc)
    title_node = meta.find("title-group/article-title") if meta is not None else None
    article_title = _text(title_node)
    section = subject.split(":")[0].strip()
    if not article_title or not section:
        return None
    limit = rules["article_title_and_toc_section_max_similarity"]
    return result(
        title_node,
        title="document title must be meaningful",
        item="article-title",
        sub_item="subject",
        validation_type="match",
        is_valid=how_similar(article_title, section) < limit,
        error_level=rules["article_title_and_toc_section_are_similar_error_level"],
        expected="article title different from the table of contents section",
        obtained=article_title,
        problem=N_('The title "{article_title}" is almost the same as the table of contents section "{section}"'),
        advice=N_('Write a title that describes the content of the document, different from the name of the section "{section}". Meaningful titles are better ranked in search results'),
        params={"article_title": article_title, "section": section},
        related=[subject_node],
    )


def _subj_groups(doc):
    """``<article-meta>``/``<front-stub>`` (ou o próprio documento), ``<article-categories>`` e seus ``<subj-group>``."""
    meta = metadata(doc)
    container = meta if meta is not None else doc
    categories = container.find("article-categories")
    subj_groups = categories.findall("subj-group") if categories is not None else []
    return container, categories, subj_groups


def validate_document_has_subj_group(doc, rules):
    """O documento tem ``<article-categories>/<subj-group>`` (seção do sumário)."""
    container = _subj_groups(doc)[0]
    return checks.required_element(
        container,
        "article-categories/subj-group",
        rules["value_error_level"],
        example=HEADING_EXAMPLE,
        title="table of contents section",
        item="subj-group",
        problem=N_("{element} does not have the table of contents section (<subj-group subj-group-type=\"heading\">)"),
    )


def validate_article_categories_has_one_subj_group(categories, rules):
    """``<article-categories>`` tem no máximo um ``<subj-group>``."""
    yield from checks.at_most_one(
        categories,
        "subj-group",
        rules["unexpected_subj_group_error_level"],
        title="unexpected subject-group",
        advice=N_("Each document has only one table of contents section. Keep only one <subj-group> in {container} (lines {lines}) and remove the others"),
    )


def validate_subj_group_has_subject(subj_group, rules):
    """``<subj-group>`` tem ``<subject>`` não vazio."""
    return checks.required_element(
        subj_group,
        "subject[normalize-space()]",
        rules["value_error_level"],
        example="<subject>Original Article</subject>",
        title="table of contents section",
    )


def validate_document_toc_section(doc, rules):
    """
    Valida a seção do sumário de ``<article>`` ou de uma tradução:
    presença de ``<subj-group>``, um só ``<subj-group>``, ``@subj-group-type``,
    presença de ``<subject>``, ausência de subseção em ``<subj-group>``
    aninhado e título diferente da seção.
    """
    _, categories, subj_groups = _subj_groups(doc)
    if not subj_groups:
        yield validate_document_has_subj_group(doc, rules)
        return

    yield from validate_article_categories_has_one_subj_group(categories, rules)

    subj_group = subj_groups[0]
    yield validate_subj_group_type_is_allowed(subj_group, rules)

    subject_node = subj_group.find("subject")
    subject = _text(subject_node)
    yield validate_subj_group_has_subject(subj_group, rules)
    if not subject:
        return

    yield from validate_subj_group_has_no_nested_subj_group(subj_group, subject, rules)

    similarity = validate_article_title_differs_from_subject(doc, subject_node, subject, rules)
    if similarity:
        yield similarity


class XMLTocSectionsValidation:
    """Valida a seção do sumário do artigo e de cada tradução."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        root = root_of(self.xmltree)
        for doc in [root, *translations(root)]:
            yield from validate_document_toc_section(doc, self.params)
