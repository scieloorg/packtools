"""
Validação de ``<fn-group>`` e de suas notas ``<fn>`` (SPS 1.10).

As verificações de uma nota (rótulo, ``@fn-type``, declaração de conflito de
interesses) ficam aqui e também são usadas por ``author_notes.py``, que
valida ``<author-notes>`` e suas notas.
"""

import re

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    documents,
    node_text,
    root_of,
    start_tag,
)

DEFAULT_RULES = {
    "fn_label_error_level": "WARNING",
    "fn_title_error_level": "CRITICAL",
    "fn_bold_error_level": "CRITICAL",
    "fn_type_error_level": "CRITICAL",
    "conflict_error_level": "CRITICAL",
    "fn_group_occurrence_error_level": "ERROR",
    "edited_by_error_level": "CRITICAL",
    "edited_by_required_article_types": [
        "data-article",
        "brief-report",
        "case-report",
        "rapid-communication",
        "research-article",
        "review-article",
    ],
    "fn_type_expected_values": [
        "abbr",
        "com",
        "coi-statement",
        "conflict",
        "corresp",
        "custom",
        "data-availability",
        "deceased",
        "edited-by",
        "equal",
        "financial-disclosure",
        "on-leave",
        "other",
        "participating-researchers",
        "present-address",
        "presented-at",
        "presented-by",
        "previously-at",
        "study-group-members",
        "supplementary-material",
        "supported-by",
    ],
}

# <fn-group> que não conta como o grupo de notas do documento
NOT_IN_TABLE = "[not(ancestor::table-wrap-foot)]"


def own_xpath(document, xpath):
    """
    Restringe ``xpath`` (relativo a ``document``) aos nós do próprio
    documento, sem os de ``<sub-article>``/``<response>`` aninhados. Útil
    para ``checks.at_most_one``, que recebe um xpath.
    """
    depth = len(document.xpath("ancestor-or-self::sub-article | ancestor-or-self::response"))
    return f"{xpath}[count(ancestor::sub-article | ancestor::response) = {depth}]"


def dtd_version(node):
    """
    Retorna ``(major, minor)`` do ``@dtd-version`` de ``<article>`` (por
    exemplo, ``"1.1d3"`` → ``(1, 1)``), ou ``None``.
    """
    value = node.getroottree().getroot().get("dtd-version") or ""
    match = re.match(r"\s*(\d+)\.(\d+)", value)
    return (int(match[1]), int(match[2])) if match else None


# ---------------------------------------------------------------------------
# verificações de uma nota (<fn> e <corresp>)
# ---------------------------------------------------------------------------


def _opening_bold(note):
    """
    O ``<bold>`` que abre a nota (primeiro item, sem texto antes), que faz o
    papel de rótulo; ``None`` se a nota não começa com ``<bold>``. Um
    ``<label/>`` vazio antes dele não conta.
    """
    if (note.text or "").strip():
        return None
    for child in note:
        if child.tag == "label" and not (node_text(child) or len(child) or child.attrib):
            if (child.tail or "").strip():
                return None
            continue
        return child if child.tag == "bold" else None
    return None


def validate_note_has_label(note, rules, label_required=True):
    """
    O rótulo da nota (``<fn>`` ou ``<corresp>``) deve ser marcado com
    ``<label>``, e não com ``<title>`` ou ``<bold>``. A regra de cada caso é
    ``<tag>_title_error_level``, ``<tag>_bold_error_level`` e
    ``<tag>_label_error_level``.

    Em ``<corresp>`` (``label_required=False``), ``<label>`` é opcional e
    ``<bold>`` ao lado de ``<label>`` é só destaque (por exemplo, do nome).

    ``<bold>`` só é apontado quando abre a nota (primeiro item, sem texto
    antes), porque aí faz o papel de rótulo; no meio do texto é destaque e
    continua ``<bold>``. ``<label/>`` vazio não conta como rótulo: em ``<fn>``
    gera o aviso de rótulo vazio e, em ``<corresp>``, o ``<bold>`` que abre a
    nota continua apontado.
    """
    name = note.tag
    has_label = any(
        node_text(label) or len(label) or label.attrib
        for label in note.findall("label")
    )
    bold = _opening_bold(note)
    wrong = [
        node
        for node in note.xpath("title | bold")
        if node.tag == "title"
        or (node is bold and (label_required or not has_label))
    ]
    for node in wrong:
        if name == "corresp" and node.tag == "bold":
            advice = N_('If <bold> marks the label of <corresp>, such as "Corresponding author:", replace <corresp><bold> with <corresp><label>. SPS 1.10 does not allow <bold> to identify note labels')
        else:
            advice = N_("Replace {element} with <label>, keeping the text of the label: <label>{text}</label>")
        yield result(
            node,
            title=f"unexpected {node.tag} element",
            item=name,
            sub_item=f"unexpected {node.tag}",
            validation_type="unexpected",
            is_valid=False,
            error_level=rules[f"{name}_{node.tag}_error_level"],
            expected=f"{name}/label",
            obtained=f"{name}/{node.tag}",
            problem=N_("{note} uses {element} to identify its label, but note labels are identified with <label>"),
            advice=advice,
            params={"note": start_tag(note), "text": node_text(node) or ""},
            related=[note],
        )
    if label_required and not wrong:
        yield checks.required_element(
            note,
            "label",
            rules[f"{name}_label_error_level"],
            example="<label>1</label>",
            require_content=True,
            title="label",
        )


