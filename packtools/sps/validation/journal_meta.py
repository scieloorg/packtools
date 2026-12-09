"""
Validação de ``<journal-meta>`` (SPS 1.10).

``<journal-meta>`` só existe no ``<front>`` do ``<article>``; os
``<sub-article>`` não o repetem. Verifica:

- ``<journal-meta>`` presente e único em ``<front>``;
- presença de ``<journal-id journal-id-type="publisher-id">``,
  ``<journal-title>``, ``<abbrev-journal-title abbrev-type="publisher">``,
  ``<issn>`` e ``<publisher-name>``;
- valores permitidos de ``@journal-id-type`` e de ``@pub-type`` de
  ``<issn>``, ``@pub-type`` não repetido e formato do ISSN;
- se os dados do periódico (``journal_data``) forem informados, que o título,
  o título abreviado, o acrônimo (``publisher-id``), os ISSN (``epub`` e
  ``ppub``), as editoras e o título NLM do XML sejam os registrados.

Os dados do periódico são fornecidos pela aplicação. Cada comparação só é
feita quando ``journal_data`` tem o dado correspondente; sem ele, não há
resultado. Com o dado, a falta de correspondência tem o nível da chave
própria em ``DEFAULT_RULES`` (padrão CRITICAL), configurável nas regras.
"""

import re

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import node_text, root_of

DEFAULT_RULES = {
    "journal_meta_error_level": "CRITICAL",
    "publisher_id_error_level": "CRITICAL",
    "journal_title_error_level": "CRITICAL",
    "abbrev_journal_title_presence_error_level": "CRITICAL",
    "issn_error_level": "CRITICAL",
    "publisher_name_presence_error_level": "CRITICAL",
    "journal_id_type_error_level": "ERROR",
    "issn_pub_type_error_level": "ERROR",
    "issn_pub_type_uniqueness_error_level": "WARNING",
    "issn_format_error_level": "ERROR",
    "abbrev_journal_title_error_level": "CRITICAL",
    "publisher_name_error_level": "CRITICAL",
    "nlm_journal_title_error_level": "CRITICAL",
    "registered_journal_title_error_level": "CRITICAL",
    "registered_journal_acron_error_level": "CRITICAL",
    "registered_issn_epub_error_level": "CRITICAL",
    "registered_issn_ppub_error_level": "CRITICAL",
    "allowed_journal_id_types": ["publisher-id", "nlm-ta"],
    "allowed_issn_pub_types": ["epub", "ppub"],
}

ISSN_FORMAT = re.compile(r"^\d{4}-\d{3}[\dX]$")

PUBLISHER_ID = 'journal-id[@journal-id-type="publisher-id"]'
NLM_TA = 'journal-id[@journal-id-type="nlm-ta"]'
ABBREV_TITLE = 'journal-title-group/abbrev-journal-title[@abbrev-type="publisher"]'
JOURNAL_TITLE = "journal-title-group/journal-title"


def _text(value):
    """Texto sem espaços extras; ``None`` se vazio."""
    if not value:
        return None
    return " ".join(str(value).split()) or None


def _required(journal_meta, xpath, child, example, error_level, title):
    """``journal_meta`` deve ter ``xpath`` com conteúdo."""
    return checks.required_element(
        journal_meta,
        f"{xpath}[normalize-space()]",
        error_level,
        example=example,
        title=title,
        expected=child,
        params={"child": child},
    )


def _compare(node, expected, error_level, title, ignore_case=False):
    """
    O conteúdo de ``node`` deve ser ``expected`` (dado do periódico).
    ``ignore_case``: maiúsculas e minúsculas não contam (acrônimo, ISSN).
    """
    value = node_text(node)
    if ignore_case:
        is_valid = (value or "").upper() == expected.upper()
    else:
        is_valid = value == expected
    return result(
        node,
        title=title,
        item="journal-meta",
        sub_item=node.tag,
        validation_type="value",
        is_valid=is_valid,
        error_level=error_level,
        expected=expected,
        obtained=value,
        problem=N_('{element} has "{value}", but the journal is registered with "{expected}"'),
        advice=N_('Replace "{value}" with "{expected}"'),
        params={"value": value, "expected": expected},
    )


