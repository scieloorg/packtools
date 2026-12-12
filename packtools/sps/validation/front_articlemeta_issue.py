"""
Validação da faixa bibliográfica de ``<article-meta>`` (SPS 1.10):
``<volume>``, ``<issue>``, ``<supplement>`` e paginação (``<fpage>``,
``<lpage>``, ``<elocation-id>``).

Cada ``<issue>`` recebe um só resultado de formato: um valor como
"Suppl. 1" é informado uma vez, com a forma esperada ("suppl 1"), e não
como pontuação, maiúscula, nomenclatura e formato separadamente.
"""

import re

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.utils import CROSSREF_MAX_LENGTH
from packtools.sps.validation.xml_node import node_text, root_of, start_tag

DEFAULT_RULES = {
    "volume_format_error_level": "CRITICAL",
    "number_format_error_level": "CRITICAL",
    "issue_format_error_level": "CRITICAL",
    "issue_element_uniqueness_error_level": "ERROR",
    "no_supplement_element_error_level": "CRITICAL",
    "expected_issues_error_level": "CRITICAL",
    "pagination_error_level": "CRITICAL",
    "crossref_max_length_error_level": "CRITICAL",
    "journal_data": None,
}

ISSUE_FORMS = "4, 4 suppl 1, suppl 1, spe1"

SUPPLEMENT_TERMS = ("suppl", "supl", "supp", "sup", "supplement", "s")
SPECIAL_TERMS = ("spe", "esp", "nesp", "nspe", "especial", "noesp")

LEADING_ZERO_DIGITS = re.compile(r"(?:(?<=\D)|^)(0\d+)")
DOUBLE_NUMBER = re.compile(r"([1-9][0-9]*)-([1-9][0-9]*)")


def parse_issue_value(issue):
    """
    Interpreta o conteúdo de ``<issue>`` tolerando maiúsculas, pontuação,
    zeros à esquerda, falta de espaços e variantes de suplemento e número
    especial.

    Returns
    -------
    dict com "number", "kind" ("suppl", "spe" ou None) e "value", ou None
    se o conteúdo não for reconhecido.
    """
    text = re.sub(r"[^0-9a-z]+", " ", (issue or "").lower())
    text = re.sub(r"(?<=[0-9])(?=[a-z])|(?<=[a-z])(?=[0-9])", " ", text)
    tokens = []
    for token in text.split():
        if token in SUPPLEMENT_TERMS:
            tokens.append("suppl")
        elif token in SPECIAL_TERMS:
            tokens.append("spe")
        elif token.isdigit():
            tokens.append(str(int(token)))
        else:
            return None

    shape = tuple("N" if t.isdigit() else t for t in tokens)
    numbers = [t for t in tokens if t.isdigit()]
    shapes = {
        ("N",): (0, None, None),
        ("N", "suppl", "N"): (0, "suppl", 1),
        ("suppl", "N"): (None, "suppl", 0),
        ("N", "suppl"): (0, "suppl", None),
        ("suppl",): (None, "suppl", None),
        ("spe", "N"): (None, "spe", 0),
        ("N", "spe", "N"): (0, "spe", 1),
        ("N", "spe"): (0, "spe", None),
        ("spe",): (None, "spe", None),
    }
    if shape not in shapes:
        return None
    number_index, kind, value_index = shapes[shape]
    return {
        "number": numbers[number_index] if number_index is not None else None,
        "kind": kind,
        "value": numbers[value_index] if value_index is not None else None,
    }


def format_issue_value(parsed):
    """
    Retorna o conteúdo de ``<issue>`` na forma do SPS 1.10 ("4",
    "4 suppl 1", "suppl 1" ou "spe1"), ou None se falta o número do
    suplemento ou do número especial.
    """
    number, kind, value = parsed["number"], parsed["kind"], parsed["value"]
    if kind and not value:
        return None
    if kind == "spe":
        return f"spe{value}"
    if kind == "suppl":
        return f"{number} suppl {value}" if number else f"suppl {value}"
    return number


def is_consecutive_double_number(value):
    """Dois números consecutivos unidos por hífen, como "5-6"."""
    match = DOUBLE_NUMBER.fullmatch(value)
    return bool(match) and int(match.group(2)) == int(match.group(1)) + 1


def remove_leading_zeros(value):
    """Remove zeros à esquerda de cada sequência de dígitos: "01a" -> "1a"."""
    return LEADING_ZERO_DIGITS.sub(lambda m: str(int(m.group(1))), value)


