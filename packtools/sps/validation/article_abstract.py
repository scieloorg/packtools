"""
Validação de ``<abstract>`` e ``<trans-abstract>`` (SPS 1.10).

Valida os resumos de ``<article-meta>`` e do ``<front-stub>`` de cada
``<sub-article>``:

- ``@abstract-type``: ausente (resumo simples ou estruturado) ou um dos
  valores permitidos (``key-points``, ``graphical``, ``summary``);
- todo resumo tem ``<title>`` com conteúdo;
- resumo simples ou estruturado exige ``<kwd-group>`` do mesmo idioma, com
  pelo menos um ``<kwd>``;
  ``graphical``, ``key-points`` e ``summary`` não têm palavras-chave
  próprias;
- ``key-points``: mais de um ``<p>`` e nenhum ``<list>``;
- ``graphical``: tem ``<graphic>`` (o conteúdo de ``<graphic>`` é validado em
  ``graphic.py``);
- presença do resumo conforme ``@article-type`` do artigo.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    XML_LANG,
    article_type,
    documents,
    get_attribute,
    metadata,
    node_text,
    own,
    root_of,
    start_tag,
)

DEFAULT_RULES = {
    "default_error_level": "ERROR",
    "kwd_error_level": "ERROR",
    "title_error_level": "ERROR",
    "abstract_type_error_level": "CRITICAL",
    "abstract_presence_error_level": "WARNING",
    "article_type_requires_abstract_error_level": "CRITICAL",
    "article_type_unexpects_abstract_error_level": "CRITICAL",
    "abstract_type_list": ["key-points", "graphical", "summary", None],
    "article_type_requires": ["case-report", "research-article", "review-article"],
    "article_type_unexpects": [
        "addendum",
        "article-commentary",
        "book-review",
        "brief-report",
        "correction",
        "discussion",
        "editorial",
        "expression-of-concern",
        "letter",
        "obituary",
        "partial-retraction",
        "rapid-communication",
        "reply",
        "retraction",
        "other",
    ],
    "article_type_neutral": [
        "clinical-instruction",
        "data-article",
        "oration",
        "product-review",
        "reviewer-report",
    ],
}

# regras específicas de cada @abstract-type, dentro dos parâmetros
RULES_BY_TYPE = {
    None: "abstract_rules",
    "key-points": "highlight_rules",
    "graphical": "graphical_abstract_rules",
    "summary": "summary_rules",
}

SPECIAL_TYPES = ("key-points", "graphical", "summary")

ABSTRACTS_XPATH = (
    "front/article-meta/abstract | front/article-meta/trans-abstract"
    " | front-stub/abstract | front-stub/trans-abstract"
)


def _level(rules, name):
    return rules.get(name) or rules["default_error_level"]


def abstract_lang(abstract):
    """Idioma do resumo: o seu @xml:lang ou o do documento a que pertence."""
    node = abstract
    while node is not None:
        lang = node.get(XML_LANG)
        if lang:
            return lang
        node = node.getparent()
    return None


def _kwd_groups(abstract, lang):
    parent = abstract.getparent()
    return [
        kwd_group
        for kwd_group in parent.findall("kwd-group")
        if get_attribute(kwd_group, "xml:lang") == lang
    ]


def _has_kwd(kwd_group):
    """``<kwd-group>`` tem pelo menos um ``<kwd>`` com texto."""
    return any(node_text(kwd) for kwd in kwd_group.findall("kwd"))


def _has_standard_abstract(abstract, lang):
    parent = abstract.getparent()
    return any(
        node.get("abstract-type") is None and abstract_lang(node) == lang
        for node in parent
        if node.tag in ("abstract", "trans-abstract")
    )


def validate_abstract_type_is_allowed(abstract, rules):
    """
    ``@abstract-type`` tem valor permitido. ``abstract-type=""`` (ou só com
    espaços) é apontado como atributo sem valor.
    """
    allowed = rules["abstract_type_list"] or []
    value = abstract.get("abstract-type")
    if value is not None and not value.strip():
        return checks.required_attribute(
            abstract,
            "abstract-type",
            rules["abstract_type_error_level"],
            title="@abstract-type",
            item="abstract",
            advice=N_("Remove {attribute} from {element} if it is a simple or structured abstract, or fill in one of the allowed values: {allowed}"),
            params={"allowed": ", ".join(v for v in allowed if v)},
        )
    return checks.allowed_value(
        abstract,
        "abstract-type",
        [value for value in allowed if value],
        rules["abstract_type_error_level"],
        required=None not in allowed,
        title="@abstract-type",
        item="abstract",
    )


def validate_abstract_has_kwd_group(abstract, rules):
    """
    Resumo simples ou estruturado (sem ``@abstract-type``) exige
    ``<kwd-group>`` do mesmo idioma com pelo menos um ``<kwd>``. Se os
    ``<kwd-group>`` do idioma não têm ``<kwd>`` (vazios ou só com
    ``<title>``), o resultado aponta o primeiro.
    """
    if abstract.get("abstract-type") is not None:
        return None
    lang = abstract_lang(abstract)
    all_groups = _kwd_groups(abstract, lang)
    kwd_groups = [kwd_group for kwd_group in all_groups if _has_kwd(kwd_group)]
    if all_groups and not kwd_groups:
        return result(
            all_groups[0],
            title="kwd",
            item="abstract",
            sub_item="kwd",
            validation_type="exist",
            is_valid=False,
            error_level=_level(rules, "kwd_error_level"),
            problem=N_("{element} has no <kwd>, so {abstract} has no keywords in the same language"),
            advice=N_("Add one <kwd> for each keyword inside {element}. Example: <kwd>keyword</kwd>"),
            params={"lang": lang, "abstract": start_tag(abstract)},
            expected=f'<kwd-group xml:lang="{lang}"><kwd>',
            obtained=start_tag(all_groups[0]),
            related=[abstract],
        )
    return result(
        abstract,
        title="kwd",
        item="abstract",
        sub_item="kwd",
        validation_type="exist",
        is_valid=bool(kwd_groups),
        error_level=_level(rules, "kwd_error_level"),
        problem=N_('{element} has no <kwd-group> with the keywords in the same language (xml:lang="{lang}")'),
        advice=N_('Add the keywords next to {element}. Example: <kwd-group xml:lang="{lang}"><kwd>keyword</kwd></kwd-group>'),
        params={"lang": lang},
        expected=f'<kwd-group xml:lang="{lang}">',
        obtained=start_tag(kwd_groups[0]) if kwd_groups else None,
        related=kwd_groups,
    )


def validate_abstract_has_no_kwd_group(abstract, rules):
    """
    Nos tipos ``graphical``, ``key-points`` e ``summary``, um
    ``<kwd-group>`` do mesmo idioma só é erro se não há resumo simples ou
    estruturado nesse idioma, ao qual ele pertenceria. Outros valores de
    ``@abstract-type`` (vazio ou não permitido) não se aplicam: o valor é
    apontado em ``validate_abstract_type_is_allowed``.
    """
    if abstract.get("abstract-type") not in SPECIAL_TYPES:
        return None
    lang = abstract_lang(abstract)
    kwd_groups = _kwd_groups(abstract, lang)
    if not kwd_groups or _has_standard_abstract(abstract, lang):
        return None
    return result(
        kwd_groups[0],
        title="unexpected kwd",
        item="abstract",
        sub_item="kwd",
        validation_type="exist",
        is_valid=False,
        error_level=_level(rules, "kwd_error_level"),
        problem=N_('{element} is associated by language only with {abstract}, but abstracts of type "{abstract_type}" do not have keywords'),
        advice=N_('Remove {element}, or add the simple or structured abstract in xml:lang="{lang}" to which these keywords belong'),
        params={
            "lang": lang,
            "abstract": start_tag(abstract),
            "abstract_type": abstract.get("abstract-type"),
        },
        expected=None,
        obtained=start_tag(kwd_groups[0]),
        related=[abstract],
    )


def validate_key_points_abstract_has_multiple_p(abstract, rules):
    """``key-points``: um destaque por ``<p>`` (mais de um)."""
    paragraphs = abstract.findall("p")
    return result(
        abstract,
        title="p",
        item="abstract",
        sub_item="p",
        validation_type="exist",
        is_valid=len(paragraphs) > 1,
        error_level=_level(rules, "p_error_level"),
        problem=N_("{element} has {count} <p>, but highlights must have more than one, one for each highlight"),
        advice=N_('Put each highlight in its own <p> inside {element}. Example: <p>First highlight</p><p>Second highlight</p>'),
        params={"count": len(paragraphs)},
        expected="more than one <p>",
        obtained=f"{len(paragraphs)} <p>",
        related=paragraphs,
    )


def validate_key_points_abstract_has_no_list(abstract, rules):
    """``key-points``: destaques em ``<p>``, nenhum ``<list>``."""
    yield from checks.forbidden(
        abstract,
        ".//list",
        _level(rules, "list_error_level"),
        title="list",
        item="abstract",
        advice=N_("Replace {element} with one <p> for each highlight in {container}"),
    )


def validate_abstract_has_title(abstract, rules):
    """``<abstract>``/``<trans-abstract>`` tem ``<title>``."""
    return checks.required_element(
        abstract,
        "title",
        _level(rules, "title_error_level"),
        example="<title>Abstract</title>",
        require_content=True,
        title="title",
        item="abstract",
    )


def validate_graphical_abstract_has_graphic(abstract, rules):
    """Resumo ``graphical`` tem ``<graphic>``."""
    return checks.required_element(
        abstract,
        ".//graphic",
        _level(rules, "graphic_error_level"),
        example='<fig id="va1"><graphic xlink:href="image.jpg"/></fig>',
        title="graphic",
        item="abstract",
    )


def validate_abstract(abstract, rules):
    """
    Valida um ``<abstract>`` ou ``<trans-abstract>``: ``@abstract-type``,
    ``<title>``, ``<kwd-group>`` do mesmo idioma (exigido ou não esperado,
    conforme o tipo) e, conforme o tipo, os destaques (``key-points``) ou a
    imagem (``graphical``).
    """
    abstract_type = abstract.get("abstract-type")
    results = [
        validate_abstract_type_is_allowed(abstract, rules),
        validate_abstract_has_title(abstract, rules),
        validate_abstract_has_kwd_group(abstract, rules),
        validate_abstract_has_no_kwd_group(abstract, rules),
    ]
    if abstract_type == "key-points":
        results.append(validate_key_points_abstract_has_multiple_p(abstract, rules))
        results.extend(validate_key_points_abstract_has_no_list(abstract, rules))
    elif abstract_type == "graphical":
        results.append(validate_graphical_abstract_has_graphic(abstract, rules))
    for response in results:
        if response:
            yield response


def validate_document_has_abstract(article, abstracts, rules):
    """
    Presença de resumo simples ou estruturado no artigo, conforme o
    ``@article-type``: obrigatório, não esperado ou opcional. Outros tipos
    não geram resultado (``@article-type`` inválido é informado no grupo
    "article-type").
    """
    doc_type = article_type(article)
    standard = [node for node in abstracts if node.get("abstract-type") is None]
    common = {
        "title": "abstract",
        "item": "abstract",
        "validation_type": "exist",
        "params": {"article_type": doc_type},
    }
    if doc_type in rules["article_type_requires"]:
        node = metadata(article)
        yield result(
            standard[0] if standard else (node if node is not None else article),
            is_valid=bool(standard),
            error_level=rules["article_type_requires_abstract_error_level"],
            problem=N_('{element} has no <abstract>, which is required for article-type="{article_type}"'),
            advice=N_('Add the abstract of the article in <abstract>. Example: <abstract><title>Abstract</title><p>...</p></abstract>. If the document has no abstract, check whether article-type="{article_type}" is correct'),
            expected="abstract",
            obtained=start_tag(standard[0]) if standard else None,
            **common,
        )
    elif doc_type in rules["article_type_unexpects"]:
        if not standard:
            yield result(
                article,
                is_valid=True,
                error_level=rules["article_type_unexpects_abstract_error_level"],
                problem=None,
                advice=None,
                expected="no abstract",
                obtained=None,
                **common,
            )
        for node in standard:
            yield result(
                node,
                is_valid=False,
                error_level=rules["article_type_unexpects_abstract_error_level"],
                problem=N_('{element} is not expected in documents with article-type="{article_type}"'),
                advice=N_('Remove {element}, or check whether article-type="{article_type}" is correct'),
                expected="no abstract",
                obtained=start_tag(node),
                **common,
            )
    elif doc_type in rules["article_type_neutral"]:
        yield result(
            standard[0] if standard else article,
            is_valid=True,
            error_level=rules["default_error_level"],
            problem=None,
            advice=None,
            expected="abstract is optional",
            obtained=start_tag(standard[0]) if standard else None,
            **common,
        )


class XMLAbstractsValidation:
    """
    Valida os resumos do artigo e dos ``<sub-article>``.

    ``params`` tem as regras de cada tipo de resumo em ``abstract_rules``
    (simples e estruturado, e base dos demais), ``highlight_rules``
    (``key-points``), ``graphical_abstract_rules`` e ``summary_rules``.
    """

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        params = params or {}
        self.rules = {**DEFAULT_RULES, **(params.get("abstract_rules") or {})}
        self.rules_by_type = {
            abstract_type: {**self.rules, **(params.get(key) or {})}
            for abstract_type, key in RULES_BY_TYPE.items()
        }

    def validate(self):
        root = root_of(self.xmltree)
        for doc in documents(self.xmltree):
            abstracts = own(doc, ABSTRACTS_XPATH)
            for abstract in abstracts:
                rules = self.rules_by_type.get(abstract.get("abstract-type"), self.rules)
                yield from validate_abstract(abstract, rules)
            if doc is root:
                yield from validate_document_has_abstract(doc, abstracts, self.rules)