def validate_front_has_journal_meta(container, rules):
    """``<front>`` tem ``<journal-meta>``."""
    return checks.required_element(
        container, "journal-meta", rules["journal_meta_error_level"]
    )


def validate_journal_meta_occurs_once(container, rules):
    """``<front>`` tem no máximo um ``<journal-meta>``."""
    yield from checks.at_most_one(
        container, "journal-meta", rules["journal_meta_error_level"]
    )


def validate_journal_meta_has_publisher_id(journal_meta, rules):
    """``<journal-meta>`` tem ``<journal-id journal-id-type="publisher-id">``."""
    return _required(
        journal_meta,
        PUBLISHER_ID,
        '<journal-id journal-id-type="publisher-id">',
        '<journal-id journal-id-type="publisher-id">acronym</journal-id>',
        rules["publisher_id_error_level"],
        "journal-id publisher-id",
    )


def validate_journal_meta_has_journal_title(journal_meta, rules):
    """``<journal-meta>`` tem ``<journal-title>``."""
    return _required(
        journal_meta,
        "journal-title-group/journal-title",
        "<journal-title>",
        "<journal-title-group><journal-title>Journal title</journal-title></journal-title-group>",
        rules["journal_title_error_level"],
        "journal-title",
    )


def validate_journal_meta_has_abbrev_journal_title(journal_meta, rules, journal_data):
    """``<journal-meta>`` tem ``<abbrev-journal-title abbrev-type="publisher">``."""
    abbrev = journal_data.get("abbrev_journal_title") or "Abbrev. Title"
    return _required(
        journal_meta,
        ABBREV_TITLE,
        '<abbrev-journal-title abbrev-type="publisher">',
        f'<journal-title-group><abbrev-journal-title abbrev-type="publisher">{abbrev}</abbrev-journal-title></journal-title-group>',
        rules["abbrev_journal_title_presence_error_level"],
        "abbrev-journal-title",
    )


def validate_journal_meta_has_issn(journal_meta, rules):
    """``<journal-meta>`` tem ``<issn>``."""
    return _required(
        journal_meta,
        "issn",
        "<issn>",
        '<issn pub-type="epub">1234-5678</issn> (electronic) or <issn pub-type="ppub">1234-5678</issn> (print)',
        rules["issn_error_level"],
        "issn",
    )


def validate_journal_meta_has_publisher_name(journal_meta, rules, journal_data):
    """``<journal-meta>`` tem ``<publisher-name>``."""
    publishers = journal_data.get("publisher_name_list") or ["Publisher name"]
    return _required(
        journal_meta,
        "publisher/publisher-name",
        "<publisher-name>",
        "<publisher>"
        + "".join(f"<publisher-name>{name}</publisher-name>" for name in publishers)
        + "</publisher>",
        rules["publisher_name_presence_error_level"],
        "publisher-name",
    )


def validate_journal_id_type_is_allowed(journal_meta, rules):
    """``@journal-id-type`` de cada ``<journal-id>`` é um valor permitido."""
    for journal_id in journal_meta.findall("journal-id"):
        yield checks.allowed_value(
            journal_id,
            "journal-id-type",
            rules["allowed_journal_id_types"],
            rules["journal_id_type_error_level"],
        )


def validate_issn_pub_type_is_allowed(issn, rules):
    """``@pub-type`` de ``<issn>`` é um valor permitido."""
    return checks.allowed_value(
        issn,
        "pub-type",
        rules["allowed_issn_pub_types"],
        rules["issn_pub_type_error_level"],
    )


def validate_issn_format(issn, rules):
    """O conteúdo de ``<issn>`` tem o formato NNNN-NNNC."""
    return checks.valid_format(
        issn,
        None,
        ISSN_FORMAT.match,
        rules["issn_format_error_level"],
        expected_format="NNNN-NNNC",
        title="ISSN format",
        advice=N_('Correct "{value}": the ISSN has 4 digits, a hyphen and 4 more characters (digits, or X as the last one), for example 1234-567X'),
    )


def validate_issn_pub_type_is_unique(journal_meta, rules):
    """Não há dois ``<issn>`` com o mesmo ``@pub-type``."""
    yield from checks.unique(
        journal_meta.findall("issn"),
        lambda node: node.get("pub-type"),
        rules["issn_pub_type_uniqueness_error_level"],
        label="@pub-type",
        title="unique ISSN @pub-type",
        advice=N_('Keep only one <issn pub-type="{value}">. Use pub-type="epub" for the electronic ISSN and pub-type="ppub" for the print ISSN'),
    )