def issue_number_and_supplement(issue, supplement=None):
    """
    Retorna (number, supplement) de ``<issue>`` para comparar com os
    fascículos cadastrados: "4 suppl 1" -> ("4", "1"), "4 suppl" ->
    ("4", "0"), "spe1" -> ("spe1", None). ``supplement`` (o conteúdo de
    ``<supplement>``, se houver) prevalece.
    """
    number = suppl = None
    parsed = parse_issue_value(issue)
    if parsed and parsed["kind"] == "spe":
        number = f"spe{parsed['value'] or ''}"
    elif parsed:
        number = parsed["number"]
        if parsed["kind"] == "suppl":
            suppl = parsed["value"] or "0"
    elif issue:
        number = issue
    return number, supplement or suppl


# ---------------------------------------------------------------------------
# <volume>
# ---------------------------------------------------------------------------


def validate_volume_format(volume, rules):
    """
    ``<volume>``: letras e números, sem zero à esquerda e diferente de zero.
    """
    value = node_text(volume)
    if not value:
        return None
    expected = value
    problem = advice = None
    if not value.isalnum():
        expected = "letters and numbers"
        problem = N_('The content "{value}" of {element} has characters other than letters and numbers')
        advice = N_("Keep only the volume number in {element}, without punctuation or spaces. Example: <volume>12</volume>")
    elif value.isdigit() and int(value) == 0:
        expected = "volume number other than 0"
        problem = N_('The content "{value}" of {element} is not a valid volume number')
        advice = N_('Replace "{value}" with the volume number. Zero is not a valid volume')
    elif remove_leading_zeros(value) != value:
        expected = remove_leading_zeros(value)
        problem = N_('The content "{value}" of {element} has leading zeros')
        advice = N_('Replace "{value}" with "{expected}"')
    return result(
        volume,
        title="issue volume format",
        item="volume",
        validation_type="format",
        is_valid=problem is None,
        error_level=rules["volume_format_error_level"],
        problem=problem,
        advice=advice,
        params={"value": value, "expected": expected},
        expected=expected,
        obtained=value,
    )


# ---------------------------------------------------------------------------
# <issue>
# ---------------------------------------------------------------------------


def _check_issue(value):
    """
    Retorna (is_valid, expected, problem, advice, error_level_key) para o
    conteúdo de ``<issue>``.
    """
    if is_consecutive_double_number(value):
        return True, value, None, None, "number_format_error_level"
    parsed = parse_issue_value(value)
    if parsed is None:
        # número não numérico, como "4a"
        expected = remove_leading_zeros(value.lower())
        if expected.isalnum() and expected == value:
            return True, value, None, None, "number_format_error_level"
        if expected.isalnum():
            return (
                False,
                expected,
                N_('The content "{value}" of {element} does not follow the SPS format'),
                N_('Replace "{value}" with "{expected}"'),
                "number_format_error_level",
            )
        return (
            False,
            ISSUE_FORMS,
            N_('The content "{value}" of {element} is not an issue number, supplement or special issue in the SPS format'),
            N_('Use only lowercase letters and numbers, without punctuation, in one of the forms: "4" (issue number), "4 suppl 1" (supplement of issue 4), "suppl 1" (supplement of the volume) or "spe1" (special issue)'),
            "issue_format_error_level",
        )

    if not parsed["kind"]:
        if parsed["number"] == "0":
            return (
                False,
                "issue number other than 0",
                N_('The content "{value}" of {element} is not a valid issue number'),
                N_('Replace "{value}" with the issue number. If the document has no issue number, remove {element}'),
                "number_format_error_level",
            )
        expected = parsed["number"]
        return (
            expected == value,
            expected,
            N_('The content "{value}" of {element} does not follow the SPS format'),
            N_('Replace "{value}" with "{expected}"'),
            "number_format_error_level",
        )

    expected = format_issue_value(parsed)
    if not expected:
        if parsed["kind"] == "spe":
            expected = "speN"
        elif parsed["number"]:
            expected = f"{parsed['number']} suppl N"
        else:
            expected = "suppl N"
        return (
            False,
            expected,
            N_('{element} does not have the number of the supplement or special issue'),
            N_('Add the number of the supplement or special issue in {element}, in the form "{expected}", where N is the number'),
            "issue_format_error_level",
        )
    if parsed["kind"] == "spe" and parsed["number"]:
        return (
            False,
            expected,
            N_('The content "{value}" of {element} has the issue number {number} together with a special issue, which SPS does not provide for'),
            N_('Remove the issue number {number} and replace "{value}" with "{expected}"'),
            "issue_format_error_level",
        )
    return (
        expected == value,
        expected,
        N_('The content "{value}" of {element} does not follow the SPS format'),
        N_('Replace "{value}" with "{expected}"'),
        "issue_format_error_level",
    )


