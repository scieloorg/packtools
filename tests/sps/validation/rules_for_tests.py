"""
Regras dos testes, lidas dos arquivos ``validation_rules/*_rules.json``.

Os testes não fixam níveis (``"CRITICAL"``, ``"ERROR"``...): o nível esperado
vem das mesmas regras passadas à validação, por exemplo
``RULES["id_error_level"]``. Assim, mudar a criticidade no JSON não exige
mudar os testes.

Os níveis não reportados (``unreported_error_levels``, por exemplo ``IGNORED``)
são devolvidos pelas classes como qualquer outro; só
``xml_validator.get_validation_results`` os deixa de fora
(``test_xml_validator``).
"""

from packtools.sps.validation.xml_validator_rules import get_default_rules, group_rules


def rules(group, key=None, **overrides):
    """
    Regras de ``<group>_rules.json`` (chave ``key``, padrão ``<group>_rules``)
    para os testes, com ``overrides``.
    """
    data = group_rules(group, key)
    data.update(overrides)
    return data


def all_rules(**overrides):
    """Como ``get_default_rules()`` (todos os grupos), para os testes."""
    data = get_default_rules()
    data.update(overrides)
    return data


def permissions_rules(**overrides):
    """
    Regras de ``<permissions>`` como ``xml_validations.validate_permissions``
    as monta: ``permissions_rules.json`` mais os níveis do código da licença,
    que vêm de ``license_rules.json``.
    """
    license_rules = rules("license")
    data = {
        **rules("permissions"),
        "license_code_error_level": license_rules["error_level"],
        "unchecked_license_code_error_level": license_rules["unchecked_code_error_level"],
        "journal_license_code": None,
    }
    data.update(overrides)
    return data
