"""
Verificações comuns às validações dos elementos.

Cada função recebe o(s) nó(s), verifica uma regra e retorna resultado(s) de
``result.result``, já com a descrição do problema e a orientação de correção.
Os módulos de cada elemento combinam estas funções e só implementam o que é
específico deles.

Todas aceitam, além dos argumentos próprios:

- ``title``, ``item``, ``sub_item``: identificação do resultado;
- ``problem``, ``advice``: modelos de mensagem (marcados com ``N_``) que
  substituem os padrões quando a regra pede uma explicação mais específica;
- ``params``: valores extras para esses modelos;
- ``related``: outros nós envolvidos;
- ``data``: dados informados no resultado.
"""

from lxml import etree

from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    NAMESPACES,
    get_attribute,
    node_text,
    start_tag,
)


def _result(node, defaults, overrides):
    options = dict(defaults)
    options.update({k: v for k, v in overrides.items() if v is not None})
    extra = options.pop("extra_params", {})
    options["params"] = {**extra, **(overrides.get("params") or {})}
    return result(node, **options)


def _tag_name(xpath):
    """Retorna ``<name>`` para mensagens, a partir de um xpath simples."""
    name = xpath.split("/")[-1].split("[")[0]
    return f"<{name}>"


def _get_value(node, attribute):
    if attribute:
        return get_attribute(node, attribute)
    return node_text(node)


def _is_empty(node):
    """O nó não tem texto (só espaços), filhos nem atributos."""
    if not isinstance(node, etree._Element):
        return not str(node).strip()
    return not (len(node) or node.attrib or node_text(node))


def _lines(nodes):
    return ", ".join(str(node.sourceline) for node in nodes)


# ---------------------------------------------------------------------------
# presença
# ---------------------------------------------------------------------------


def required_attribute(node, attribute, error_level, *, example=None, **overrides):
    """O atributo ``attribute`` é obrigatório em ``node``."""
    value = get_attribute(node, attribute)
    empty = value is not None and not value.strip()
    if empty:
        problem = N_("{element} has the attribute {attribute} with no value")
        advice = (
            N_("Fill in the value of {attribute} in {element}. Example: {example}")
            if example
            else N_("Fill in the value of {attribute} in {element}")
        )
    else:
        problem = N_("{element} does not have the attribute {attribute}")
        advice = (
            N_("Add the attribute {attribute} to {element}. Example: {example}")
            if example
            else N_("Add the attribute {attribute} to {element}")
        )
    return _result(
        node,
        {
            "title": f"@{attribute}",
            "item": node.tag,
            "sub_item": f"@{attribute}",
            "validation_type": "exist",
            "is_valid": bool(value) and not empty,
            "error_level": error_level,
            "expected": f"@{attribute}",
            "obtained": value,
            "problem": problem,
            "advice": advice,
            "extra_params": {"attribute": f"@{attribute}", "example": example},
        },
        overrides,
    )


def required_element(
    node, xpath, error_level, *, example=None, require_content=False, **overrides
):
    """
    ``node`` deve ter ``xpath`` (um filho ou descendente). Se faltar, o
    resultado aponta ``node``; se existir, o primeiro nó encontrado.

    Com ``require_content=True``, um nó vazio (sem texto, sem filhos e sem
    atributos, como ``<label/>`` ou ``<title> </title>``) não basta: se todos
    os encontrados estão vazios, o resultado aponta o primeiro e diz que está
    vazio. Use para elementos de texto, como ``<label>`` e ``<title>``.
    """
    found = node.xpath(xpath, namespaces=NAMESPACES)
    child = _tag_name(xpath)
    filled = [item for item in found if not (require_content and _is_empty(item))]
    if filled or not found:
        target = filled[0] if filled else node
        problem = N_("{element} does not have {child}")
        advice = N_("Add {example} inside {element}")
    else:
        target = found[0]
        problem = N_("{element} is empty")
        advice = N_("Write the content of {element}. Example: {example}")
    return _result(
        target,
        {
            "title": child,
            "item": node.tag,
            "sub_item": child.strip("<>"),
            "validation_type": "exist",
            "is_valid": bool(filled),
            "error_level": error_level,
            "expected": child,
            "obtained": start_tag(target) if found else None,
            "problem": problem,
            "advice": advice,
            "extra_params": {"child": child, "example": example or child},
        },
        overrides,
    )


# ---------------------------------------------------------------------------
# valor
# ---------------------------------------------------------------------------


def allowed_value(node, attribute, allowed, error_level, *, required=True, example=None, **overrides):
    """
    O valor do atributo ``attribute`` (ou o texto de ``node``, se
    ``attribute`` for ``None``) deve estar em ``allowed``.

    Sem valor: retorna o resultado de ``required_attribute`` se ``required``,
    senão ``None``.
    """
    value = _get_value(node, attribute)
    if not value:
        if not required:
            return None
        if attribute:
            return required_attribute(
                node, attribute, error_level, example=example, **overrides
            )
    allowed_text = ", ".join(allowed)
    advice = N_('Replace "{value}" with one of the allowed values: {allowed}')
    if attribute:
        problem = N_('In {element}, the value "{value}" of {attribute} is not allowed')
    elif value:
        problem = N_('The content "{value}" of {element} is not allowed')
    else:
        problem = N_("{element} is empty")
        advice = N_("Fill in {element} with one of the allowed values: {allowed}")
    return _result(
        node,
        {
            "title": f"@{attribute}" if attribute else node.tag,
            "item": node.tag,
            "sub_item": f"@{attribute}" if attribute else None,
            "validation_type": "value in list",
            "is_valid": value in allowed,
            "error_level": error_level,
            "expected": list(allowed),
            "obtained": value,
            "problem": problem,
            "advice": advice,
            "extra_params": {
                "attribute": f"@{attribute}" if attribute else None,
                "value": value,
                "allowed": allowed_text,
                "example": example,
            },
        },
        overrides,
    )


