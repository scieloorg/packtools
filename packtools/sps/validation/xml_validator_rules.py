import copy
import functools
import os
import json
from importlib.resources import files


def json_loads(content):
    try:
        return json.loads(content)
    except Exception as e:        
        return json.loads(fix_json(content))

def read_json(path):
    if path and os.path.isfile(path):
        with open(path, "r") as fp:
            data = json_loads(fp.read())
        return data
    return {}


def fix_json(content):
    content = content.strip()
    temp = " ".join(content.split())
    return temp.replace(", ]", "]").replace(", }", "}")


def flatten_rule_group(rules):
    """
    Regras de um grupo no formato lido pelos módulos de validação.

    Nos ``*_rules.json``, uma regra pode ser um objeto com ``error_level``,
    ``guide`` (texto que justifica a regra, ver
    ``packtools.sps.validation_guide.rendering``) e ``sources``::

        "license_presence": {"error_level": "CRITICAL", "guide": "...", "sources": [...]}

    Os módulos leem só o nível, na chave ``<regra>_error_level`` (ou
    ``legacy_key``, quando o nome antigo não segue esse padrão)::

        "license_presence_error_level": "CRITICAL"

    Chaves no formato antigo e os demais parâmetros ficam como estão.
    """
    if not isinstance(rules, dict):
        return rules
    flat = {}
    for name, value in rules.items():
        if isinstance(value, dict) and "error_level" in value:
            flat[value.get("legacy_key") or f"{name}_error_level"] = value["error_level"]
        else:
            flat[name] = value
    return flat


def flatten_rules(data):
    """
    Aplica ``flatten_rule_group`` a cada grupo de regras de ``data``
    (chaves ``<grupo>_rules``); as demais chaves (``journal_data``...) ficam
    como estão.
    """
    return {
        key: flatten_rule_group(value) if key.endswith("_rules") else value
        for key, value in (data or {}).items()
    }


def get_default_rules():
    params_path = "packtools.sps.validation_rules"
    rules = {}
    for entry in files(params_path).iterdir():
        filename = entry.name
        if filename.endswith(".json"):
            content = (
                files(params_path)
                .joinpath(filename)
                .read_text()
            )
            rules.update(flatten_rules(json_loads(content)))
    rules["journal_data"] = None
    return rules


def get_group_rules_source(group):
    """
    Conteúdo de ``validation_rules/<group>_rules.json`` como está no arquivo
    (regras com ``error_level``, ``guide`` e ``sources``). Para validar, use
    ``get_group_rules``/``group_rules``.
    """
    params_path = "packtools.sps.validation_rules"
    content = files(params_path).joinpath(f"{group}_rules.json").read_text()
    return json_loads(content) or {}


def get_group_rules(group):
    return flatten_rules(get_group_rules_source(group))


@functools.lru_cache(maxsize=None)
def _cached_group_rules(group):
    return get_group_rules(group)


def group_rules(group, key=None):
    """
    Regras do grupo, lidas de ``validation_rules/<group>_rules.json``, na
    chave ``key`` (padrão: ``<group>_rules``; ex.: ``formula_rules.json`` tem
    ``disp_formula_rules`` e ``inline_formula_rules``). Devolve uma cópia: quem
    a recebe pode alterá-la.
    """
    return copy.deepcopy(_cached_group_rules(group).get(key or f"{group}_rules") or {})


def unreported_error_levels(params=None):
    """
    Níveis cujos resultados ``xml_validator.get_validation_results`` não
    devolve: ``params["error_level_rules"]["unreported_error_levels"]``, se
    informado; senão, o de ``validation_rules/error_level_rules.json``.
    """
    rules = (params or {}).get("error_level_rules") or {}
    if "unreported_error_levels" not in rules:
        rules = group_rules("error_level")
    return frozenset(rules.get("unreported_error_levels") or [])
