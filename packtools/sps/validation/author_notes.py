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
    validate_conflict,
    validate_fn_type_value,
    validate_label,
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


def validate_author_notes_fn(fn, rules):
    """Valida um ``<fn>`` de ``<author-notes>``."""
    yield checks.required_attribute(
        fn,
        "fn-type",
        rules["fn_type_error_level"],
        example='<fn fn-type="other">',
        title="@fn-type attribute presence",
        problem=N_("{element} is inside <author-notes> and does not have the attribute {attribute}, which identifies the type of the note"),
    )
    fn_type = fn.get("fn-type")
    if fn_type in REPLACED_FN_TYPES:
        error_level, problem, advice = REPLACED_FN_TYPES[fn_type]
        yield result(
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
    else:
        yield validate_fn_type_value(fn, rules)
    yield from validate_label(fn, rules)
    yield validate_conflict(fn, rules)


class XMLAuthorNotesValidation:
    """Valida os ``<author-notes>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xml_tree, rules=None):
        self.xml_tree = xml_tree
        self.rules = {**DEFAULT_RULES, **(rules or {})}

    def validate(self):
        for doc in documents(self.xml_tree):
            yield from checks.at_most_one(
                doc,
                own_xpath(doc, ".//author-notes"),
                self.rules["author_notes_occurrence_error_level"],
                title="author-notes uniqueness",
            )
            for author_notes in doc.xpath(own_xpath(doc, ".//author-notes")):
                for corresp in author_notes.findall("corresp"):
                    yield from validate_label(corresp, self.rules, label_required=False)
                for fn in author_notes.findall("fn"):
                    for response in validate_author_notes_fn(fn, self.rules):
                        if response:
                            yield response
