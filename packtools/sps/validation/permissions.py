"""
Validação de ``<permissions>`` e ``<license>`` (SPS 1.10).

Este módulo é o dono de tudo o que diz respeito à licença do documento:
presença e unicidade de ``<permissions>``, atributos e texto de
``<license>``, endereço Creative Commons, coerência entre ``@xml:lang`` e o
idioma do endereço, código da licença comparado ao do periódico e
``<copyright-year>``. (Substitui ``article_license.py``, que repetia parte
destas verificações.)

``<permissions>`` é obrigatório em ``<article-meta>``; em ``<front-stub>``
(``<sub-article>``, ``<response>``) é opcional, mas, se existir, é validado
como o do artigo.
"""

import re

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    documents,
    get_attribute,
    metadata,
    node_text,
    start_tag,
)

DEFAULT_RULES = {
    "permissions_presence_error_level": "CRITICAL",
    "permissions_uniqueness_error_level": "ERROR",
    "license_presence_error_level": "CRITICAL",
    "license_type_error_level": "CRITICAL",
    "xlink_href_presence_error_level": "CRITICAL",
    "xml_lang_presence_error_level": "CRITICAL",
    "license_p_presence_error_level": "CRITICAL",
    "license_url_error_level": "ERROR",
    "lang_link_consistency_error_level": "ERROR",
    "copyright_structure_error_level": "WARNING",
    "license_code_error_level": "CRITICAL",
    "unchecked_license_code_error_level": "WARNING",
    "expected_license_type": "open-access",
    # {code} é o código da licença lido do próprio endereço; o código é
    # comparado ao do periódico à parte (journal_license_code)
    "valid_license_url_patterns": [
        "https://creativecommons.org/licenses/{code}/4.0/",
        "http://creativecommons.org/licenses/{code}/4.0/",
    ],
    "lang_to_deed": {"pt": "deed.pt", "en": "deed.en", "es": "deed.es"},
    # código da licença do periódico (ex.: "by"); None: não informado
    "journal_license_code": None,
}

CC_URL = re.compile(
    r"^https?://(?:www\.)?creativecommons\.org/licenses/([^/]+)(?:/|$)", re.IGNORECASE
)
LICENSE_EXAMPLE = (
    '<license license-type="open-access" '
    'xlink:href="https://creativecommons.org/licenses/by/4.0/" xml:lang="en">'
)


def license_code(href):
    """
    Retorna o código Creative Commons do endereço, sem a versão
    (``.../licenses/by-nc/4.0/`` -> ``by-nc``), ou ``None``.
    """
    match = CC_URL.match(href or "")
    if not match:
        return None
    return re.sub(r"-?\d+\.?\d*$", "", match.group(1)).lower() or None


def license_url_example(rules, code):
    return rules["valid_license_url_patterns"][0].format(code=code or "by")


# ---------------------------------------------------------------------------
# <license>
# ---------------------------------------------------------------------------


def validate_license_url_is_allowed(license, rules):
    """O endereço deve ser o de uma licença Creative Commons aceita."""
    href = get_attribute(license, "xlink:href")
    if not href:
        return None
    code = license_code(href)
    patterns = [p.format(code=code or "by") for p in rules["valid_license_url_patterns"]]
    is_valid = bool(code) and any(
        href.startswith(pattern) or href == pattern.rstrip("/") for pattern in patterns
    )
    return result(
        license,
        title="license URL",
        item="license",
        sub_item="@xlink:href",
        validation_type="format",
        is_valid=is_valid,
        error_level=rules["license_url_error_level"],
        rule=("permissions", "license_url"),
        expected=", ".join(patterns),
        obtained=href,
        problem=N_('The address "{url}" of {element} is not the address of an accepted Creative Commons license'),
        advice=N_("Replace it with the address of the license adopted by the journal. Example: {example}"),
        params={
            "url": href,
            "example": license_url_example(rules, rules["journal_license_code"] or code),
        },
    )


