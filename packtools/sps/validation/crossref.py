"""
Aderência ao schema de depósito do Crossref (5.4.0).

O Crossref valida o XML do depósito de DOI contra o seu XSD e rejeita o
depósito inteiro quando um valor não cabe nas restrições do schema (tamanho
máximo, formato). Estas validações conferem, no XML SPS, os valores que vão
para o depósito (``packtools.sps.formats.crossref``), para que o problema
apareça antes do registro do DOI.

Restrições conferidas (``crossref5.4.0.xsd`` e ``common5.4.0.xsd``), com o
texto do elemento sem espaços extras:

- tamanho máximo: ``<journal-title>`` (``full_title``, 255),
  ``<abbrev-journal-title>`` (``abbrev_title``, 150), ``<elocation-id>`` do
  ``<article-meta>`` (``item_number``, 32), ``<surname>`` e
  ``<given-names>`` (60), ``<suffix>`` (10), ``<collab>``
  (``organization``, 511) e ``<edition>`` das referências
  (``edition_number``, 15);
- formato: ``<surname>`` e ``<given-names>`` (padrão de nome do Crossref:
  sem ``?`` sozinho e sem algarismos dos dois lados de um espaço), ORCID
  (último caractere ``X`` maiúsculo), DOI do documento (sufixo de até 200
  caracteres) e, nas referências, DOI, ISSN e ISBN.

Não repete o que outros módulos já conferem: ``<volume>``, ``<issue>``,
``<fpage>`` e ``<lpage>`` (32 caracteres, ``front_articlemeta_issue`` e
``references``), o formato do ORCID (``article_contribs``), do DOI do
documento (``article_doi``) e do ISSN do periódico (``journal_meta``), datas e
idiomas. Valores ausentes ou vazios não geram resultado.

Os geradores tiram ``https://doi.org/`` do DOI das referências e
``https://orcid.org/`` do ORCID; por isso esses prefixos não são acusados
aqui.
"""

import re

from packtools.sps.validation.article_doi import DOI_FORMAT as ARTICLE_DOI_FORMAT
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import documents, metadata, node_text, own

DEFAULT_RULES = {
    # dados do artigo, que o gerador atual já deposita
    "crossref_length_error_level": "CRITICAL",
    "crossref_format_error_level": "CRITICAL",
    # dados das referências (edição, DOI, ISSN, ISBN)
    "crossref_reference_error_level": "ERROR",
}

# (xpath relativo ao <article>, elemento do Crossref, tamanho máximo, exemplo)
FRONT_LENGTHS = (
    ("front/journal-meta/journal-title-group/journal-title", "full_title", 255, None),
    ("front/journal-meta/journal-title-group/abbrev-journal-title", "abbrev_title", 150, None),
    ("front/article-meta/elocation-id", "item_number", 32, "e20240012"),
)

NAME_MAX_LENGTH = 60

# (xpath relativo a <contrib>, elemento do Crossref, tamanho máximo)
CONTRIB_LENGTHS = (
    ("name/surname", "surname", NAME_MAX_LENGTH),
    ("name/given-names", "given_name", NAME_MAX_LENGTH),
    ("name/suffix", "suffix", 10),
    ("collab", "organization", 511),
)

# (xpath relativo a <element-citation>, elemento do Crossref, tamanho máximo, exemplo)
REFERENCE_LENGTHS = (("edition", "edition_number", 15, "2"),)

CONTRIB_XPATH = ".//contrib-group//contrib"
REFERENCE_XPATH = "back/ref-list//element-citation"
DOI_XPATH = 'article-id[@pub-id-type="doi"]'
ORCID_XPATH = 'contrib-id[@contrib-id-type="orcid"]'

# padrões do XSD (implicitamente ancorados: usar com fullmatch)
NAME_PATTERN = re.compile(r"[^\d\?]*[^\?\s]+[^\d]*")
DOI_PATTERN = re.compile(r"10\.[0-9]{4,9}/.{1,200}")
ISSN_PATTERN = re.compile(r"\d{4}-?\d{3}[\dX]")
ISBN_PATTERN = re.compile(r"(97(8|9)-)?\d[\d \-]+[\dX]")
ORCID_PATTERN = re.compile(r"[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[X0-9]")
ORCID_URL_PREFIX = re.compile(r"https?://orcid\.org/")
DOI_URL_PREFIX = re.compile(r"https?://(dx\.)?doi\.org/")

DOI_LENGTH = (6, 2048)
ISSN_LENGTH = (8, 9)
ISBN_LENGTH = (10, 17)

# formato descrito nas mensagens, igual em todos os idiomas
FORMATS = {
    "name": r"[^\d\?]*[^\?\s]+[^\d]*",
    "doi": "10.NNNN/XXXX (XXXX: 1-200)",
    "issn": "NNNN-NNNN, NNNN-NNNX",
    "isbn": "978-NNNNNNNNNN, NNNNNNNNNX (10-17)",
    "orcid": "NNNN-NNNN-NNNN-NNNN, NNNN-NNNN-NNNN-NNNX",
}