def valid_format(node, attribute, is_valid, error_level, *, expected_format, example=None, **overrides):
    """
    O valor do atributo ``attribute`` (ou o texto de ``node``) deve seguir
    ``expected_format``. ``is_valid`` é uma função que recebe o valor.
    Sem valor, retorna ``None``: a presença é verificada à parte.
    """
    value = _get_value(node, attribute)
    if not value:
        return None
    if attribute:
        problem = N_('In {element}, the value "{value}" of {attribute} does not follow the format {format}')
    else:
        problem = N_('The content "{value}" of {element} does not follow the format {format}')
    return _result(
        node,
        {
            "title": f"@{attribute}" if attribute else node.tag,
            "item": node.tag,
            "sub_item": f"@{attribute}" if attribute else None,
            "validation_type": "format",
            "is_valid": bool(is_valid(value)),
            "error_level": error_level,
            "expected": expected_format,
            "obtained": value,
            "problem": problem,
            "advice": (
                N_('Correct "{value}" following the format {format}. Example: {example}')
                if example
                else N_('Correct "{value}" following the format {format}')
            ),
            "extra_params": {
                "attribute": f"@{attribute}" if attribute else None,
                "value": value,
                "format": expected_format,
                "example": example,
            },
        },
        overrides,
    )


# ---------------------------------------------------------------------------
# unicidade, referências e quantidade
# ---------------------------------------------------------------------------


def unique(nodes, key, error_level, *, label, **overrides):
    """
    ``key(node)`` deve ser único entre ``nodes``. Retorna um resultado por nó
    repetido, apontando os demais como relacionados.
    """
    groups = {}
    for node in nodes:
        value = key(node)
        if value:
            groups.setdefault(value, []).append(node)
    for value, group in groups.items():
        if len(group) < 2:
            continue
        for node in group:
            others = [other for other in group if other is not node]
            yield _result(
                node,
                {
                    "title": f"unique {label}",
                    "item": node.tag,
                    "sub_item": label,
                    "validation_type": "uniqueness",
                    "is_valid": False,
                    "error_level": error_level,
                    "expected": f"unique {label}",
                    "obtained": value,
                    "related": others,
                    "problem": N_('{element} uses the {label} "{value}", which is also used in line(s) {lines}'),
                    "advice": N_('Each {label} must be used only once. Change "{value}" so that it is different in each element'),
                    "extra_params": {
                        "label": label,
                        "value": value,
                        "lines": _lines(others),
                    },
                },
                overrides,
            )


def reference_exists(node, rid, targets_by_id, error_level, **overrides):
    """
    ``rid`` (o valor de ``@rid`` de ``node``) deve ser o ``@id`` de algum
    elemento em ``targets_by_id``.
    """
    target = targets_by_id.get(rid)
    return _result(
        node,
        {
            "title": "@rid",
            "item": node.tag,
            "sub_item": "@rid",
            "validation_type": "match",
            "is_valid": target is not None,
            "error_level": error_level,
            "expected": f'element with id="{rid}"',
            "obtained": rid,
            "related": [target],
            "problem": N_('{element} refers to "{rid}", but there is no element with id="{rid}"'),
            "advice": N_('Check that "{rid}" is spelled exactly like the id of the referenced element. If that element is missing, add it with id="{rid}"'),
            "extra_params": {"rid": rid},
        },
        overrides,
    )


def at_most_one(container, xpath, error_level, **overrides):
    """
    ``container`` deve ter no máximo um ``xpath``. Retorna um resultado por
    ocorrência excedente, apontando a primeira como relacionada.
    """
    found = container.xpath(xpath, namespaces=NAMESPACES)
    child = _tag_name(xpath)
    for extra in found[1:]:
        yield _result(
            extra,
            {
                "title": f"{child} occurrence",
                "item": container.tag,
                "sub_item": child.strip("<>"),
                "validation_type": "occurrence",
                "is_valid": False,
                "error_level": error_level,
                "expected": f"at most one {child}",
                "obtained": len(found),
                "related": [found[0]],
                "problem": N_("{container} has {count} {child}, but only one is allowed"),
                "advice": N_("Keep only one {child} in {container} (lines {lines}): join the contents or remove the extra ones"),
                "extra_params": {
                    "container": start_tag(container),
                    "child": child,
                    "count": len(found),
                    "lines": _lines(found),
                },
            },
            overrides,
        )


def forbidden(container, xpath, error_level, **overrides):
    """
    ``xpath`` não pode ocorrer em ``container``. Retorna um resultado por
    ocorrência.
    """
    for node in container.xpath(xpath, namespaces=NAMESPACES):
        yield _result(
            node,
            {
                "title": f"forbidden {_tag_name(xpath)}",
                "item": container.tag,
                "sub_item": node.tag,
                "validation_type": "forbidden",
                "is_valid": False,
                "error_level": error_level,
                "expected": f"no {_tag_name(xpath)}",
                "obtained": start_tag(node),
                "problem": N_("{element} is not allowed in {container}"),
                "advice": N_("Remove {element} from {container}"),
                "extra_params": {"container": start_tag(container)},
            },
            overrides,
        )
