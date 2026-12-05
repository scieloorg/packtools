"""
Validação de ``<ext-link>`` (SPS 1.10).

Cada ``<ext-link>`` do artigo e dos ``<sub-article>`` deve ter:

- ``@ext-link-type`` com um dos valores permitidos;
- ``@xlink:href`` com a URL completa, começando por http:// ou https://;
- texto que descreva o destino do link (acessibilidade). Se o texto é
  genérico ("clique aqui", "leia mais"...) ou é a própria URL, o
  ``@xlink:title`` deve descrever o destino.

Referência: https://docs.google.com/document/d/1GTv4Inc2LS_AXY-ToHT3HmO66UT0VAHWJNOIqzBNSgA/edit?tab=t.0#heading=h.n2z5yrri2aba
"""

import re

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import documents, get_attribute, node_text, own

GENERIC_PHRASES = [
    "leia mais",
    "clique aqui",
    "acesse",
    "acesse aqui",
    "veja mais",
    "saiba mais",
    "mais informações",
    "aqui",
    "click here",
    "read more",
    "see more",
    "learn more",
    "more info",
    "here",
    "link",
]

ALLOWED_EXT_LINK_TYPES = ["uri", "doi", "pmid", "pmcid", "clinical-trial"]

DEFAULT_RULES = {
    "ext_link_type_error_level": "CRITICAL",
    "ext_link_type_value_error_level": "ERROR",
    "xlink_href_error_level": "CRITICAL",
    "xlink_href_format_error_level": "ERROR",
    "descriptive_text_error_level": "WARNING",
    "xlink_title_error_level": "WARNING",
    "allowed_ext_link_types": ALLOWED_EXT_LINK_TYPES,
    "generic_phrases": GENERIC_PHRASES,
}

URL_EXAMPLE = "https://www.scielo.br/"


def _normalize(text):
    """Minúsculas, espaços simples e sem pontuação nas pontas."""
    return re.sub(r"^\W+|\W+$", "", " ".join(text.lower().split()))


def is_generic(text, phrases):
    """
    O texto inteiro é uma frase genérica (comparação exata, sem considerar
    maiúsculas e pontuação nas pontas): "Clique aqui." é genérico; "Acesse o
    portal SciELO" não é.
    """
    normalized = _normalize(text)
    return any(normalized == _normalize(phrase) for phrase in phrases)


def validate_ext_link_has_ext_link_type(ext_link, rules):
    """``<ext-link>`` tem ``@ext-link-type``."""
    return checks.required_attribute(
        ext_link,
        "ext-link-type",
        rules["ext_link_type_error_level"],
        example='<ext-link ext-link-type="uri">',
    )


def validate_ext_link_type_is_allowed(ext_link, rules):
    """``@ext-link-type`` tem um dos valores permitidos."""
    return checks.allowed_value(
        ext_link,
        "ext-link-type",
        rules["allowed_ext_link_types"],
        rules["ext_link_type_value_error_level"],
    )


def validate_ext_link_has_xlink_href(ext_link, rules):
    """``<ext-link>`` tem ``@xlink:href``."""
    return checks.required_attribute(
        ext_link,
        "xlink:href",
        rules["xlink_href_error_level"],
        example=f'<ext-link xlink:href="{URL_EXAMPLE}">',
    )


def validate_ext_link_xlink_href_format(ext_link, rules):
    """``@xlink:href`` é uma URL completa, começando por http:// ou https://."""
    return checks.valid_format(
        ext_link,
        "xlink:href",
        lambda value: re.match(r"^https?://", value, re.IGNORECASE),
        rules["xlink_href_format_error_level"],
        expected_format="URL starting with http:// or https://",
        example=URL_EXAMPLE,
        title="@xlink:href URL format",
        problem=N_('In {element}, the URL "{value}" does not start with http:// or https://'),
        advice=N_("Write the complete URL in {attribute}, starting with http:// or https://. Example: {example}"),
    )


def validate_ext_link_text_is_descriptive(ext_link, rules):
    """
    O texto de ``<ext-link>`` descreve o destino do link: se o texto é
    genérico ou é a própria URL, ``@xlink:title`` deve descrever o destino.
    """
    text = node_text(ext_link)
    if not text:
        return None
    href = (get_attribute(ext_link, "xlink:href") or "").strip()
    title = get_attribute(ext_link, "xlink:title")
    params = {"text": text, "href": href or URL_EXAMPLE}
    if is_generic(text, rules["generic_phrases"]):
        return result(
            ext_link,
            title="descriptive link text",
            item="ext-link",
            sub_item="text()",
            validation_type="value",
            is_valid=bool(title),
            error_level=rules["descriptive_text_error_level"],
            expected="descriptive text or @xlink:title",
            obtained=title or text,
            problem=N_('The text "{text}" of {element} is generic and does not say where the link leads'),
            advice=N_('Replace "{text}" with a text that describes the destination of the link, or describe it in @xlink:title. Example: <ext-link ext-link-type="uri" xlink:href="{href}" xlink:title="SciELO Brazil website">{text}</ext-link>'),
            params=params,
        )
    if href and text == href:
        return result(
            ext_link,
            title="@xlink:title for URL text",
            item="ext-link",
            sub_item="@xlink:title",
            validation_type="exist",
            is_valid=bool(title),
            error_level=rules["xlink_title_error_level"],
            expected="@xlink:title",
            obtained=title,
            problem=N_("The text of {element} is the URL itself, which does not say where the link leads"),
            advice=N_('Add @xlink:title describing the destination of the link. Example: <ext-link ext-link-type="uri" xlink:href="{href}" xlink:title="SciELO Brazil website">{href}</ext-link>'),
            params=params,
        )
    return None


def validate_ext_link(ext_link, rules):
    """
    Valida um ``<ext-link>``: ``@ext-link-type`` presente e permitido,
    ``@xlink:href`` presente e com formato de URL, texto descritivo.
    """
    if ext_link.get("ext-link-type"):
        yield validate_ext_link_type_is_allowed(ext_link, rules)
    else:
        yield validate_ext_link_has_ext_link_type(ext_link, rules)
    if get_attribute(ext_link, "xlink:href"):
        yield validate_ext_link_xlink_href_format(ext_link, rules)
    else:
        yield validate_ext_link_has_xlink_href(ext_link, rules)
    response = validate_ext_link_text_is_descriptive(ext_link, rules)
    if response:
        yield response


class ExtLinkValidation:
    """Valida os ``<ext-link>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        for doc in documents(self.xmltree):
            for ext_link in own(doc, ".//ext-link"):
                yield from validate_ext_link(ext_link, self.params)
