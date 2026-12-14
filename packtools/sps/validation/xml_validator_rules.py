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
            rules.update(json_loads(content) or {})
    rules["journal_data"] = None
    return rules


def get_group_rules(group):
    params_path = "packtools.sps.validation_rules"
    content = files(params_path).joinpath(f"{group}_rules.json").read_text()
    return json_loads(content)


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