def validate_license_lang_consistent_with_url(license, rules):
    """
    Se o endereço aponta o texto da licença em um idioma (``deed.pt``), deve
    ser o idioma de ``@xml:lang``. Sem sufixo de idioma, vale qualquer um.
    """
    lang = get_attribute(license, "xml:lang")
    href = get_attribute(license, "xlink:href")
    deeds = rules["lang_to_deed"]
    expected_deed = deeds.get(lang)
    if not href or not expected_deed:
        return None
    path = href.rstrip("/")
    if not any(path.endswith(deed) for deed in deeds.values()):
        return None
    return result(
        license,
        title="license language and URL",
        item="license",
        sub_item="@xml:lang and @xlink:href",
        validation_type="match",
        is_valid=path.endswith(expected_deed),
        error_level=rules["lang_link_consistency_error_level"],
        rule=("permissions", "lang_link_consistency"),
        expected=expected_deed,
        obtained=href,
        problem=N_('{element} is in the language "{lang}", but its address "{url}" points to the license text in another language'),
        advice=N_('Use the address ending with "{deed}" (example: {example}) or remove the language suffix from the address'),
        params={
            "lang": lang,
            "url": href,
            "deed": expected_deed,
            "example": license_url_example(rules, license_code(href)) + expected_deed,
        },
    )


def validate_license_code_matches_journal(license, rules):
    """
    O código da licença (``by``, ``by-nc``...) deve ser o do periódico.
    Só se aplica quando o código do periódico é informado e o endereço é
    Creative Commons (endereço inválido é informado por
    ``validate_license_url_is_allowed``).
    """
    expected = rules["journal_license_code"]
    href = get_attribute(license, "xlink:href")
    code = license_code(href)
    if not expected or not code:
        return None
    return result(
        license,
        title="license code",
        item="license",
        sub_item="@xlink:href",
        validation_type="match",
        is_valid=code == expected.lower(),
        error_level=rules["license_code_error_level"],
        rule=("license", "code"),
        expected=expected,
        obtained=code,
        problem=N_('The address "{url}" of {element} indicates the license "{code}", but the journal license is "{expected}"'),
        advice=N_('Check which license applies to the document. If it is the journal license, replace the address with {example}'),
        params={
            "url": href,
            "code": code,
            "expected": expected,
            "example": license_url_example(rules, expected),
        },
    )


def validate_license_type_is_allowed(license, rules):
    """``@license-type`` deve existir e ter o valor esperado (``open-access``)."""
    if license.get("license-type"):
        return checks.allowed_value(
            license,
            "license-type",
            [rules["expected_license_type"]],
            rules["license_type_error_level"],
            rule=("permissions", "license_type"),
        )
    return checks.required_attribute(
        license,
        "license-type",
        rules["license_type_error_level"],
        example=f'<license license-type="{rules["expected_license_type"]}">',
        rule=("permissions", "license_type"),
    )


def validate_license_has_xlink_href(license, rules):
    """``<license>`` deve ter ``@xlink:href``."""
    return checks.required_attribute(
        license,
        "xlink:href",
        rules["xlink_href_presence_error_level"],
        example=LICENSE_EXAMPLE,
        rule=("permissions", "xlink_href_presence"),
    )


def validate_license_has_xml_lang(license, rules):
    """``<license>`` deve ter ``@xml:lang``."""
    return checks.required_attribute(
        license,
        "xml:lang",
        rules["xml_lang_presence_error_level"],
        example=LICENSE_EXAMPLE,
        rule=("permissions", "xml_lang_presence"),
    )


def validate_license_has_license_p(license, rules):
    """``<license>`` deve ter ``<license-p>``."""
    return checks.required_element(
        license,
        "license-p",
        rules["license_p_presence_error_level"],
        example="<license-p>This is an article published in open access under a Creative Commons license.</license-p>",
        rule=("permissions", "license_p_presence"),
    )


def validate_license(license, rules):
    """
    Valida um ``<license>``: ``@license-type``, presença de ``@xlink:href``,
    ``@xml:lang`` e ``<license-p>``, endereço Creative Commons, coerência
    entre idioma e endereço e código da licença comparado ao do periódico.
    """
    yield validate_license_type_is_allowed(license, rules)
    yield validate_license_has_xlink_href(license, rules)
    yield validate_license_has_xml_lang(license, rules)
    yield validate_license_has_license_p(license, rules)
    yield validate_license_url_is_allowed(license, rules)
    yield validate_license_lang_consistent_with_url(license, rules)
    yield validate_license_code_matches_journal(license, rules)


# ---------------------------------------------------------------------------
# <permissions>
# ---------------------------------------------------------------------------


def validate_permissions_has_copyright_year(permissions, rules):
    """Se ``<copyright-statement>`` cita um ano, ``<copyright-year>`` deve existir."""
    statement = permissions.find("copyright-statement")
    if statement is None or permissions.find("copyright-year") is not None:
        return None
    year = re.search(r"\b(\d{4})\b", node_text(statement) or "")
    if not year:
        return None
    return result(
        statement,
        title="copyright year",
        item="permissions",
        sub_item="copyright-year",
        validation_type="exist",
        is_valid=False,
        error_level=rules["copyright_structure_error_level"],
        rule=("permissions", "copyright_structure"),
        expected="<copyright-year>",
        obtained=None,
        problem=N_("{element} mentions the year {year}, but {container} does not have <copyright-year>"),
        advice=N_("Add <copyright-year>{year}</copyright-year> inside {container}"),
        params={"year": year.group(1), "container": start_tag(permissions)},
        related=[permissions],
    )