def validate_fn_type_is_allowed(fn, rules):
    """O valor de ``@fn-type``, se houver, deve estar entre os permitidos."""
    return checks.allowed_value(
        fn,
        "fn-type",
        rules["fn_type_expected_values"],
        rules["fn_type_error_level"],
        required=False,
        title="fn-type value",
    )


def validate_fn_type_conflict_matches_dtd_version(fn, rules):
    """
    A declaração de conflito de interesses usa ``fn-type="conflict"`` em
    documentos com ``dtd-version`` menor que 1.3 e ``fn-type="coi-statement"``
    a partir de 1.3. Sem ``@dtd-version`` reconhecível, não se aplica.
    """
    fn_type = fn.get("fn-type")
    version = dtd_version(fn)
    if fn_type not in ("conflict", "coi-statement") or version is None:
        return None
    expected = "conflict" if version < (1, 3) else "coi-statement"
    return result(
        fn,
        title="conflict of interest declaration",
        item="fn",
        sub_item="@fn-type",
        validation_type="value",
        is_valid=fn_type == expected,
        error_level=rules["conflict_error_level"],
        expected=expected,
        obtained=fn_type,
        problem=N_('{element} uses fn-type="{value}", but in documents with dtd-version="{dtd_version}" the conflict of interest statement is identified with fn-type="{fn_type}"'),
        advice=N_('Replace fn-type="{value}" with fn-type="{fn_type}". Use fn-type="conflict" when dtd-version is lower than 1.3 and fn-type="coi-statement" from 1.3 on'),
        params={
            "value": fn_type,
            "fn_type": expected,
            "dtd_version": root_of(fn.getroottree()).get("dtd-version"),
        },
    )


def validate_fn_has_fn_type(fn, rules):
    """``<fn>`` de ``<fn-group>`` deve ter ``@fn-type``."""
    return checks.required_attribute(
        fn,
        "fn-type",
        rules["fn_type_error_level"],
        example='<fn fn-type="other">',
        title="@fn-type attribute presence in fn-group",
        problem=N_("{element} is inside <fn-group> and does not have the attribute {attribute}, which identifies the type of the note"),
    )


def validate_fn(fn, rules):
    """
    Valida um ``<fn>`` de ``<fn-group>``: presença e valor de ``@fn-type``
    (exceto em notas de tabela), rótulo e tipo da declaração de conflito de
    interesses.
    """
    if not fn.xpath("ancestor::table-wrap-foot"):
        # notas de tabela não precisam de @fn-type
        yield validate_fn_has_fn_type(fn, rules)
        yield validate_fn_type_is_allowed(fn, rules)
    yield from validate_note_has_label(fn, rules)
    yield validate_fn_type_conflict_matches_dtd_version(fn, rules)


def validate_fn_group_occurs_at_most_once(doc, rules):
    """
    No máximo um ``<fn-group>`` por documento (sem contar os de
    ``<table-wrap-foot>``).
    """
    yield from checks.at_most_one(
        doc,
        own_xpath(doc, ".//fn-group" + NOT_IN_TABLE),
        rules["fn_group_occurrence_error_level"],
        title="fn-group uniqueness",
    )


class XMLFnGroupValidation:
    """Valida os ``<fn-group>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xml_tree, rules=None):
        self.xml_tree = xml_tree
        self.rules = {**DEFAULT_RULES, **(rules or {})}

    def validate(self):
        for doc in documents(self.xml_tree):
            yield from validate_fn_group_occurs_at_most_once(doc, self.rules)
            for fn_group in doc.xpath(own_xpath(doc, ".//fn-group")):
                for fn in fn_group.findall("fn"):
                    for response in validate_fn(fn, self.rules):
                        if response:
                            yield response

    def validate_edited_by(self):
        """
        ``<fn fn-type="edited-by">`` em ``<author-notes>`` de
        ``<article-meta>`` é obrigatório para os ``@article-type`` de
        ``edited_by_required_article_types``.
        """
        root = root_of(self.xml_tree)
        article_type = root.get("article-type")
        if article_type not in self.rules["edited_by_required_article_types"]:
            return
        found = root.xpath("front/article-meta/author-notes/fn[@fn-type='edited-by']")
        candidates = found or (
            root.xpath("front/article-meta/author-notes")
            or root.xpath("front/article-meta")
            or [root]
        )
        node = candidates[0]
        yield result(
            node,
            title="edited-by",
            item="fn",
            sub_item="@fn-type",
            validation_type="exist",
            is_valid=bool(found),
            error_level=self.rules["edited_by_error_level"],
            expected='<fn fn-type="edited-by">',
            obtained=start_tag(found[0]) if found else None,
            problem=N_('{element} does not have <fn fn-type="edited-by">, which identifies the editor responsible for the peer review and is required for documents of type {article_type}'),
            advice=N_('Add the editor responsible for the peer review to <author-notes> in <article-meta>. Example: <author-notes><fn fn-type="edited-by"><label>Editor:</label><p>Name of the editor</p></fn></author-notes>'),
            params={"article_type": article_type},
        )
