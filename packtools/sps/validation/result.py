"""
Resultado de uma validação.

Todo resultado aponta o nó com problema (``xpath``, ``line``, ``xml``) e os
nós relacionados (``related``), e traz duas mensagens para o usuário:

- ``message`` / ``msg_text`` + ``msg_params``: o problema, começando pela
  linha do XML onde ele está;
- ``advice`` / ``adv_text`` + ``adv_params``: como corrigir.

``message`` e ``advice`` vêm em inglês e já formatados; ``msg_text`` e
``adv_text`` são os modelos traduzidos para o idioma ativo
(``packtools.sps.i18n.set_locale``), a serem formatados com ``msg_params`` e
``adv_params``.

As demais chaves são as mesmas que os resultados sempre tiveram.
"""

from packtools.sps import i18n
from packtools.sps.validation.utils import _normalize_message_value
from packtools.sps.validation.xml_node import context, location, start_tag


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


def _translate(template, params, prefix=None):
    """Retorna o texto em inglês e o modelo traduzido."""
    text = f"{prefix} {template}" if prefix else template
    translated = (
        f"{i18n._(prefix)} {i18n._(template)}" if prefix else i18n._(template)
    )
    return _format(text, params), translated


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
    data=None,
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
    """
    where = location(node)
    params = {
        "line": where["line"],
        "element": where["xml"],
        **(params or {}),
    }
    params = _normalize_message_value(params)

    if is_valid:
        message_params = {
            "line": where["line"],
            "obtained": _normalize_message_value(_display(obtained)),
            "expected": _normalize_message_value(_display(expected)),
        }
        message, msg_text = _translate(OK, message_params, LINE)
        advice_text = adv_text = adv_params = None
    else:
        message_params = params
        message, msg_text = _translate(problem, params, LINE)
        advice_text, adv_text = _translate(advice, params)
        adv_params = params

    response = {
        "title": title,
        **context(node),
        "item": item,
        "sub_item": sub_item,
        "validation_type": validation_type,
        "response": "OK" if is_valid else error_level,
        "expected_value": expected,
        "got_value": obtained,
        "message": message,
        "msg_text": msg_text,
        "msg_params": message_params,
        "advice": advice_text,
        "adv_text": adv_text,
        "adv_params": adv_params,
        "data": data if data is not None else {"xml": start_tag(node)},
        **where,
        "related": [location(other) for other in related or [] if other is not None],
    }
    return response
