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
- se os dados do periódico (``journal_data``) forem informados, que o título
  abreviado, as editoras e o título NLM do XML sejam os registrados.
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
    "allowed_journal_id_types": ["publisher-id", "nlm-ta"],
    "allowed_issn_pub_types": ["epub", "ppub"],
}

ISSN_FORMAT = re.compile(r"^\d{4}-\d{3}[\dX]$")

PUBLISHER_ID = 'journal-id[@journal-id-type="publisher-id"]'
NLM_TA = 'journal-id[@journal-id-type="nlm-ta"]'
ABBREV_TITLE = 'journal-title-group/abbrev-journal-title[@abbrev-type="publisher"]'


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


def _compare(node, expected, error_level, title):
    """O conteúdo de ``node`` deve ser ``expected`` (dado do periódico)."""
    value = node_text(node)
    return result(
        node,
        title=title,
        item="journal-meta",
        sub_item=node.tag,
        validation_type="value",
        is_valid=value == expected,
        error_level=error_level,
        expected=expected,
        obtained=value,
        problem=N_('{element} has "{value}", but the journal is registered with "{expected}"'),
        advice=N_('Replace "{value}" with "{expected}"'),
        params={"value": value, "expected": expected},
    )


def validate_presence(journal_meta, rules, journal_data):
    """Elementos obrigatórios de ``<journal-meta>``."""
    abbrev = journal_data.get("abbrev_journal_title") or "Abbrev. Title"
    publishers = journal_data.get("publisher_name_list") or ["Publisher name"]
    yield _required(
        journal_meta,
        PUBLISHER_ID,
        '<journal-id journal-id-type="publisher-id">',
        '<journal-id journal-id-type="publisher-id">acronym</journal-id>',
        rules["publisher_id_error_level"],
        "journal-id publisher-id",
    )
    yield _required(
        journal_meta,
        "journal-title-group/journal-title",
        "<journal-title>",
        "<journal-title-group><journal-title>Journal title</journal-title></journal-title-group>",
        rules["journal_title_error_level"],
        "journal-title",
    )
    yield _required(
        journal_meta,
        ABBREV_TITLE,
        '<abbrev-journal-title abbrev-type="publisher">',
        f'<journal-title-group><abbrev-journal-title abbrev-type="publisher">{abbrev}</abbrev-journal-title></journal-title-group>',
        rules["abbrev_journal_title_presence_error_level"],
        "abbrev-journal-title",
    )
    yield _required(
        journal_meta,
        "issn",
        "<issn>",
        '<issn pub-type="epub">1234-5678</issn> (electronic) or <issn pub-type="ppub">1234-5678</issn> (print)',
        rules["issn_error_level"],
        "issn",
    )
    yield _required(
        journal_meta,
        "publisher/publisher-name",
        "<publisher-name>",
        "<publisher>"
        + "".join(f"<publisher-name>{name}</publisher-name>" for name in publishers)
        + "</publisher>",
        rules["publisher_name_presence_error_level"],
        "publisher-name",
    )


def validate_attributes(journal_meta, rules):
    """``@journal-id-type``, ``@pub-type`` e formato do ISSN."""
    for journal_id in journal_meta.findall("journal-id"):
        yield checks.allowed_value(
            journal_id,
            "journal-id-type",
            rules["allowed_journal_id_types"],
            rules["journal_id_type_error_level"],
        )
    issns = journal_meta.findall("issn")
    for issn in issns:
        yield checks.allowed_value(
            issn,
            "pub-type",
            rules["allowed_issn_pub_types"],
            rules["issn_pub_type_error_level"],
        )
        response = checks.valid_format(
            issn,
            None,
            ISSN_FORMAT.match,
            rules["issn_format_error_level"],
            expected_format="NNNN-NNNC",
            title="ISSN format",
            advice=N_('Correct "{value}": the ISSN has 4 digits, a hyphen and 4 more characters (digits, or X as the last one), for example 1234-567X'),
        )
        if response:
            yield response
    yield from checks.unique(
        issns,
        lambda node: node.get("pub-type"),
        rules["issn_pub_type_uniqueness_error_level"],
        label="@pub-type",
        title="unique ISSN @pub-type",
        advice=N_('Keep only one <issn pub-type="{value}">. Use pub-type="epub" for the electronic ISSN and pub-type="ppub" for the print ISSN'),
    )


def validate_journal_data(journal_meta, rules, journal_data):
    """
    Compara o XML com os dados registrados do periódico. A ausência dos
    elementos é informada por ``validate_presence``.
    """
    expected = _text(journal_data.get("abbrev_journal_title"))
    node = journal_meta.find(ABBREV_TITLE)
    if expected and node is not None and node_text(node):
        yield _compare(
            node, expected, rules["abbrev_journal_title_error_level"], "abbrev-journal-title value"
        )

    expected = _text(journal_data.get("nlm_journal_title"))
    if expected:
        node = journal_meta.find(NLM_TA)
        if node is not None:
            yield _compare(node, expected, rules["nlm_journal_title_error_level"], "nlm-ta value")
        else:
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

    yield from validate_publishers(journal_meta, rules, journal_data)


def validate_publishers(journal_meta, rules, journal_data):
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

    ``journal_data`` (opcional): dados registrados do periódico, com as
    chaves ``abbrev_journal_title``, ``publisher_name_list`` (lista) e
    ``nlm_journal_title``. Sem eles, só a estrutura é validada.
    """

    def __init__(self, xml_tree, rules=None, journal_data=None):
        self.xml_tree = xml_tree
        self.rules = {**DEFAULT_RULES, **(rules or {})}
        self.journal_data = journal_data or {}

    def validate(self):
        root = root_of(self.xml_tree)
        front = root.find("front")
        container = front if front is not None else root
        error_level = self.rules["journal_meta_error_level"]
        yield checks.required_element(container, "journal-meta", error_level)
        yield from checks.at_most_one(container, "journal-meta", error_level)

        journal_meta = container.find("journal-meta")
        if journal_meta is None:
            return
        yield from validate_presence(journal_meta, self.rules, self.journal_data)
        yield from validate_attributes(journal_meta, self.rules)
        yield from validate_journal_data(journal_meta, self.rules, self.journal_data)