EXAMPLES = {
    "doi": "10.1590/0001-3765202420230001",
    "issn": "0001-3765",
    "isbn": "978-85-7811-079-6",
    "orcid": "0000-0002-1825-009X",
}

LENGTH_PROBLEM = N_(
    "The content of {element} has {length} characters, more than the {limit} "
    "accepted by Crossref in <{crossref_element}>"
)
LENGTH_ADVICE = N_(
    'Shorten "{value}" to at most {limit} characters, keeping in {element} '
    "only the data it identifies"
)
LENGTH_ADVICE_WITH_EXAMPLE = N_(
    'Shorten "{value}" to at most {limit} characters, keeping in {element} '
    "only the data it identifies. Example: {example}"
)
FORMAT_PROBLEM = N_(
    'The content "{value}" of {element} does not follow the format accepted by '
    "Crossref in <{crossref_element}> ({format})"
)
FORMAT_ADVICE = N_('Correct "{value}" following the format {format}. Example: {example}')
NAME_PROBLEM = N_(
    'The name "{value}" in {element} is not accepted by Crossref in '
    "<{crossref_element}>: it has question marks or numbers in a position "
    "that the format does not allow"
)
NAME_ADVICE = N_(
    'Keep in {element} only the name, without question marks, numbers, '
    'degrees or notes. Got: "{value}"'
)


# ---------------------------------------------------------------------------
# verificações
# ---------------------------------------------------------------------------


def has_valid_length(value, limit):
    return len(value) <= limit


def is_valid_name(value):
    return bool(NAME_PATTERN.fullmatch(value))


def is_valid_doi(value):
    return DOI_LENGTH[0] <= len(value) <= DOI_LENGTH[1] and bool(DOI_PATTERN.fullmatch(value))


def is_valid_issn(value):
    return ISSN_LENGTH[0] <= len(value) <= ISSN_LENGTH[1] and bool(ISSN_PATTERN.fullmatch(value))


def is_valid_isbn(value):
    return ISBN_LENGTH[0] <= len(value) <= ISBN_LENGTH[1] and bool(ISBN_PATTERN.fullmatch(value))


def without_prefix(value, prefix):
    """``value`` sem o prefixo de URL que o gerador tira (``prefix``)."""
    return prefix.sub("", value, count=1).strip("/")


def is_valid_reference_doi(value):
    return is_valid_doi(without_prefix(value, DOI_URL_PREFIX))


def is_valid_orcid(value):
    return bool(ORCID_PATTERN.fullmatch(without_prefix(value, ORCID_URL_PREFIX)))


def is_orcid_with_lowercase_x(value):
    """
    O ORCID segue o formato, mas termina em ``x`` minúsculo. Os demais
    problemas de formato são do ``article_contribs``.
    """
    orcid = without_prefix(value, ORCID_URL_PREFIX)
    return bool(ORCID_PATTERN.fullmatch(orcid.upper())) and not ORCID_PATTERN.fullmatch(orcid)


def is_doi_with_long_suffix(value):
    """
    O DOI segue o formato de ``article_doi``, mas o Crossref não o aceita
    (sufixo com mais de 200 caracteres).
    """
    return bool(ARTICLE_DOI_FORMAT.match(value)) and not is_valid_doi(value)


# ---------------------------------------------------------------------------
# resultados
# ---------------------------------------------------------------------------


def length_result(node, crossref_element, limit, error_level, example=None):
    """Resultado do tamanho do texto de ``node``; ``None`` se vazio."""
    value = node_text(node)
    if not value:
        return None
    return result(
        node,
        title=f"Crossref <{crossref_element}>",
        item=node.tag,
        sub_item=crossref_element,
        validation_type="length",
        is_valid=has_valid_length(value, limit),
        error_level=error_level,
        expected=f"at most {limit} characters",
        obtained=value,
        problem=LENGTH_PROBLEM,
        advice=LENGTH_ADVICE_WITH_EXAMPLE if example else LENGTH_ADVICE,
        params={
            "value": value,
            "length": len(value),
            "limit": limit,
            "crossref_element": crossref_element,
            "example": example,
        },
    )


def format_result(node, crossref_element, kind, is_valid, error_level):
    """Resultado do formato do texto de ``node``; ``None`` se vazio."""
    value = node_text(node)
    if not value:
        return None
    name = kind == "name"
    return result(
        node,
        title=f"Crossref <{crossref_element}>",
        item=node.tag,
        sub_item=crossref_element,
        validation_type="format",
        is_valid=is_valid(value),
        error_level=error_level,
        expected=FORMATS[kind],
        obtained=value,
        problem=NAME_PROBLEM if name else FORMAT_PROBLEM,
        advice=NAME_ADVICE if name else FORMAT_ADVICE,
        params={
            "value": value,
            "format": FORMATS[kind],
            "crossref_element": crossref_element,
            "example": EXAMPLES.get(kind),
        },
    )


def _length_results(container, items, error_level):
    for xpath, crossref_element, limit, *example in items:
        for node in container.xpath(xpath):
            yield length_result(
                node, crossref_element, limit, error_level, example[0] if example else None
            )


# ---------------------------------------------------------------------------
# validações
# ---------------------------------------------------------------------------


