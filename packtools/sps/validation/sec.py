"""
Validação de ``<sec>`` (SPS 1.10).

Valida as seções de ``<body>`` e ``<back>`` do artigo e de cada
``<sub-article>``/``<response>``; as seções de resumos (``<abstract>`` em
``<front>``) não entram. A presença da declaração de disponibilidade de dados
é validada em ``article_data_availability.py``.
"""

import re

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import documents, node_text, own

DEFAULT_RULES = {
    "title_error_level": "CRITICAL",
    "sec_type_value_error_level": "ERROR",
    "transcript_id_error_level": "ERROR",
    "combined_format_error_level": "WARNING",
    "non_combinable_error_level": "WARNING",
    "content_error_level": "WARNING",
    "valid_sec_types": [
        "cases",
        "conclusions",
        "data-availability",
        "discussion",
        "intro",
        "materials",
        "methods",
        "results",
        "subjects",
        "supplementary-material",
        "transcript",
    ],
    "non_combinable_sec_types": [
        "data-availability",
        "supplementary-material",
        "transcript",
    ],
}

SEPARATORS = re.compile(r"[|,\s]+")


def sec_types(sec):
    """Retorna os tipos de ``@sec-type``, qualquer que seja o separador."""
    return [part for part in SEPARATORS.split(sec.get("sec-type") or "") if part]


def validate_sec_type_is_allowed(sec, rules):
    """Cada tipo de ``@sec-type`` (se houver) deve estar em ``valid_sec_types``."""
    sec_type = sec.get("sec-type")
    if not sec_type:
        return None
    allowed = rules["valid_sec_types"]
    invalid = [part for part in sec_types(sec) if part not in allowed]
    return result(
        sec,
        title="sec type value",
        item="sec",
        sub_item="@sec-type",
        validation_type="value in list",
        is_valid=not invalid,
        error_level=rules["sec_type_value_error_level"],
        expected=list(allowed),
        obtained=sec_type,
        problem=N_('In {element}, the value "{value}" of {attribute} is not allowed'),
        advice=N_('Replace "{value}" with one of the allowed values: {allowed}. To combine types, separate them with "|", for example sec-type="materials|methods"'),
        params={
            "attribute": "@sec-type",
            "value": " ".join(invalid),
            "allowed": ", ".join(allowed),
        },
    )


def validate_sec_type_combined_format(sec, rules):
    """Tipos combinados em ``@sec-type`` são separados por "|", sem espaços."""
    sec_type = sec.get("sec-type")
    parts = sec_types(sec)
    if len(parts) > 1 and "|".join(parts) != sec_type:
        return result(
            sec,
            title="sec type combined format",
            item="sec",
            sub_item="@sec-type",
            validation_type="format",
            is_valid=False,
            error_level=rules["combined_format_error_level"],
            expected="|".join(parts),
            obtained=sec_type,
            problem=N_('In {element}, the types of @sec-type are not separated by "|"'),
            advice=N_('Separate the types with "|", without spaces: sec-type="{expected}"'),
            params={"expected": "|".join(parts)},
        )
    return None


def validate_sec_type_non_combinable_is_alone(sec, rules):
    """Os tipos de ``non_combinable_sec_types`` não são combinados com outros."""
    sec_type = sec.get("sec-type")
    parts = sec_types(sec)
    non_combinable = [part for part in parts if part in rules["non_combinable_sec_types"]]
    if len(parts) > 1 and non_combinable:
        return result(
            sec,
            title="sec type non-combinable",
            item="sec",
            sub_item="@sec-type",
            validation_type="format",
            is_valid=False,
            error_level=rules["non_combinable_error_level"],
            expected=non_combinable[0],
            obtained=sec_type,
            problem=N_('In {element}, the type "{value}" is combined with other types, but it must be used alone'),
            advice=N_('Use sec-type="{value}" alone. If the section also has content of other types, split it into separate sections'),
            params={"value": non_combinable[0]},
        )
    return None


