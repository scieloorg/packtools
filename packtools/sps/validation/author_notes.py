"""
Validação de ``<author-notes>`` e de suas notas ``<fn>`` e ``<corresp>``
(SPS 1.10).

As verificações comuns às notas (rótulo, valor de ``@fn-type``, declaração de
conflito de interesses) ficam em ``fn.py``. A presença de
``<fn fn-type="edited-by">`` é validada em ``fn.py``
(``XMLFnGroupValidation.validate_edited_by``).
"""

from packtools.sps.validation import checks
from packtools.sps.validation.fn import (
    own_xpath,
    validate_fn_type_conflict_matches_dtd_version,
    validate_fn_type_is_allowed,
    validate_note_has_label,
)
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import documents

DEFAULT_RULES = {
    "corresp_bold_error_level": "CRITICAL",
    "corresp_title_error_level": "CRITICAL",
    "fn_bold_error_level": "CRITICAL",
    "fn_title_error_level": "CRITICAL",
    "fn_label_error_level": "WARNING",
    "current-aff_error_level": "CRITICAL",
    "con_error_level": "CRITICAL",
    "corresp_fn_type_error_level": "WARNING",
    "conflict_error_level": "CRITICAL",
    "fn_type_error_level": "CRITICAL",
    "author_notes_occurrence_error_level": "ERROR",
    "fn_type_expected_values": [
        "abbr",
        "coi-statement",
        "conflict",
        "deceased",
        "edited-by",
        "equal",
        "on-leave",
        "other",
        "participating-researchers",
        "present-address",
        "presented-by",
        "previously-at",
        "study-group-members",
    ],
}

# @fn-type que não devem ser usados em <author-notes>: regra do nível,
# descrição do problema e orientação
REPLACED_FN_TYPES = {
    "corresp": (
        "corresp_fn_type_error_level",
        N_("{element} identifies the corresponding author with a note, but this information is identified with <corresp>"),
        N_('Replace <fn fn-type="corresp"> with <corresp> inside <author-notes>. Example: <corresp id="c1"><label>*</label>Correspondence: <email>name@example.org</email></corresp>'),
    ),
    "current-aff": (
        "current-aff_error_level",
        N_('{element} uses fn-type="current-aff", which is no longer used'),
        N_("Remove this note and inform the current affiliation of the author in <bio> inside <contrib>"),
    ),
    "con": (
        "con_error_level",
        N_('{element} uses fn-type="con", which is no longer used'),
        N_('Remove this note and identify the contribution of each author with <role> inside <contrib>. Example: <role content-type="https://credit.niso.org/contributor-roles/conceptualization/">Conceptualization</role>'),
    ),
}


def validate_author_notes_fn_has_fn_type(fn, rules):
    """``<fn>`` de ``<author-notes>`` deve ter ``@fn-type``."""
    return checks.required_attribute(
        fn,
        "fn-type",
        # @fn-type ausente pode ter nível próprio (fn_type_presence_error_level)
        rules.get("fn_type_presence_error_level") or rules["fn_type_error_level"],
        example='<fn fn-type="other">',
        title="@fn-type attribute presence",
        problem=N_("{element} is inside <author-notes> and does not have the attribute {attribute}, which identifies the type of the note"),
    )


def validate_author_notes_fn_type_is_allowed(fn, rules):
    """
    ``@fn-type`` de ``<fn>`` de ``<author-notes>`` não pode ser um dos
    substituídos (``REPLACED_FN_TYPES``) e deve estar entre os permitidos.
    """
    fn_type = fn.get("fn-type")
    if fn_type in REPLACED_FN_TYPES:
        error_level, problem, advice = REPLACED_FN_TYPES[fn_type]
        return result(
            fn,
            title=f"unexpected {fn_type}",
            item="fn",
            sub_item="@fn-type",
            validation_type="unexpected",
            is_valid=False,
            error_level=rules[error_level],
            expected=None,
            obtained=fn_type,
            problem=problem,
            advice=advice,
        )
    return validate_fn_type_is_allowed(fn, rules)


def validate_author_notes_fn(fn, rules):
    """
    Valida um ``<fn>`` de ``<author-notes>``: presença e valor de
    ``@fn-type``, rótulo e tipo da declaração de conflito de interesses.
    """
    yield validate_author_notes_fn_has_fn_type(fn, rules)
    yield validate_author_notes_fn_type_is_allowed(fn, rules)
    yield from validate_note_has_label(fn, rules)
    yield validate_fn_type_conflict_matches_dtd_version(fn, rules)


def validate_author_notes_occurs_at_most_once(doc, rules):
    """No máximo um ``<author-notes>`` por documento."""
    yield from checks.at_most_one(
        doc,
        own_xpath(doc, ".//author-notes"),
        rules["author_notes_occurrence_error_level"],
        title="author-notes uniqueness",
    )


class XMLAuthorNotesValidation:
    """Valida os ``<author-notes>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xml_tree, rules=None):
        self.xml_tree = xml_tree
        self.rules = {**DEFAULT_RULES, **(rules or {})}

    def validate(self):
        for doc in documents(self.xml_tree):
            yield from validate_author_notes_occurs_at_most_once(doc, self.rules)
            for author_notes in doc.xpath(own_xpath(doc, ".//author-notes")):
                for corresp in author_notes.findall("corresp"):
                    yield from validate_note_has_label(corresp, self.rules, label_required=False)
                for fn in author_notes.findall("fn"):
                    for response in validate_author_notes_fn(fn, self.rules):
                        if response:
                            yield response
