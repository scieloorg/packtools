"""
Validação de ``<funding-group>`` (SPS 1.10).

Valida, em ``<article-meta>`` e no ``<front-stub>`` de cada
``<sub-article>``/``<response>``:

- no máximo um ``<funding-group>``;
- ``<funding-statement>`` em cada ``<funding-group>`` e, se o documento tem
  notas de financiamento ou agradecimentos, se o texto corresponde a eles;
- ``<label>`` e ``<title>`` não são permitidos em ``<funding-group>``;
- ``<funding-source>`` em cada ``<award-group>`` e quantidades coerentes de
  ``<award-id>`` e ``<funding-source>``;
- números que parecem de contrato nos agradecimentos, nas notas
  ``financial-disclosure``/``supported-by`` e em ``<funding-statement>``
  devem estar em algum ``<award-id>``.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.similarity_utils import most_similar, similarity
from packtools.sps.validation.xml_node import (
    document_of,
    documents,
    metadata,
    node_text,
    own,
    root_of,
    translations,
)

DEFAULT_RULES = {
    "special_chars_award_id": ["/", ".", "-"],
    "award_id_error_level": "CRITICAL",
    "funding_statement_error_level": "CRITICAL",
    "funding_group_uniqueness_error_level": "ERROR",
    "funding_source_in_award_group_error_level": "CRITICAL",
    "label_absence_error_level": "ERROR",
    "title_absence_error_level": "ERROR",
    "award_id_consistency_error_level": "WARNING",
}

# parágrafos em que o financiamento costuma ser declarado
FUNDING_TEXT_KINDS = (
    ".//back//ack//p",
    './/fn[@fn-type="financial-disclosure"]/p',
    './/fn[@fn-type="supported-by"]/p',
)
FUNDING_TEXTS = " | ".join(FUNDING_TEXT_KINDS)


# ---------------------------------------------------------------------------
# números de contrato
# ---------------------------------------------------------------------------


# traços tipográficos tratados como hífen
UNICODE_DASHES = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe58\ufe63\uff0d"
_DASHES_TO_HYPHEN = str.maketrans({dash: "-" for dash in UNICODE_DASHES})


def normalize_dashes(text):
    """Troca os traços tipográficos (– — ‐ ‑ − ...) por hífen."""
    return (text or "").translate(_DASHES_TO_HYPHEN)


def _has_digit(text):
    return any(c.isdigit() for c in text)


def _looks_like_contract_number(word):
    return len(word) >= 5 and _has_digit(word) and "doi.org" not in word


def _clean_contract_number(word, special_chars):
    """Mantém letras, dígitos e ``special_chars`` (exceto no início e no fim)."""
    chars = [c for c in word if c.isalnum() or c in special_chars]
    return "".join(chars).strip("".join(special_chars))


def split_award_id_words(text):
    """
    Palavras de ``text``, com os traços tipográficos trocados por hífen.
    ``;`` separa palavras; ``,`` separa só quando há número de contrato dos
    dois lados (``1,118/2024`` é um número só).
    """
    words = []
    for word in normalize_dashes(text).replace(";", " ").split():
        parts = [part for part in word.split(",") if part]
        if len(parts) > 1 and all(_looks_like_contract_number(part) for part in parts):
            words.extend(parts)
        else:
            words.append(word)
    return words


def looks_like_award_ids(text, special_chars):
    """
    Retorna as palavras de ``text`` que parecem números de contrato: com
    algum dígito, ao menos 5 caracteres e que não são DOI. Mantém letras,
    dígitos e ``special_chars`` (exceto no início e no fim).
    """
    items = []
    for word in split_award_id_words(text):
        if not _looks_like_contract_number(word):
            continue
        number = _clean_contract_number(word, special_chars)
        if number:
            items.append(number)
    return items


def award_id_numbers(award_id, special_chars):
    """
    Números de contrato de um ``<award-id>``, na mesma forma de
    ``looks_like_award_ids``, para que o número citado no texto e o marcado
    em ``<award-id>`` sejam comparados igualmente.
    """
    numbers = []
    for word in split_award_id_words(award_id):
        number = _clean_contract_number(word, special_chars) if _has_digit(word) else ""
        if number:
            numbers.append(number)
    return numbers


def validate_mentioned_contract_numbers_have_award_id(xmltree, rules):
    """
    Números que parecem de contrato nos textos de financiamento devem estar
    em algum ``<award-id>``. O número do texto e o de ``<award-id>`` são
    comparados na mesma forma (``award_id_numbers``): traços tipográficos
    viram hífen e ``<award-id>`` com texto além do número
    (``PQ 309102/2022-7``) ou com mais de um número também conta. Um
    resultado por número, apontando o primeiro parágrafo que o cita (os
    demais em ``related``).
    """
    root = root_of(xmltree)
    award_ids = set()
    for node in root.xpath(".//funding-group/award-group/award-id"):
        text = node_text(node)
        if text:
            award_ids.add(text)
            award_ids.update(award_id_numbers(text, rules["special_chars_award_id"]))
    paragraphs = root.xpath(f"{FUNDING_TEXTS} | .//funding-group/funding-statement")
    missing = {}
    for node in paragraphs:
        for number in looks_like_award_ids(node_text(node), rules["special_chars_award_id"]):
            if number not in award_ids:
                nodes = missing.setdefault(number, [])
                if node not in nodes:
                    nodes.append(node)
    for number, nodes in missing.items():
        yield result(
            nodes[0],
            title="award-id",
            item="award-group",
            sub_item="award-id",
            validation_type="exist",
            is_valid=False,
            error_level=rules["award_id_error_level"],
            expected=f"<award-id>{number}</award-id>",
            obtained=None,
            problem=N_('{element} mentions "{number}", which looks like a contract number, but there is no <award-id>{number}</award-id>'),
            advice=N_("If it is a contract number, add <award-group><funding-source>name of the funding institution</funding-source><award-id>{number}</award-id></award-group> inside <funding-group>. If it is not, no change is needed"),
            params={"number": number},
            related=nodes[1:],
        )


# ---------------------------------------------------------------------------
# <award-group>
# ---------------------------------------------------------------------------


def validate_award_group_has_funding_source(award_group, rules):
    """``<award-group>`` tem ``<funding-source>``."""
    return checks.required_element(
        award_group,
        "funding-source",
        rules["funding_source_in_award_group_error_level"],
        example="<funding-source>name of the funding institution</funding-source>",
    )


def validate_award_id_consistent_with_funding_source(award_group, rules):
    """
    Em ``<award-group>``, um ``<award-id>`` ou um ``<award-id>`` para cada
    ``<funding-source>``. Sem ``<award-id>`` ou sem ``<funding-source>``, não
    se aplica (a ausência de ``<funding-source>`` é informada por
    ``validate_award_group_has_funding_source``).
    """
    sources = len(award_group.findall("funding-source"))
    awards = len(award_group.findall("award-id"))
    if not awards or not sources:
        return None
    return result(
        award_group,
        title="award-id and funding-source consistency",
        item="award-group",
        sub_item="award-id",
        validation_type="consistency",
        is_valid=awards == 1 or awards == sources,
        error_level=rules["award_id_consistency_error_level"],
        expected="one <award-id> or one <award-id> for each <funding-source>",
        obtained=f"{sources} <funding-source>, {awards} <award-id>",
        problem=N_("{element} has {awards} <award-id> and {sources} <funding-source>"),
        advice=N_("When the contracts are from different institutions, put each <funding-source> with its <award-id> in a separate <award-group>"),
        params={"awards": awards, "sources": sources},
    )


# ---------------------------------------------------------------------------
# <funding-group>
# ---------------------------------------------------------------------------


def funding_texts(document):
    """
    Textos de financiamento do documento e das suas traduções, sem espaços
    extras: cada parágrafo dos agradecimentos e das notas de financiamento
    e, para cada um desses tipos, todos os parágrafos juntos.
    """
    texts = []
    for doc in [document] + translations(document):
        for xpath in FUNDING_TEXT_KINDS:
            paragraphs = [node_text(node) for node in own(doc, xpath)]
            paragraphs = [text for text in paragraphs if text]
            texts.extend(paragraphs)
            if len(paragraphs) > 1:
                texts.append(" ".join(paragraphs))
    return texts


def validate_funding_statement_matches_ack_or_funding_note(funding_group, rules):
    """
    O texto de ``<funding-statement>`` deve corresponder ao das notas de
    financiamento ou dos agradecimentos. Só se aplica quando há
    ``<award-group>`` (uma declaração de que não houve financiamento não é
    comparada) e ambos os textos existem.
    """
    statement = funding_group.find("funding-statement")
    text = node_text(statement)
    if not text or funding_group.find("award-group") is None:
        return None
    texts = funding_texts(document_of(funding_group))
    if not texts:
        return None
    _, matches = most_similar(similarity(texts, text, 0.8))
    return result(
        statement,
        title="funding-statement",
        item="funding-statement",
        validation_type="match",
        is_valid=bool(matches),
        error_level=rules["funding_statement_error_level"],
        expected=matches[0] if matches else texts[0],
        obtained=text,
        problem=N_("The text of {element} does not match any acknowledgment or funding note of the document"),
        advice=N_('Check that <funding-statement> has the funding text of the document, for example: <funding-statement>{reference}</funding-statement>'),
        params={"reference": texts[0]},
    )


def validate_funding_group_has_funding_statement(funding_group, rules):
    """``<funding-group>`` tem ``<funding-statement>``."""
    return checks.required_element(
        funding_group,
        "funding-statement",
        rules["funding_statement_error_level"],
        example="<funding-statement>This study was funded by ...</funding-statement>",
    )


def validate_funding_group_has_no_label(funding_group, rules):
    """``<label>`` não é permitido em ``<funding-group>``."""
    yield from checks.forbidden(funding_group, ".//label", rules["label_absence_error_level"])


def validate_funding_group_has_no_title(funding_group, rules):
    """``<title>`` não é permitido em ``<funding-group>``."""
    yield from checks.forbidden(funding_group, ".//title", rules["title_absence_error_level"])


def validate_funding_group_occurs_once(meta, rules):
    """No máximo um ``<funding-group>`` em ``meta``."""
    found = meta.findall("funding-group")
    if len(found) == 1:
        yield result(
            found[0],
            title="<funding-group> occurrence",
            item=meta.tag,
            sub_item="funding-group",
            validation_type="occurrence",
            is_valid=True,
            error_level=rules["funding_group_uniqueness_error_level"],
            expected="at most one <funding-group>",
            obtained=1,
            problem="",
            advice="",
        )
    yield from checks.at_most_one(meta, "funding-group", rules["funding_group_uniqueness_error_level"])


class FundingGroupValidation:
    """
    Valida ``<funding-group>`` do artigo e de cada
    ``<sub-article>``/``<response>``, e os números de contrato citados nos
    agradecimentos e notas de financiamento.
    """

    def __init__(self, xml_tree, params=None):
        self.xml_tree = xml_tree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        rules = self.params
        for doc in documents(self.xml_tree):
            meta = metadata(doc)
            if meta is None:
                continue
            yield from validate_funding_group_occurs_once(meta, rules)
            for funding_group in meta.findall("funding-group"):
                yield from filter(None, self._validate_funding_group(funding_group))
        yield from validate_mentioned_contract_numbers_have_award_id(self.xml_tree, rules)

    def _validate_funding_group(self, funding_group):
        rules = self.params
        yield validate_funding_group_has_funding_statement(funding_group, rules)
        yield validate_funding_statement_matches_ack_or_funding_note(funding_group, rules)
        yield from validate_funding_group_has_no_label(funding_group, rules)
        yield from validate_funding_group_has_no_title(funding_group, rules)
        for award_group in funding_group.findall("award-group"):
            yield validate_award_group_has_funding_source(award_group, rules)
            yield validate_award_id_consistent_with_funding_source(award_group, rules)