def validate_crossref_front_length(xmltree, rules=None):
    """
    Tamanho do título do periódico e de volume, número e páginas do
    ``<article-meta>``, que vão para ``journal_metadata`` e
    ``journal_issue``/``journal_article``.
    """
    rules = {**DEFAULT_RULES, **(rules or {})}
    root = next(documents(xmltree))
    yield from _length_results(root, FRONT_LENGTHS, rules["crossref_length_error_level"])


def validate_crossref_contrib_length(xmltree, rules=None):
    """Tamanho dos nomes dos autores (``person_name``, ``organization``)."""
    rules = {**DEFAULT_RULES, **(rules or {})}
    for doc in documents(xmltree):
        meta = metadata(doc)
        if meta is None:
            continue
        for contrib in meta.xpath(CONTRIB_XPATH):
            yield from _length_results(
                contrib,
                [(*item, None) for item in CONTRIB_LENGTHS],
                rules["crossref_length_error_level"],
            )


def validate_crossref_contrib_name_format(xmltree, rules=None):
    """``<surname>`` e ``<given-names>`` seguem o padrão de nome do Crossref."""
    rules = {**DEFAULT_RULES, **(rules or {})}
    for doc in documents(xmltree):
        meta = metadata(doc)
        if meta is None:
            continue
        for contrib in meta.xpath(CONTRIB_XPATH):
            for xpath, crossref_element in (
                ("name/surname", "surname"),
                ("name/given-names", "given_name"),
            ):
                for node in contrib.xpath(xpath):
                    # acima de NAME_MAX_LENGTH o tamanho já é acusado; evita o
                    # custo do padrão (quadrático) em textos muito longos
                    if len(node_text(node) or "") > NAME_MAX_LENGTH:
                        continue
                    yield format_result(
                        node,
                        crossref_element,
                        "name",
                        is_valid_name,
                        rules["crossref_format_error_level"],
                    )


def validate_crossref_orcid_format(xmltree, rules=None):
    """
    O ORCID vai para o depósito como ``https://orcid.org/<id>``; o último
    caractere tem de ser algarismo ou ``X`` maiúsculo. Só acusa o ``x``
    minúsculo: o restante do formato é conferido por ``article_contribs``.
    """
    rules = {**DEFAULT_RULES, **(rules or {})}
    for doc in documents(xmltree):
        meta = metadata(doc)
        if meta is None:
            continue
        for contrib in meta.xpath(CONTRIB_XPATH):
            for node in contrib.xpath(ORCID_XPATH):
                if not is_orcid_with_lowercase_x(node_text(node) or ""):
                    continue
                yield format_result(
                    node, "ORCID", "orcid", is_valid_orcid, rules["crossref_format_error_level"]
                )


def validate_crossref_doi_format(xmltree, rules=None):
    """
    DOI do artigo e de cada ``<sub-article>`` (``doi_data/doi``): o sufixo
    tem no máximo 200 caracteres. O restante do formato é conferido por
    ``article_doi``.
    """
    rules = {**DEFAULT_RULES, **(rules or {})}
    for doc in documents(xmltree):
        meta = metadata(doc)
        if meta is None:
            continue
        for node in meta.xpath(DOI_XPATH):
            if not is_doi_with_long_suffix(node_text(node) or ""):
                continue
            yield format_result(
                node, "doi", "doi", is_valid_doi, rules["crossref_format_error_level"]
            )


def validate_crossref_reference_length(xmltree, rules=None):
    """
    Tamanho de ``<edition>`` das referências. ``<volume>``, ``<issue>`` e
    ``<fpage>`` são conferidos por ``references``.
    """
    rules = {**DEFAULT_RULES, **(rules or {})}
    for doc in documents(xmltree):
        for citation in own(doc, REFERENCE_XPATH):
            yield from _length_results(
                citation, REFERENCE_LENGTHS, rules["crossref_reference_error_level"]
            )


def validate_crossref_reference_format(xmltree, rules=None):
    """
    DOI (sem ``https://doi.org/``, que o gerador tira), ISSN e ISBN das
    referências.
    """
    rules = {**DEFAULT_RULES, **(rules or {})}
    error_level = rules["crossref_reference_error_level"]
    for doc in documents(xmltree):
        for citation in own(doc, REFERENCE_XPATH):
            for node in citation.xpath('pub-id[@pub-id-type="doi"]'):
                yield format_result(node, "doi", "doi", is_valid_reference_doi, error_level)
            for node in citation.xpath("issn"):
                yield format_result(node, "issn", "issn", is_valid_issn, error_level)
            for node in citation.xpath("isbn"):
                yield format_result(node, "isbn", "isbn", is_valid_isbn, error_level)


class XMLCrossrefValidation:
    """Confere os valores do XML que o depósito de DOI no Crossref restringe."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        for validate in (
            validate_crossref_front_length,
            validate_crossref_contrib_length,
            validate_crossref_contrib_name_format,
            validate_crossref_orcid_format,
            validate_crossref_doi_format,
            validate_crossref_reference_length,
            validate_crossref_reference_format,
        ):
            for item in validate(self.xmltree, self.params):
                if item:
                    yield item