def validate_abbrev_journal_title_is_registered(journal_meta, rules, journal_data):
    """
    ``<abbrev-journal-title abbrev-type="publisher">`` é o título abreviado
    registrado do periódico. A ausência do elemento é informada por
    ``validate_journal_meta_has_abbrev_journal_title``.
    """
    expected = _text(journal_data.get("abbrev_journal_title"))
    node = journal_meta.find(ABBREV_TITLE)
    if expected and node is not None and node_text(node):
        yield _compare(
            node, expected, rules["abbrev_journal_title_error_level"], "abbrev-journal-title value"
        )


def validate_journal_title_is_registered(journal_meta, rules, journal_data):
    """
    ``<journal-title>`` é o título registrado do periódico
    (``journal_data["journal_title"]``). A ausência do elemento é informada
    por ``validate_journal_meta_has_journal_title``.
    """
    expected = _text(journal_data.get("journal_title"))
    node = journal_meta.find(JOURNAL_TITLE)
    if expected and node is not None and node_text(node):
        yield _compare(
            node, expected, rules["registered_journal_title_error_level"], "journal-title value"
        )


def validate_publisher_id_is_registered(journal_meta, rules, journal_data):
    """
    ``<journal-id journal-id-type="publisher-id">`` é o acrônimo registrado
    do periódico (``journal_data["journal_acron"]``), sem diferenciar
    maiúsculas de minúsculas. A ausência do elemento é informada por
    ``validate_journal_meta_has_publisher_id``.
    """
    expected = _text(journal_data.get("journal_acron"))
    node = journal_meta.find(PUBLISHER_ID)
    if expected and node is not None and node_text(node):
        yield _compare(
            node,
            expected,
            rules["registered_journal_acron_error_level"],
            "publisher-id value",
            ignore_case=True,
        )


def validate_issn_is_registered(journal_meta, rules, journal_data):
    """
    ``<issn pub-type="epub">`` e ``<issn pub-type="ppub">`` existem e são os
    ISSN registrados do periódico (``journal_data["issn_epub"]`` e
    ``journal_data["issn_ppub"]``), sem diferenciar ``x`` de ``X``. Só o tipo
    com ISSN registrado é comparado.
    """
    for pub_type in ("epub", "ppub"):
        expected = _text(journal_data.get(f"issn_{pub_type}"))
        if not expected:
            continue
        error_level = rules[f"registered_issn_{pub_type}_error_level"]
        node = next(iter(journal_meta.xpath(f'issn[@pub-type="{pub_type}"][normalize-space()]')), None)
        if node is not None:
            yield _compare(node, expected, error_level, "ISSN value", ignore_case=True)
            continue
        yield result(
            journal_meta,
            title="ISSN value",
            item="journal-meta",
            sub_item="issn",
            validation_type="exist",
            is_valid=False,
            error_level=error_level,
            expected=expected,
            obtained=None,
            problem=N_('{element} does not have <issn pub-type="{pub_type}">, but the journal is registered with the ISSN "{expected}"'),
            advice=N_('Add <issn pub-type="{pub_type}">{expected}</issn> inside {element}'),
            params={"pub_type": pub_type, "expected": expected},
        )


def validate_journal_id_nlm_ta_is_registered(journal_meta, rules, journal_data):
    """
    ``<journal-id journal-id-type="nlm-ta">`` existe e é o título NLM
    registrado do periódico (quando o periódico tem título NLM).
    """
    expected = _text(journal_data.get("nlm_journal_title"))
    if not expected:
        return
    node = journal_meta.find(NLM_TA)
    if node is not None:
        yield _compare(node, expected, rules["nlm_journal_title_error_level"], "nlm-ta value")
        return
    yield result(
        journal_meta,
        title="nlm-ta value",
        item="journal-meta",
        sub_item="journal-id",
        validation_type="exist",
        is_valid=False,
        error_level=rules["nlm_journal_title_error_level"],
        expected=expected,
        obtained=None,
        problem=N_('{element} does not have <journal-id journal-id-type="nlm-ta">, but the journal is registered with the NLM title "{expected}"'),
        advice=N_('Add <journal-id journal-id-type="nlm-ta">{expected}</journal-id> inside {element}'),
        params={"expected": expected},
    )


