"""
Resultado de uma validação.

Todo resultado tem as chaves:

- ``title``, ``item``, ``sub_item``, ``validation_type``: identificam a
  verificação;
- ``response``: ``OK`` ou o nível do problema (``CRITICAL``, ``ERROR``,
  ``WARNING``, ``INFO``);
- ``error_level``: o nível configurado para a validação, mesmo quando
  ``response`` é ``OK``. É por ele que ``xml_validator.get_validation_results``
  deixa de fora os níveis não reportados (``unreported_error_levels``, por
  exemplo ``IGNORED``);
- ``parent``, ``parent_id``, ``parent_article_type``, ``parent_lang``: o
  documento (``<article>``, ``<sub-article>``, ``<response>``) a que o nó
  pertence;
- ``xpath``, ``line``, ``xml``: o nó com problema (``xml`` é a marca de
  abertura) e ``related``: os nós relacionados;
- ``expected_value``, ``got_value``: o valor esperado e o encontrado;
- ``message``: o problema, começando pela linha do XML, e ``advice``: como
  corrigir (``None`` nos resultados ``OK``). Já vêm formatados no idioma
  ativo (``packtools.sps.i18n.set_locale``; inglês se nenhum foi escolhido);
- ``guide``: por que a regra importa e o que se perde quando ela é
  descumprida, com as fontes (SPS, Critérios SciELO), no idioma ativo.
  ``None`` nos resultados ``OK`` e nas regras ainda sem texto (ver
  ``packtools.sps.validation_guide.rendering``).
"""

from packtools.sps import i18n
from packtools.sps.validation_guide import rendering as validation_guide
from packtools.sps.validation.utils import _normalize_message_value
from packtools.sps.validation.xml_node import context, location


def N_(message):
    """
    Marca ``message`` para extração pelo Babel sem traduzir; a tradução é
    feita por ``result``.
    """
    return message


LINE = N_("Line {line}:")
OK = N_("Got {obtained}, expected {expected}")


def _display(value):
    """Valor legível para a mensagem: listas viram ``a, b, c``."""
    if isinstance(value, (list, tuple, set)):
        return ", ".join(str(item) for item in value)
    return str(value)


def _format(template, params):
    try:
        return template.format(**params)
    except (KeyError, IndexError, ValueError):
        return template


def _text(template, params, prefix=None):
    """Texto no idioma ativo, formatado com ``params``."""
    text = f"{i18n._(prefix)} {i18n._(template)}" if prefix else i18n._(template)
    return _format(text, params)


def add_subject(response, subject, params):
    """
    Acrescenta a ``response["message"]``, logo depois de ``Line {line}:``, o
    modelo ``subject`` (marcado com ``N_``) formatado com ``params`` no
    idioma ativo. Identifica, por exemplo, a referência a que pertence o nó
    com problema. Retorna ``response``.
    """
    message = response.get("message")
    if not message:
        return response
    line = _text(LINE, {"line": response.get("line")})
    subject = _text(subject, _normalize_message_value(params))
    if message.startswith(line):
        response["message"] = f"{line} {subject}{message[len(line):]}"
    else:
        response["message"] = f"{subject} {message}"
    return response


def result(
    node,
    *,
    title,
    item,
    validation_type,
    is_valid,
    error_level,
    problem,
    advice,
    params=None,
    sub_item=None,
    expected=None,
    obtained=None,
    related=None,
    rule=None,
):
    """
    Monta o resultado da validação de ``node``.

    Parameters
    ----------
    node : lxml.etree._Element
        O nó com problema (ou, se algo falta, o elemento onde deveria estar).
    problem, advice : str
        Modelos em inglês (marcados com ``N_``) da descrição do problema e da
        orientação de correção. Podem usar ``{line}``, ``{element}`` (marca
        de abertura de ``node``) e as chaves de ``params``.
    related : list of lxml.etree._Element
        Outros nós envolvidos no problema (o ``@id`` repetido, o destino de
        um ``<xref>``, o original de uma tradução...).
    rule : tuple
        A regra do nível usado, para o texto de ``guide``:
        ``(grupo, regra)`` ou ``(grupo, regra, chave)``, como em
        ``validation_guide.rendering.guide`` (ex.: ``("permissions", "license_presence")``
        para ``permissions_rules.license_presence`` de
        ``permissions_rules.json``).
    """
    where = location(node)
    params = {
        "line": where["line"],
        "element": where["xml"],
        **(params or {}),
    }
    params = _normalize_message_value(params)

    if is_valid:
        message = _text(
            OK,
            {
                "line": where["line"],
                "obtained": _normalize_message_value(_display(obtained)),
                "expected": _normalize_message_value(_display(expected)),
            },
            LINE,
        )
        advice_text = None
    else:
        message = _text(problem, params, LINE)
        advice_text = _text(advice, params)
    guide = None if is_valid or not rule else validation_guide.guide(*rule)

    return {
        "title": title,
        **context(node),
        "item": item,
        "sub_item": sub_item,
        "validation_type": validation_type,
        "response": "OK" if is_valid else error_level,
        "error_level": error_level,
        "expected_value": expected,
        "got_value": obtained,
        "message": message,
        "advice": advice_text,
        "guide": guide,
        **where,
        "related": [location(other) for other in related or [] if other is not None],
    }
