"""
Validação dos dados de acessibilidade (SPS 1.10).

Este módulo é o dono de ``<alt-text>``, ``<long-desc>``, da transcrição
(``<sec sec-type="transcript">``) e de ``<speech>``/``<speaker>``.

Em cada ``<graphic>``, ``<inline-graphic>``, ``<media>`` e ``<inline-media>``
(os "elementos descritos"):

- ``<graphic>`` e ``<inline-graphic>`` devem ter ``<alt-text>`` (ou
  ``<long-desc>``);
- ``<alt-text>`` com até ``alt_text_max_length`` caracteres; ``<long-desc>``
  com mais que isso e no máximo um por elemento;
- ``@content-type`` de ``<alt-text>``/``<long-desc>`` entre os aceitos;
- ``<alt-text>``/``<long-desc>`` não repetem ``<label>`` nem o título da
  legenda;
- ``<alt-text>null</alt-text>`` (imagem decorativa) não combina com
  ``<long-desc>``;
- em ``<media>``/``<inline-media>``, ``<alt-text>``/``<long-desc>`` só em
  áudio e vídeo (``described_media_types``); áudio e vídeo devem ter
  transcrição, ligada por ``<xref ref-type="sec">``.

Nos nomes das funções, "description" é ``<alt-text>`` ou ``<long-desc>``.

Além disso, ``<alt-text>``/``<long-desc>`` só podem estar nos elementos
descritos, e cada ``<speech>`` de uma transcrição identifica quem fala
(``<speaker>``).

Não valida o ``<graphic>`` de ``<alternatives>`` de tabelas e fórmulas
(``alternatives_with_coded_version``) quando a versão codificada
(``CODED_VERSIONS``) está no mesmo ``<alternatives>``: ela já é acessível, e
``alternatives.py`` orienta a não usar ``<alt-text>``/``<long-desc>`` ali. Sem
a versão codificada, a imagem é validada como qualquer outra.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import get_attribute, node_text, root_of, start_tag, tag

DEFAULT_RULES = {
    "alt_text_exist_error_level": "WARNING",
    "alt_text_content_error_level": "CRITICAL",
    "alt_text_media_restriction_error_level": "ERROR",
    "alt_text_duplication_error_level": "WARNING",
    "long_desc_minimum_length_error_level": "ERROR",
    "long_desc_media_restriction_error_level": "ERROR",
    "long_desc_duplication_error_level": "WARNING",
    "long_desc_occurrence_error_level": "ERROR",
    "long_desc_null_incompatibility_error_level": "WARNING",
    "xref_transcript_error_level": "WARNING",
    "transcript_error_level": "WARNING",
    "content_type_error_level": "CRITICAL",
    "speaker_speech_error_level": "WARNING",
    "structure_error_level": "CRITICAL",
    "content_types": ["machine-generated"],
    "alt_text_max_length": 120,
    "described_media_types": ["video/mp4", "audio/mp3"],
    "transcript_media_types": ["audio", "video"],
    "alternatives_with_coded_version": ["table-wrap", "disp-formula", "inline-formula"],
}

MML_NS = "http://www.w3.org/1998/Math/MathML"

# versões codificadas aceitas em <alternatives>, por elemento pai
CODED_VERSIONS = {
    "table-wrap": ("table",),
    "disp-formula": (f"{{{MML_NS}}}math", "tex-math"),
    "inline-formula": (f"{{{MML_NS}}}math", "tex-math"),
}

DESCRIBED = ("graphic", "inline-graphic", "media", "inline-media")
IMAGES = ("graphic", "inline-graphic")
MEDIA = ("media", "inline-media")
DESCRIPTIONS = ("alt-text", "long-desc")

ALT_TEXT_EXAMPLE = "<alt-text>Bar chart of rainfall by month in 2020</alt-text>"
TRANSCRIPT_EXAMPLE = '<sec sec-type="transcript" id="TR1">'
XREF_EXAMPLE = '<xref ref-type="sec" rid="TR1"/>'


def _tags(names, last_sep=", "):
    names = [f"<{name}>" for name in names]
    return last_sep.join([", ".join(names[:-1]), names[-1]]) if len(names) > 1 else "".join(names)


def _length(node):
    return len(node_text(node) or "")


def _is_null(alt_text):
    return (node_text(alt_text) or "").lower() == "null"


def _mime(media):
    return f"{media.get('mimetype')}/{media.get('mime-subtype')}"


def is_coded_alternative(node, rules):
    """
    ``node`` é o ``<graphic>`` de ``<alternatives>`` de tabela ou fórmula, e a
    versão codificada (``<table>``, ``<mml:math>`` ou ``<tex-math>``, conforme
    o pai) está no mesmo ``<alternatives>``.
    """
    alternatives = node.getparent()
    if node.tag != "graphic" or alternatives is None or alternatives.tag != "alternatives":
        return False
    container = alternatives.getparent()
    if container is None or container.tag not in rules["alternatives_with_coded_version"]:
        return False
    coded = CODED_VERSIONS.get(container.tag, ())
    return any(child.tag in coded for child in alternatives)


# ---------------------------------------------------------------------------
# <alt-text> e <long-desc>
# ---------------------------------------------------------------------------


def validate_graphic_has_alt_text(graphic, rules):
    """``<graphic>`` e ``<inline-graphic>`` têm ``<alt-text>`` (ou ``<long-desc>``)."""
    return checks.required_element(
        graphic,
        "alt-text|long-desc",
        rules["alt_text_exist_error_level"],
        title="<alt-text>",
        sub_item="alt-text",
        expected="<alt-text>",
        problem=N_("{element} does not have <alt-text>, a short description of the image for people who cannot see it"),
        advice=N_("Add inside {element} a short description of the image (up to {max_length} characters). Example: {example}. If the image is only decorative, use <alt-text>null</alt-text>"),
        params={"max_length": rules["alt_text_max_length"], "example": ALT_TEXT_EXAMPLE},
    )


def _length_result(description, host, error_level, is_valid, expected, problem, advice, params):
    return result(
        description,
        title=f"<{description.tag}> length",
        item=host.tag,
        sub_item=description.tag,
        validation_type="format",
        is_valid=is_valid,
        error_level=error_level,
        expected=expected,
        obtained=f"{params['length']} characters",
        problem=problem,
        advice=advice,
        params=params,
    )


def validate_alt_text_length(alt_text, host, rules):
    """``<alt-text>`` não vazio e com até ``alt_text_max_length`` caracteres."""
    length = _length(alt_text)
    max_length = rules["alt_text_max_length"]
    if length:
        problem = N_("{element} has {length} characters, more than the {max_length} allowed")
        advice = N_("Shorten the text of {element} to up to {max_length} characters. If a longer description is needed, keep the short one in <alt-text> and put the detailed one in <long-desc>")
    else:
        problem = N_("{element} is empty")
        advice = N_("Write in {element} a short description of the image (up to {max_length} characters), or use <alt-text>null</alt-text> if the image is only decorative")
    return _length_result(
        alt_text,
        host,
        rules["alt_text_content_error_level"],
        0 < length <= max_length,
        f"up to {max_length} characters",
        problem,
        advice,
        {"length": length, "max_length": max_length},
    )


def validate_long_desc_length(long_desc, host, rules):
    """``<long-desc>`` com mais que ``alt_text_max_length`` caracteres."""
    length = _length(long_desc)
    max_length = rules["alt_text_max_length"]
    if length:
        problem = N_("{element} has only {length} characters, but <long-desc> is for descriptions longer than {max_length} characters")
        advice = N_("Put this short description in <alt-text>, or complete {element} with more details")
    else:
        problem = N_("{element} is empty")
        advice = N_("Write in {element} a detailed description (more than {max_length} characters), or remove it")
    return _length_result(
        long_desc,
        host,
        rules["long_desc_minimum_length_error_level"],
        length > max_length,
        f"more than {max_length} characters",
        problem,
        advice,
        {"length": length, "max_length": max_length},
    )


def validate_description_differs_from_label_and_caption(description, host, rules):
    """``<alt-text>``/``<long-desc>`` não repetem ``<label>`` nem o título da legenda."""
    text = node_text(description)
    if not text or (description.tag == "alt-text" and _is_null(description)):
        return
    container = host.getparent()
    if container is not None and container.tag == "alternatives":
        container = container.getparent()
    candidates = []
    for owner in (host, container):
        if owner is not None:
            candidates.extend(owner.findall("label") + owner.findall("caption/title"))
    for other in candidates:
        if node_text(other) == text:
            yield result(
                description,
                title=f"<{description.tag}> duplication",
                item=host.tag,
                sub_item=description.tag,
                validation_type="match",
                is_valid=False,
                error_level=rules[f"{description.tag.replace('-', '_')}_duplication_error_level"],
                expected="description different from <label> and <caption>",
                obtained=text,
                related=[other],
                problem=N_("The text of {element} is the same as {duplicated} (line {duplicated_line})"),
                advice=N_("{element} must not repeat {duplicated}: describe what the image or file shows, for people who cannot see or hear it"),
                params={"duplicated": tag(other), "duplicated_line": other.sourceline},
            )
            return


def validate_description_only_in_audio_or_video(description, host, rules):
    """Em ``<media>``/``<inline-media>``, descrição só em áudio e vídeo."""
    allowed = rules["described_media_types"]
    obtained = _mime(host)
    return result(
        description,
        title=f"<{description.tag}> restriction for media",
        item=host.tag,
        sub_item=description.tag,
        validation_type="value in list",
        is_valid=obtained in allowed,
        error_level=rules[f"{description.tag.replace('-', '_')}_media_restriction_error_level"],
        expected=", ".join(allowed),
        obtained=obtained,
        related=[host],
        problem=N_("{element} is used in {container}, but <alt-text> and <long-desc> are only used in audio and video files ({allowed})"),
        advice=N_("Remove {element} from {container}. To describe the file, use <label> and <caption>"),
        params={"container": start_tag(host), "allowed": ", ".join(allowed)},
    )


def validate_null_alt_text_has_no_long_desc(host, rules):
    """``<alt-text>null</alt-text>`` (decorativa) não combina com ``<long-desc>``."""
    alt_text = host.find("alt-text")
    long_desc = host.find("long-desc")
    if alt_text is None or long_desc is None:
        return None
    return result(
        alt_text,
        title="<long-desc> incompatibility with null alt-text",
        item=host.tag,
        sub_item="alt-text",
        validation_type="format",
        is_valid=not _is_null(alt_text),
        error_level=rules["long_desc_null_incompatibility_error_level"],
        expected="<alt-text> other than null when there is <long-desc>",
        obtained=node_text(alt_text),
        related=[long_desc],
        problem=N_("<alt-text>null</alt-text> indicates a decorative image, but {container} also has <long-desc> (line {long_desc_line}), which describes important content"),
        advice=N_("If the image is decorative, remove <long-desc>. Otherwise, replace null with a short description of the image, or remove <alt-text> and keep only <long-desc>"),
        params={"container": start_tag(host), "long_desc_line": long_desc.sourceline},
    )


def validate_alt_text_and_long_desc(host, rules):
    """Valida as descrições (``<alt-text>`` e ``<long-desc>``) de um elemento descrito.

    Aspectos: ``<graphic>``/``<inline-graphic>`` têm ``<alt-text>``; em
    ``<media>``, descrição só em áudio e vídeo; tamanho de ``<alt-text>`` e de
    ``<long-desc>``; ``@content-type`` permitido; descrição diferente de
    ``<label>`` e do título da legenda; no máximo um ``<long-desc>``;
    ``<alt-text>null</alt-text>`` sem ``<long-desc>``.
    """
    if host.tag in IMAGES:
        yield validate_graphic_has_alt_text(host, rules)
    for description in host.iterchildren(*DESCRIPTIONS):
        if host.tag in MEDIA:
            yield validate_description_only_in_audio_or_video(description, host, rules)
        if description.tag == "alt-text":
            yield validate_alt_text_length(description, host, rules)
        else:
            yield validate_long_desc_length(description, host, rules)
        response = checks.allowed_value(
            description,
            "content-type",
            rules["content_types"],
            rules["content_type_error_level"],
            required=False,
            item=host.tag,
        )
        if response:
            yield response
        yield from validate_description_differs_from_label_and_caption(description, host, rules)
    yield from checks.at_most_one(host, "long-desc", rules["long_desc_occurrence_error_level"])
    response = validate_null_alt_text_has_no_long_desc(host, rules)
    if response:
        yield response


def validate_description_is_inside_described_element(description, rules):
    """``<alt-text>``/``<long-desc>`` só nos elementos descritos."""
    parent = description.getparent()
    return result(
        description,
        title=f"<{description.tag}> location",
        item=description.tag,
        sub_item="location",
        validation_type="structure",
        is_valid=False,
        error_level=rules["structure_error_level"],
        expected=f"inside {_tags(DESCRIBED)}",
        obtained=f"inside <{parent.tag}>",
        related=[parent],
        problem=N_("{element} is inside {container}, but it is only allowed in {allowed}"),
        advice=N_("Move {element} into the {allowed_or} that it describes"),
        params={
            "container": start_tag(parent),
            "allowed": _tags(DESCRIBED),
            "allowed_or": _tags(DESCRIBED, " or "),
        },
    )


# ---------------------------------------------------------------------------
# transcrição
# ---------------------------------------------------------------------------


def transcripts_by_id(root):
    return {
        sec.get("id"): sec
        for sec in root.iter("sec")
        if sec.get("sec-type") == "transcript" and sec.get("id")
    }


def validate_media_has_transcript(media, transcripts, rules):
    """Áudio e vídeo têm transcrição, ligada por ``<xref ref-type="sec">``."""
    mimetype = media.get("mimetype")
    if mimetype not in rules["transcript_media_types"]:
        return
    xrefs = [
        xref
        for xref in media.iterfind(".//xref")
        if xref.get("ref-type") == "sec" and xref.get("rid")
    ]
    if not xrefs:
        yield result(
            media,
            title="Transcript validation",
            item=media.tag,
            sub_item="transcript",
            validation_type="exist",
            is_valid=False,
            error_level=rules["transcript_error_level"],
            expected=f'{XREF_EXAMPLE} to {TRANSCRIPT_EXAMPLE}',
            obtained=None,
            problem=N_("{element} is an audio or video file and is not linked to a transcript"),
            advice=N_("Add the transcript of the audio or video in a section {transcript} and link it inside {element} with {xref}"),
            params={"mimetype": mimetype, "transcript": TRANSCRIPT_EXAMPLE, "xref": XREF_EXAMPLE},
        )
        return
    for xref in xrefs:
        rid = xref.get("rid")
        transcript = transcripts.get(rid)
        yield result(
            xref,
            title="<xref> to transcript section",
            item=media.tag,
            sub_item="xref",
            validation_type="match",
            is_valid=transcript is not None,
            error_level=rules["xref_transcript_error_level"],
            expected=f'<sec sec-type="transcript" id="{rid}">',
            obtained=rid,
            related=[transcript],
            problem=N_('{element} refers to "{rid}", but there is no transcript section <sec sec-type="transcript"> with id="{rid}"'),
            advice=N_('Check that "{rid}" is the id of the transcript section: <sec sec-type="transcript" id="{rid}">'),
            params={"rid": rid},
        )


def validate_speech_has_speaker(speech, rules):
    """``<speech>`` da transcrição identifica quem fala (``<speaker>``)."""
    return checks.required_element(
        speech,
        "speaker",
        rules["speaker_speech_error_level"],
        example="<speaker>Name</speaker>",
        title="<speaker> and <speech> validation",
        item="sec",
        advice=N_("Identify who speaks by adding {example} at the beginning of {element}"),
    )


class XMLAccessibilityDataValidation:
    """Valida os dados de acessibilidade de todo o documento."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        rules = self.params
        root = root_of(self.xmltree)
        transcripts = transcripts_by_id(root)
        for host in root.iter(*DESCRIBED):
            if is_coded_alternative(host, rules):
                continue
            yield from validate_alt_text_and_long_desc(host, rules)
            if host.tag in MEDIA:
                yield from validate_media_has_transcript(host, transcripts, rules)
        for description in root.iter(*DESCRIPTIONS):
            if description.getparent().tag not in DESCRIBED:
                yield validate_description_is_inside_described_element(description, rules)
        for sec in root.iter("sec"):
            if sec.get("sec-type") == "transcript":
                for speech in sec.iter("speech"):
                    yield validate_speech_has_speaker(speech, rules)