def validate_publisher_name_is_registered(journal_meta, rules, journal_data):
    """
    Cada ``<publisher-name>`` deve ser uma editora registrada e cada editora
    registrada deve estar no XML, em qualquer ordem.
    """
    names = journal_data.get("publisher_name_list") or []
    if isinstance(names, str):
        names = [names]
    expected = [name for name in (_text(name) for name in names) if name]
    nodes = [node for node in journal_meta.findall("publisher/publisher-name") if node_text(node)]
    if not expected or not nodes:
        return
    error_level = rules["publisher_name_error_level"]
    registered = "; ".join(expected)
    found = []
    for node in nodes:
        value = node_text(node)
        found.append(value)
        yield result(
            node,
            title="publisher-name value",
            item="publisher",
            sub_item="publisher-name",
            validation_type="value in list",
            is_valid=value in expected,
            error_level=error_level,
            expected=registered,
            obtained=value,
            problem=N_('{element} has "{value}", which is not a publisher registered for the journal ({registered})'),
            advice=N_('Replace "{value}" with the publisher name exactly as registered: {registered}'),
            params={"value": value, "registered": registered},
        )
    publisher = nodes[0].getparent()
    for name in expected:
        if name not in found:
            yield result(
                publisher,
                title="publisher-name value",
                item="publisher",
                sub_item="publisher-name",
                validation_type="value in list",
                is_valid=False,
                error_level=error_level,
                expected=name,
                obtained=None,
                related=nodes,
                problem=N_('{element} does not have the publisher "{expected}", registered for the journal'),
                advice=N_("Add <publisher-name>{expected}</publisher-name> inside {element}"),
                params={"expected": name},
            )


class XMLJournalMetaValidation:
    """
    Valida ``<journal-meta>``.

    ``journal_data`` (opcional): dados registrados do periódico, fornecidos
    pela aplicação, com as chaves ``journal_title``, ``abbrev_journal_title``,
    ``journal_acron``, ``issn_epub``, ``issn_ppub``, ``publisher_name_list``
    (lista) e ``nlm_journal_title``. Cada chave ausente ou vazia não é
    comparada; sem ``journal_data``, só a estrutura é validada.
    """

    def __init__(self, xml_tree, rules=None, journal_data=None):
        self.xml_tree = xml_tree
        self.rules = {**DEFAULT_RULES, **(rules or {})}
        self.journal_data = journal_data or {}

    def validate(self):
        root = root_of(self.xml_tree)
        front = root.find("front")
        container = front if front is not None else root
        rules = self.rules
        journal_data = self.journal_data

        yield validate_front_has_journal_meta(container, rules)
        yield from validate_journal_meta_occurs_once(container, rules)

        journal_meta = container.find("journal-meta")
        if journal_meta is None:
            return
        yield validate_journal_meta_has_publisher_id(journal_meta, rules)
        yield validate_journal_meta_has_journal_title(journal_meta, rules)
        yield validate_journal_meta_has_abbrev_journal_title(journal_meta, rules, journal_data)
        yield validate_journal_meta_has_issn(journal_meta, rules)
        yield validate_journal_meta_has_publisher_name(journal_meta, rules, journal_data)

        yield from validate_journal_id_type_is_allowed(journal_meta, rules)
        for issn in journal_meta.findall("issn"):
            yield validate_issn_pub_type_is_allowed(issn, rules)
            response = validate_issn_format(issn, rules)
            if response:
                yield response
        yield from validate_issn_pub_type_is_unique(journal_meta, rules)

        yield from validate_journal_title_is_registered(journal_meta, rules, journal_data)
        yield from validate_abbrev_journal_title_is_registered(journal_meta, rules, journal_data)
        yield from validate_publisher_id_is_registered(journal_meta, rules, journal_data)
        yield from validate_issn_is_registered(journal_meta, rules, journal_data)
        yield from validate_journal_id_nlm_ta_is_registered(journal_meta, rules, journal_data)
        yield from validate_publisher_name_is_registered(journal_meta, rules, journal_data)
