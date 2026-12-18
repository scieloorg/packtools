"""
Extrator do Babel para os textos de ``guide`` dos ``*_rules.json`` e os
rótulos das fontes de ``validation_guide/sources.json``.

Cada texto vira uma entrada do domínio ``packtools_sps_guide``
(``validation_guide/locale``):

- ``msgctxt``: ``<chave>.<regra>`` (ex.: ``permissions_rules.license_presence``),
  ou ``source.<nome>`` para os rótulos das fontes;
- ``msgid``: o texto em inglês;
- comentário ``#.`` com as fontes da regra, para quem traduz conferir no guia.

Registrado em ``validation_guide/babel.cfg``.
"""

import json

from packtools.sps.validation.xml_validator_rules import json_loads


def _lineno(lines, text):
    """Linha do JSON em que ``text`` aparece (o Babel exige um número)."""
    needle = json.dumps(text, ensure_ascii=False)[1:-1][:40]
    for number, line in enumerate(lines, start=1):
        if needle in line:
            return number
    return 0


def _sources_comment(sources):
    return "; ".join(
        f"{source['name']} {source['version']}: {', '.join(source.get('reference') or [])}"
        for source in sources or []
    )


def extract_guide(fileobj, keywords, comment_tags, options):
    content = fileobj.read().decode("utf-8")
    lines = content.splitlines()
    data = json_loads(content)

    if isinstance(data, list):
        # sources.json: lista de {"name", "version", "label", "url"}
        for source in data:
            label = source.get("label")
            if label:
                yield _lineno(lines, label), "pgettext", (f"source.{source['name']}", label), []
        return

    for key, rules in data.items():
        if not isinstance(rules, dict):
            continue
        for rule, value in rules.items():
            if not isinstance(value, dict) or not value.get("guide"):
                continue
            text = value["guide"]
            yield (
                _lineno(lines, text),
                "pgettext",
                (f"{key}.{rule}", text),
                [_sources_comment(value.get("sources"))],
            )