def validate_issue_format(issue, rules):
    """
    ``<issue>``: número ("4"), suplemento ("4 suppl 1", "suppl 1") ou número
    especial ("spe1"), em minúsculas, sem pontuação e sem zero à esquerda.
    Exceção: número duplo consecutivo ("5-6").
    """
    value = node_text(issue)
    if not value:
        return None
    is_valid, expected, problem, advice, level = _check_issue(value)
    parsed = parse_issue_value(value) or {}
    return result(
        issue,
        title="issue format",
        item="issue",
        validation_type="format",
        is_valid=is_valid,
        error_level=rules[level],
        problem=problem,
        advice=advice,
        params={
            "value": value,
            "expected": expected,
            "number": parsed.get("number"),
        },
        expected=expected,
        obtained=value,
    )


def validate_issue_occurs_once(article_meta, rules):
    """``<article-meta>`` tem no máximo um ``<issue>``."""
    yield from checks.at_most_one(
        article_meta,
        "issue",
        rules["issue_element_uniqueness_error_level"],
        title="issue element uniqueness",
    )


def validate_article_meta_has_no_supplement(article_meta, rules):
    """
    ``<supplement>`` não é usado em ``<article-meta>``: o suplemento é
    identificado em ``<issue>``.
    """
    yield from checks.forbidden(
        article_meta,
        "supplement",
        rules["no_supplement_element_error_level"],
        title="supplement element not allowed",
        advice=N_('Remove {element} from {container} and identify the supplement in <issue>. Example: <issue>4 suppl 1</issue>'),
    )


# ---------------------------------------------------------------------------
# fascículo cadastrado
# ---------------------------------------------------------------------------


def _issue_label(issue):
    parts = [
        f"{name} {issue.get(key)}"
        for key, name in (("volume", "volume"), ("number", "number"), ("supplement", "supplement"))
        if issue.get(key)
    ]
    return ", ".join(parts) or "-"


def _normalized(issue):
    """
    (volume, number, supplement) sem espaços nas pontas e sem zeros à
    esquerda, para comparar o XML e o cadastro com o mesmo critério: "01" e
    "1" são o mesmo número (o formato de ``<issue>`` é verificado à parte).
    """
    values = []
    for key in ("volume", "number", "supplement"):
        value = issue.get(key)
        value = remove_leading_zeros(str(value).strip()) if value is not None else ""
        values.append(value or None)
    return tuple(values)


def validate_issue_is_registered(article_meta, rules):
    """
    O fascículo (``<volume>``, ``<issue>``) deve estar entre os cadastrados
    para o periódico (``journal_data["issues"]``). Sem a lista, não há
    resultado.
    """
    registered = (rules.get("journal_data") or {}).get("issues")
    if not registered:
        return None
    volume = article_meta.find("volume")
    issue = article_meta.find("issue")
    supplement = article_meta.find("supplement")
    number, suppl = issue_number_and_supplement(node_text(issue), node_text(supplement))
    obtained = {"volume": node_text(volume), "number": number, "supplement": suppl}
    is_valid = _normalized(obtained) in {_normalized(item) for item in registered}
    node = next((n for n in (issue, volume) if n is not None), article_meta)
    return result(
        node,
        title="registered issue",
        item="volume, number, supplement",
        validation_type="value in list",
        is_valid=is_valid,
        error_level=rules["expected_issues_error_level"],
        problem=N_("The issue identified by <volume> and <issue> ({issue}) is not registered for this journal"),
        advice=N_("Check the content of <volume> and <issue>. The registered issues are: {registered}"),
        params={
            "issue": _issue_label(obtained),
            "registered": "; ".join(_issue_label(item) for item in registered),
        },
        expected=registered,
        obtained=obtained,
        related=[n for n in (volume, issue) if n is not None and n is not node],
    )


# ---------------------------------------------------------------------------
# paginação
# ---------------------------------------------------------------------------