def validate_permissions_has_license(permissions, rules):
    """``<permissions>`` deve ter ``<license>``."""
    return checks.required_element(
        permissions,
        "license",
        rules["license_presence_error_level"],
        example=f"{LICENSE_EXAMPLE}<license-p>...</license-p></license>",
        rule=("permissions", "license_presence"),
    )


def validate_permissions(permissions, rules):
    """
    Valida um ``<permissions>``: presença de ``<license>``,
    ``<copyright-year>`` quando ``<copyright-statement>`` cita um ano, e
    cada ``<license>``.
    """
    yield validate_permissions_has_license(permissions, rules)
    yield validate_permissions_has_copyright_year(permissions, rules)
    for license in permissions.findall("license"):
        yield from validate_license(license, rules)


def validate_article_meta_has_permissions(meta, rules):
    """
    ``<permissions>`` é obrigatório em ``<article-meta>`` (em
    ``<front-stub>`` é opcional: não gera resultado).
    """
    if meta.tag != "article-meta":
        return None
    return checks.required_element(
        meta,
        "permissions",
        rules["permissions_presence_error_level"],
        example=f"<permissions>{LICENSE_EXAMPLE}...</license></permissions>",
        rule=("permissions", "permissions_presence"),
    )


def validate_permissions_occurs_at_most_once(meta, rules):
    """
    ``<permissions>`` ocorre no máximo uma vez em ``meta``
    (``<article-meta>`` ou ``<front-stub>``).
    """
    found = meta.findall("permissions")
    if len(found) == 1:
        yield result(
            found[0],
            title="<permissions> occurrence",
            item=meta.tag,
            sub_item="permissions",
            validation_type="occurrence",
            is_valid=True,
            error_level=rules["permissions_uniqueness_error_level"],
            rule=("permissions", "permissions_uniqueness"),
            expected="at most one <permissions>",
            obtained=1,
            problem="",
            advice="",
        )
    yield from checks.at_most_one(
        meta,
        "permissions",
        rules["permissions_uniqueness_error_level"],
        rule=("permissions", "permissions_uniqueness"),
    )


def licenses(xmltree):
    """Retorna os ``<license>`` do artigo e de cada ``<sub-article>``/``<response>``."""
    for doc in documents(xmltree):
        meta = metadata(doc)
        if meta is not None:
            yield from meta.findall("permissions/license")


def validate_license_code_is_checked_against_journal(xmltree, rules):
    """
    Sem o código de licença do periódico, avisa que o código não foi
    conferido: um aviso por código encontrado, apontando o primeiro
    ``<license>`` com ele (os demais em ``related``).
    """
    if rules["journal_license_code"]:
        return
    by_code = {}
    for node in licenses(xmltree):
        code = license_code(get_attribute(node, "xlink:href"))
        if code:
            by_code.setdefault(code, []).append(node)
    for code, nodes in by_code.items():
        yield result(
            nodes[0],
            title="license code",
            item="license",
            sub_item="@xlink:href",
            validation_type="match",
            is_valid=False,
            error_level=rules["unchecked_license_code_error_level"],
            rule=("license", "unchecked_code"),
            expected="journal license code",
            obtained=code,
            problem=N_('{element} indicates the license "{code}", which was not compared with the journal license because the journal license code was not provided'),
            advice=N_('Check that "{code}" is the license adopted by the journal'),
            params={"code": code},
            related=nodes[1:],
        )


class PermissionsValidation:
    """
    Valida ``<permissions>`` e ``<license>`` do artigo e de cada
    ``<sub-article>``/``<response>``.

    ``params``: regras (ver ``DEFAULT_RULES``), inclusive
    ``journal_license_code``, o código da licença do periódico.
    """

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        for doc in documents(self.xmltree):
            meta = metadata(doc)
            if meta is None:
                continue
            responses = [validate_article_meta_has_permissions(meta, self.params)]
            responses.extend(validate_permissions_occurs_at_most_once(meta, self.params))
            for permissions in meta.findall("permissions"):
                responses.extend(validate_permissions(permissions, self.params))
            yield from (response for response in responses if response)
        yield from validate_license_code_is_checked_against_journal(self.xmltree, self.params)