def validate_sec_transcript_has_id(sec, rules):
    """``<sec sec-type="transcript">`` deve ter ``@id``."""
    if "transcript" in sec_types(sec):
        return checks.required_attribute(
            sec,
            "id",
            rules["transcript_id_error_level"],
            example='<sec sec-type="transcript" id="sec1">',
            title="transcript id",
            problem=N_("{element} is a transcript and does not have the attribute {attribute}, which allows <xref> to refer to it"),
        )
    return None


def validate_sec_supplementary_material_has_items(sec, rules):
    """
    ``<sec sec-type="supplementary-material">`` deve ter um
    ``<supplementary-material>`` para cada item suplementar; um ``<p>`` sozinho
    não basta. Conta também o item marcado dentro de um ``<p>`` da seção.
    """
    if "supplementary-material" not in sec_types(sec):
        return None
    count = len(sec.xpath("supplementary-material | p/supplementary-material"))
    return result(
        sec,
        title="supplementary material sec content",
        item="sec",
        sub_item="supplementary-material",
        validation_type="exist",
        is_valid=count > 0,
        error_level=rules["content_error_level"],
        expected="one <supplementary-material> for each supplementary item",
        obtained=f"{count} <supplementary-material>",
        problem=N_("The supplementary material section {element} has {count} <supplementary-material>; expected one for each supplementary item"),
        advice=N_("Mark each supplementary item with <supplementary-material> inside this section"),
        params={"count": count},
    )


def validate_sec_has_paragraph_or_subsection(sec, rules):
    """
    As demais ``<sec>`` devem ter ao menos um parágrafo ``<p>`` ou uma
    subseção ``<sec>``. A seção de material suplementar é validada por
    ``validate_sec_supplementary_material_has_items``.
    """
    if "supplementary-material" in sec_types(sec):
        return None
    paragraph_count = len(sec.findall("p"))
    sub_sec_count = len(sec.findall("sec"))
    return result(
        sec,
        title="sec content",
        item="sec",
        sub_item="p",
        validation_type="exist",
        is_valid=paragraph_count > 0 or sub_sec_count > 0,
        error_level=rules["content_error_level"],
        expected="at least one paragraph <p> or one subsection <sec>",
        obtained=f"{paragraph_count} <p>, {sub_sec_count} <sec>",
        problem=N_("The section {element} has {paragraph_count} paragraphs <p> and {sub_sec_count} subsections <sec>; expected at least one paragraph or one subsection"),
        advice=N_("Mark the section text with paragraphs <p>, or divide the section into subsections <sec>"),
        params={"paragraph_count": paragraph_count, "sub_sec_count": sub_sec_count},
    )


def validate_sec_has_title(sec, rules):
    """``<sec>`` deve ter ``<title>`` com texto."""
    return checks.required_element(
        sec,
        "title[normalize-space()]",
        rules["title_error_level"],
        example="<title>Methods</title>",
        title="sec title",
        obtained=node_text(sec.find("title")),
        problem=N_("{element} does not have a title, which is required for accessibility"),
        advice=N_("Add the title of the section inside {element}. Example: {example}"),
    )


def validate_sec(sec, rules):
    """
    Valida uma ``<sec>``: título, valores, formato e combinações de
    ``@sec-type``, ``@id`` de transcrição e conteúdo (parágrafo ou
    subseção; itens da seção de material suplementar).
    """
    responses = (
        validate_sec_has_title(sec, rules),
        validate_sec_type_is_allowed(sec, rules),
        validate_sec_type_combined_format(sec, rules),
        validate_sec_type_non_combinable_is_alone(sec, rules),
        validate_sec_transcript_has_id(sec, rules),
        validate_sec_supplementary_material_has_items(sec, rules),
        validate_sec_has_paragraph_or_subsection(sec, rules),
    )
    yield from (response for response in responses if response)


class XMLSecValidation:
    """Valida as ``<sec>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        yield from self.validate_secs()

    def validate_secs(self):
        for doc in documents(self.xmltree):
            for sec in own(doc, "body//sec | back//sec"):
                yield from validate_sec(sec, self.params)