def validate_article_meta_has_pagination(article_meta, rules):
    """
    O artigo deve ter ``<elocation-id>`` ou ``<fpage>`` e ``<lpage>``. Sem
    ``<volume>`` e ``<issue>`` (ahead of print), a paginação não é exigida.
    """
    elocation = article_meta.find("elocation-id")
    fpage = article_meta.find("fpage")
    lpage = article_meta.find("lpage")
    has = {
        "elocation": bool(node_text(elocation)),
        "fpage": bool(node_text(fpage)),
        "lpage": bool(node_text(lpage)),
    }
    in_issue = bool(node_text(article_meta.find("volume")) or node_text(article_meta.find("issue")))

    node, problem, advice = article_meta, None, None
    if has["elocation"] or (has["fpage"] and has["lpage"]):
        pass
    elif has["fpage"]:
        node = fpage
        problem = N_("{element} has no corresponding <lpage>")
        advice = N_("Add the last page after {element}. Example: <fpage>12</fpage><lpage>20</lpage>")
    elif has["lpage"]:
        node = lpage
        problem = N_("{element} has no corresponding <fpage>")
        advice = N_("Add the first page before {element}. Example: <fpage>12</fpage><lpage>20</lpage>")
    elif in_issue:
        problem = N_("{element} has neither <elocation-id> nor <fpage> and <lpage>")
        advice = N_("Add the electronic location of the article (<elocation-id>e123</elocation-id>) or its first and last pages (<fpage>12</fpage><lpage>20</lpage>)")

    return result(
        node,
        title="Pagination",
        item="elocation-id | fpage / lpage",
        sub_item="elocation-id | fpage / lpage",
        validation_type="match",
        is_valid=problem is None,
        error_level=rules["pagination_error_level"],
        problem=problem,
        advice=advice,
        expected="elocation-id or fpage and lpage",
        obtained=", ".join(
            start_tag(n) for n in (elocation, fpage, lpage) if n is not None
        ) or None,
        related=[n for n in (elocation, fpage, lpage) if n is not None and n is not node],
    )


# ---------------------------------------------------------------------------
# limite do Crossref
# ---------------------------------------------------------------------------


def validate_crossref_max_length(article_meta, rules):
    """
    ``<volume>``, ``<issue>``, ``<fpage>`` e ``<lpage>`` não podem exceder o
    tamanho aceito pelo Crossref no depósito do DOI.
    """
    for name in ("volume", "issue", "fpage", "lpage"):
        for node in article_meta.findall(name):
            value = node_text(node)
            if not value or len(value) <= CROSSREF_MAX_LENGTH:
                continue
            yield result(
                node,
                title="max length",
                item="article-meta",
                sub_item=name,
                validation_type="format",
                is_valid=False,
                error_level=rules["crossref_max_length_error_level"],
                problem=N_("{element} has {length} characters, but Crossref accepts at most {max_length}"),
                advice=N_("Shorten the content of {element} to at most {max_length} characters"),
                params={
                    "length": len(value),
                    "max_length": CROSSREF_MAX_LENGTH,
                    "name": name,
                },
                expected=f"<{name}> with at most {CROSSREF_MAX_LENGTH} characters",
                obtained=value,
            )


def _article_meta(xml_tree):
    return root_of(xml_tree).find("front/article-meta")


class IssueValidation:
    """Valida ``<volume>``, ``<issue>`` e ``<supplement>`` de ``<article-meta>``."""

    def __init__(self, xml_tree, params=None):
        self.xml_tree = xml_tree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        article_meta = _article_meta(self.xml_tree)
        if article_meta is None:
            return
        rules = self.params
        for volume in article_meta.findall("volume"):
            yield validate_volume_format(volume, rules)
        for issue in article_meta.findall("issue"):
            yield validate_issue_format(issue, rules)
        yield from validate_issue_occurs_once(article_meta, rules)
        yield from validate_article_meta_has_no_supplement(article_meta, rules)
        yield validate_issue_is_registered(article_meta, rules)
        yield from validate_crossref_max_length(article_meta, rules)


class PaginationValidation:
    """Valida a paginação de ``<article-meta>``."""

    def __init__(self, xml_tree, params=None):
        self.xml_tree = xml_tree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        article_meta = _article_meta(self.xml_tree)
        if article_meta is None:
            return None
        return validate_article_meta_has_pagination(article_meta, self.params)
