"""
Verificações comuns aos recursos visuais (``<graphic>``, ``<inline-graphic>``,
``<media>``, ``<inline-media>``): o arquivo indicado em ``@xlink:href``.

A acessibilidade (``<alt-text>``, ``<long-desc>``, transcrição) é validada em
``accessibility_data.py``.
"""

import os

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_
from packtools.sps.validation.xml_node import get_attribute


def extension(href):
    """Extensão de ``href``, sem o ponto e em minúsculas."""
    return os.path.splitext(href or "")[1][1:].lower()


def validate_xlink_href_file_extension(node, rules, *, example):
    """
    ``@xlink:href`` é obrigatório e o arquivo deve ter uma das extensões de
    ``rules["valid_extension"]`` (sem diferenciar maiúsculas).
    """
    error_level = rules["xlink_href_error_level"]
    href = get_attribute(node, "xlink:href")
    if not href:
        return checks.required_attribute(node, "xlink:href", error_level, example=example)

    allowed = rules["valid_extension"]
    return checks.valid_format(
        node,
        "xlink:href",
        lambda value: extension(value) in allowed,
        error_level,
        expected_format=", ".join(allowed),
        title="@xlink:href",
        problem=N_('In {element}, the file "{value}" does not have an accepted extension'),
        advice=N_("Use a file with one of the accepted extensions ({format}) and write its name with the extension in {attribute}. Example: {example}"),
        params={"example": example},
    )
