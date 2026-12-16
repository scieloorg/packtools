"""
Textos de ``guide`` das validações: por que cada regra importa e o que se
perde quando ela é descumprida, com as fontes (SPS, Critérios SciELO).

- O texto base (inglês) fica em ``validation_rules/<grupo>_rules.json``, na
  regra, ao lado de ``error_level``; as fontes, em ``sources`` da regra.
- O rótulo e a URL de cada fonte (``name`` e ``version``) ficam em
  ``validation_guide/sources.json``; ``sources`` devolve as fontes de uma
  regra, com a URL no idioma ativo, para a aplicação exibir o link.
- As traduções ficam no domínio próprio ``packtools_sps_guide``, em
  ``validation_guide/locale``, separado das mensagens (``packtools_sps``, em
  ``packtools/sps/locale``). ``msgctxt`` = ``<chave>.<regra>`` (ex.:
  ``permissions_rules.license_presence``).

O idioma é o mesmo das mensagens: ``packtools.sps.i18n.set_locale`` chama
``set_locale`` deste módulo.

Manutenção dos ``.po``: ver os alvos ``guide_*`` do ``Makefile``.
"""

import functools
import gettext
import json
from contextvars import ContextVar
from importlib.resources import files
from pathlib import Path

from packtools.sps.validation.xml_validator_rules import get_group_rules_source

DOMAIN = "packtools_sps_guide"
LOCALE_DIR = Path(__file__).resolve().parent / "locale"

_translation = ContextVar(
    "packtools_sps_guide_translation",
    default=gettext.NullTranslations(),
)
_lang = ContextVar("packtools_sps_guide_lang", default="en")


def set_locale(lang="en"):
    """Idioma dos textos de ``guide`` (inglês se não houver tradução)."""
    _lang.set(lang or "en")
    _translation.set(
        gettext.translation(
            DOMAIN, localedir=str(LOCALE_DIR), languages=[lang], fallback=True
        )
    )


@functools.lru_cache(maxsize=None)
def sources_catalog():
    """
    Catálogo das fontes (``sources.json``), por ``(name, version)``: cada
    fonte tem ``label`` (em inglês, traduzido no ``.po`` com ``msgctxt``
    ``source.<name>``) e ``url`` por idioma.
    """
    content = files(__package__).joinpath("sources.json").read_text(encoding="utf-8")
    return {(source["name"], source["version"]): source for source in json.loads(content)}


@functools.lru_cache(maxsize=None)
def _rule(group, rule, key):
    data = get_group_rules_source(group).get(key) or {}
    value = data.get(rule)
    return value if isinstance(value, dict) else {}


def _url(urls):
    """URL no idioma ativo (``pt_BR`` -> ``pt``); senão, em inglês; senão, a primeira."""
    urls = urls or {}
    lang = _lang.get().split("_")[0]
    return urls.get(lang) or urls.get("en") or next(iter(urls.values()), None)


def sources(group, rule, key=None):
    """
    Fontes da regra ``rule`` (ver ``guide``), no idioma ativo: lista de
    ``{"name", "version", "label", "reference", "url"}``. Lista vazia se a
    regra não tem fontes.

    >>> sources("permissions", "license_presence")[0]
    {'name': 'sps', 'version': '1.10', 'label': 'SciELO Publishing Schema',
     'reference': ['<permissions>'], 'url': 'https://docs.google.com/...'}
    """
    key = key or f"{group}_rules"
    translation = _translation.get()
    catalog = sources_catalog()
    items = []
    for source in _rule(group, rule, key).get("sources") or []:
        name, version = source["name"], source["version"]
        entry = catalog[(name, version)]
        items.append(
            {
                "name": name,
                "version": version,
                "label": translation.pgettext(f"source.{name}", entry["label"]),
                "reference": list(source.get("reference") or []),
                "url": _url(entry.get("url")),
            }
        )
    return items


def references(items):
    """
    Fontes (``sources``) em uma linha:
    ``SciELO Publishing Schema 1.10: <permissions>; Critérios SciELO Brasil
    2024-09: 2.3``.
    """
    parts = []
    for item in items:
        part = f"{item['label']} {item['version']}"
        reference = ", ".join(item["reference"])
        parts.append(f"{part}: {reference}" if reference else part)
    return "; ".join(parts)


def guide(group, rule, key=None):
    """
    Texto de ``guide`` da regra ``rule`` de ``validation_rules/<group>_rules.json``
    (chave ``key``, padrão ``<group>_rules``) no idioma ativo, seguido das
    fontes. ``None`` se a regra não tem texto.

    >>> guide("permissions", "license_presence")
    'The Creative Commons license in <license> is mandatory. [...]
    (SciELO Publishing Schema 1.10: <permissions>; SciELO Brazil Criteria
    2024-09: 2.3, 5.2.9.1, 5.2.10.1)'
    """
    key = key or f"{group}_rules"
    data = _rule(group, rule, key)
    text = data.get("guide")
    if not text:
        return None
    text = _translation.get().pgettext(f"{key}.{rule}", text)
    line = references(sources(group, rule, key))
    return f"{text} ({line})" if line else text
