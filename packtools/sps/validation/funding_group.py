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
- cada ``<award-id>`` preenchido e com um só número de contrato;
- números que parecem de contrato nos agradecimentos, nas notas
  ``financial-disclosure``/``supported-by`` e em ``<funding-statement>``
  devem estar em algum ``<award-id>``, escritos de forma idêntica.
"""

import re
from difflib import SequenceMatcher
from itertools import permutations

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
    # não é mais usada: o número de contrato é comparado como está escrito;
    # mantida por compatibilidade com funding_data_rules.json
    "special_chars_award_id": ["/", ".", "-"],
    "award_id_error_level": "CRITICAL",
    "funding_statement_error_level": "CRITICAL",
    "funding_group_uniqueness_error_level": "ERROR",
    "funding_source_in_award_group_error_level": "CRITICAL",
    "label_absence_error_level": "ERROR",
    "title_absence_error_level": "ERROR",
    "award_id_consistency_error_level": "WARNING",
    "award_id_content_error_level": "WARNING",
}

# onde o financiamento costuma ser declarado: a marca (citada na
# orientação) e os parágrafos
FUNDING_TEXT_KINDS = (
    ("<ack>", ".//back//ack//p"),
    ('<fn fn-type="supported-by">', './/fn[@fn-type="supported-by"]/p'),
    ('<fn fn-type="financial-disclosure">', './/fn[@fn-type="financial-disclosure"]/p'),
)
FUNDING_TEXTS = " | ".join(xpath for _, xpath in FUNDING_TEXT_KINDS)


# ---------------------------------------------------------------------------
# números de contrato
# ---------------------------------------------------------------------------


def _has_digit(text):
    return any(c.isdigit() for c in text)


# endereço de site ou e-mail: http://..., www3.unicentro.br/...,
# unicentro.br/..., nome@dominio.br
WEB_ADDRESS = re.compile(
    r"(?:^[a-z][a-z0-9+.-]*://)|(?:^www\d*\.)|(?:^(?:[a-z][\w-]*\.)+[a-z]{2,}(?:/|$))|@",
    re.IGNORECASE,
)
# ano isolado: 2023
YEAR = re.compile(r"^\d{4}$")


def _strip_surrounding_punctuation(word):
    """Tira a pontuação em volta (``(``, ``)``, ``.``, ``,``, ``:``, aspas...)."""
    start, end = 0, len(word)
    while start < end and not word[start].isalnum():
        start += 1
    while end > start and not word[end - 1].isalnum():
        end -= 1
    return word[start:end]


def _looks_like_contract_number(word):
    return (
        len(word) >= 5
        and _has_digit(word)
        and "doi.org" not in word
        and not YEAR.match(word)
        and not WEB_ADDRESS.search(word)
    )


def similar_contract_number_key(number):
    """
    Só letras e dígitos, em minúsculas (``2023/12231–90`` → ``20231223190``).
    Não decide se dois números são iguais (têm de ser idênticos): serve
    para achar o ``<award-id>`` parecido e mostrar a diferença.
    """
    return "".join(c for c in number if c.isalnum()).casefold()


def _describe_characters(segment):
    if not segment:
        return '""'
    return f'"{segment}" ({" ".join(f"U+{ord(c):04X}" for c in segment)})'


def character_difference(number, other):
    """
    Os trechos diferentes entre ``number`` e ``other``, com o código de cada
    caractere, para que a diferença fique visível mesmo entre caracteres
    parecidos: ``"–" (U+2013) × "-" (U+002D)``.
    """
    matcher = SequenceMatcher(None, number, other, autojunk=False)
    return "; ".join(
        f"{_describe_characters(number[i1:i2])} × {_describe_characters(other[j1:j2])}"
        for tag, i1, i2, j1, j2 in matcher.get_opcodes()
        if tag != "equal"
    )


def split_award_id_words(text):
    """
    Palavras de ``text``, sem a pontuação em volta. ``;`` separa palavras;
    ``,`` separa só quando há número de contrato dos dois lados
    (``1,118/2024`` é um número só).
    """
    words = []
    for word in (text or "").replace(";", " ").split():
        parts = [_strip_surrounding_punctuation(part) for part in word.split(",")]
        parts = [part for part in parts if part]
        if len(parts) > 1 and all(_looks_like_contract_number(part) for part in parts):
            words.extend(parts)
        else:
            word = _strip_surrounding_punctuation(word)
            if word:
                words.append(word)
    return words


def looks_like_award_ids(text):
    """
    Retorna, como estão escritas em ``text``, as palavras que parecem
    números de contrato: com algum dígito, ao menos 5 caracteres, e que não
    são ano isolado (``2023``), DOI nem endereço de site ou e-mail. Só a
    pontuação em volta é retirada (``(2023/12231–90).`` → ``2023/12231–90``).
    """
    return [word for word in split_award_id_words(text) if _looks_like_contract_number(word)]


def award_id_numbers(award_id):
    """
    Números de contrato de um ``<award-id>``, como estão escritos: as
    palavras com algum dígito, sem a pontuação em volta
    (``PQ 309102/2022-7`` → ``309102/2022-7``).
    """
    return [word for word in split_award_id_words(award_id) if _has_digit(word)]


def validate_mentioned_contract_numbers_have_award_id(xmltree, rules):
    """
    Números que parecem de contrato nos textos de financiamento devem estar
    em algum ``<award-id>``, escritos de forma idêntica: qualquer diferença
    (traço ``–`` × ``-``, ``_``, espaço, maiúsculas...) é erro. Só não contam
    os espaços extras do nó e a pontuação em volta do número
    (``(2023/12231–90).``); ``<award-id>`` com texto além do número
    (``PQ 309102/2022-7``) ou com mais de um número também conta. Se o
    número só difere de um ``<award-id>`` por pontuação, espaços ou
    maiúsculas, a mensagem mostra os dois valores e os caracteres
    diferentes. Um resultado por número, apontando o primeiro parágrafo que
    o cita (os demais em ``related``).
    """
    root = root_of(xmltree)
    award_ids = set()
    similar = {}
    for node in root.xpath(".//funding-group/award-group/award-id"):
        text = node_text(node)
        if text:
            for value in [text] + award_id_numbers(text):
                award_ids.add(value)
                similar.setdefault(similar_contract_number_key(value), (value, node))
    paragraphs = root.xpath(f"{FUNDING_TEXTS} | .//funding-group/funding-statement")
    missing = {}
    for node in paragraphs:
        for number in looks_like_award_ids(node_text(node)):
            if number not in award_ids:
                nodes = missing.setdefault(number, [])
                if node not in nodes:
                    nodes.append(node)
    for number, nodes in missing.items():
        award_id, award_id_node = similar.get(similar_contract_number_key(number), (None, None))
        if award_id is None:
            problem = N_('{element} mentions "{number}", which looks like a contract number, but there is no <award-id>{number}</award-id>')
            advice = N_("If it is a contract number, add <award-group><funding-source>name of the funding institution</funding-source><award-id>{number}</award-id></award-group> inside <funding-group>. If it is not, no change is needed")
            related = nodes[1:]
        else:
            problem = N_('{element} mentions "{number}", but <award-id> has "{award_id}". Different characters (text × <award-id>): {difference}')
            advice = N_('Write the contract number with exactly the same characters in the text and in <award-id>, including dashes and letter case. If "{number}" is correct, use <award-id>{number}</award-id>; otherwise, write "{award_id}" in the text')
            related = nodes[1:] + [award_id_node]
        yield result(
            nodes[0],
            title="contract number in <award-id>",
            item="award-group",
            sub_item="award-id",
            validation_type="exist" if award_id is None else "match",
            is_valid=False,
            error_level=rules["award_id_error_level"],
            expected=f"<award-id>{number}</award-id>",
            obtained=None if award_id is None else f"<award-id>{award_id}</award-id>",
            problem=problem,
            advice=advice,
            params={
                "number": number,
                "award_id": award_id,
                "difference": award_id and character_difference(number, award_id),
            },
            related=related,
        )


# ---------------------------------------------------------------------------
# <award-group>
# ---------------------------------------------------------------------------


# o que pode separar dois números de contrato num mesmo <award-id>
AWARD_ID_SEPARATORS = re.compile(r"[\s;,#&]+")
AWARD_ID_SEPARATOR_WORDS = {"", "and", "e", "y"}


def are_clearly_separated_numbers(award_id, numbers):
    """
    ``True`` se cada número aparece sem alteração em ``award_id`` e o que
    sobra são só separadores (espaço, ``;``, ``,``, ``#``, ``&``, "and",
    "e", "y"). Número com vírgula (``1,118/2024``) é ambíguo: ``False``.
    """
    remainder = award_id
    for number in sorted(numbers, key=len, reverse=True):
        if "," in number or number not in remainder:
            return False
        remainder = remainder.replace(number, " ")
    words = AWARD_ID_SEPARATORS.split(remainder.lower())
    return all(word in AWARD_ID_SEPARATOR_WORDS for word in words)


def validate_award_id_has_one_contract_number(award_id, rules):
    """
    ``<award-id>`` preenchido e com um só número de contrato. Só aponta os
    casos que não dependem do formato do identificador: vazio, ou com dois
    ou mais números claramente separados (``2012/50157-0; 2018/13076-9``).
    Identificadores em outros formatos (``NCS2022_013``, ``1,118/2024``,
    ``PQ 309102/2022-7``, ``Finance Code 001``) não são apontados, porque o
    formato depende da agência e o SPS não define uma máscara.
    """
    text = node_text(award_id) or ""
    numbers = award_id_numbers(text)
    many = len(numbers) > 1 and are_clearly_separated_numbers(text, numbers)
    if not text:
        problem = N_("{element} is empty")
        advice = N_("Mark the contract number in <award-id> or remove the element")
    else:
        problem = N_("{element} has {count} contract numbers: {numbers}")
        advice = N_("Mark each contract number in its own <award-id>: {numbers}")
    return result(
        award_id,
        title="award-id content",
        item="award-group",
        sub_item="award-id",
        validation_type="format",
        is_valid=bool(text) and not many,
        error_level=rules["award_id_content_error_level"],
        expected="one contract number in <award-id>",
        obtained=text,
        problem=problem,
        advice=advice,
        params={"count": len(numbers), "numbers": ", ".join(numbers)},
    )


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


def funding_paragraphs(document):
    """
    Para cada tipo de texto de financiamento do documento (agradecimentos,
    notas ``supported-by`` e ``financial-disclosure``), a marca e os
    parágrafos, sem espaços extras.
    """
    kinds = []
    for tag, xpath in FUNDING_TEXT_KINDS:
        paragraphs = [node_text(node) for node in own(document, xpath)]
        paragraphs = [text for text in paragraphs if text]
        if paragraphs:
            kinds.append((tag, paragraphs))
    return kinds


def funding_texts(document):
    """
    Textos com que ``<funding-statement>`` é comparado, do documento e das
    suas traduções: cada parágrafo dos agradecimentos e das notas de
    financiamento; os parágrafos de cada tipo juntos; e a junção dos textos
    de dois ou mais tipos do mesmo documento, em qualquer ordem (o SPS não
    define a ordem; no máximo 12 junções por documento).
    """
    texts = []
    for doc in [document] + translations(document):
        joined = []
        for _, paragraphs in funding_paragraphs(doc):
            texts.extend(paragraphs)
            joined.append(" ".join(paragraphs))
            if len(paragraphs) > 1:
                texts.append(joined[-1])
        for size in range(2, len(joined) + 1):
            texts.extend(" ".join(items) for items in permutations(joined, size))
    return texts


def found_funding_texts(document):
    """
    Os textos de financiamento do documento (ou, se ele não tem, da
    primeira tradução que tem), cada um com a sua marca, para a orientação:
    ``<ack>: "..."; <fn fn-type="financial-disclosure">: "..."``.
    """
    for doc in [document] + translations(document):
        kinds = funding_paragraphs(doc)
        if kinds:
            return "; ".join(f'{tag}: "{" ".join(paragraphs)}"' for tag, paragraphs in kinds)
    return None


def validate_funding_statement_matches_ack_or_funding_note(funding_group, rules):
    """
    O texto de ``<funding-statement>`` deve reproduzir o das notas de
    financiamento ou dos agradecimentos: semelhança de pelo menos 0,8 com
    um desses textos ou com a junção de dois ou mais deles, em qualquer
    ordem. Só se aplica quando há ``<award-group>`` (uma declaração de que
    não houve financiamento não é comparada) e ambos os textos existem. A
    orientação não escolhe um texto: cita a regra do SPS e lista os textos
    encontrados, cada um com a sua marca.
    """
    statement = funding_group.find("funding-statement")
    text = node_text(statement)
    if not text or funding_group.find("award-group") is None:
        return None
    document = document_of(funding_group)
    texts = funding_texts(document)
    if not texts:
        return None
    _, matches = most_similar(similarity(texts, text, 0.8))
    found = found_funding_texts(document)
    return result(
        statement,
        title="<funding-statement> matches ack or funding note",
        item="funding-statement",
        validation_type="match",
        is_valid=bool(matches),
        error_level=rules["funding_statement_error_level"],
        expected=matches[0] if matches else found,
        obtained=text,
        problem=N_("{element} does not match the funding texts of the document"),
        advice=N_(
            "The text originally marked in a note or in the acknowledgments that contains support, "
            "funding or a negative funding statement must be replicated in <funding-statement>. "
            "Texts found: {texts}"
        ),
        params={"texts": found},
    )


def validate_funding_group_has_funding_statement(funding_group, rules):
    """
    ``<funding-group>`` tem ``<funding-statement>``. Se faltar e o documento
    tem textos de financiamento, a orientação cita a regra do SPS e lista
    esses textos.
    """
    found = found_funding_texts(document_of(funding_group))
    return checks.required_element(
        funding_group,
        "funding-statement",
        rules["funding_statement_error_level"],
        example="<funding-statement>This study was funded by ...</funding-statement>",
        advice=(
            N_(
                "Add <funding-statement> inside {element}. The text originally marked in a note or in "
                "the acknowledgments that contains support, funding or a negative funding statement "
                "must be replicated in <funding-statement>. Texts found: {texts}"
            )
            if found
            else None
        ),
        params={"texts": found} if found else None,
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
            for award_id in award_group.findall("award-id"):
                yield validate_award_id_has_one_contract_number(award_id, rules)
