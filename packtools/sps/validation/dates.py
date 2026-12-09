"""
Validação de ``<pub-date>`` (SPS 1.10) e das partes de uma data.

- ``<pub-date date-type="pub">`` (com ``<day>``, ``<month>`` e ``<year>``) e
  ``<pub-date date-type="collection">`` (com ``<year>`` e sem ``<day>``) no
  artigo, no máximo uma de cada tipo por documento;
- ``@publication-format="electronic"``;
- formato de ``<day>``, ``<month>`` e ``<year>`` e data existente;
- data de publicação no máximo ``pub_date_future_tolerance_days`` dias depois
  de hoje e no máximo ``pub_date_past_collection_tolerance_months`` meses
  antes do ano do fascículo; ano do fascículo no máximo no ano seguinte.

As datas de ``<history>`` são validadas em ``history.py``, que usa
``validate_date_parts_format_and_value`` e ``date_value`` deste módulo.
"""

import re
from datetime import date, timedelta

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import documents, metadata, node_text, root_of, start_tag

DEFAULT_RULES = {
    "day_format_error_level": "CRITICAL",
    "month_format_error_level": "CRITICAL",
    "year_format_error_level": "CRITICAL",
    "year_value_error_level": "CRITICAL",
    "day_value_error_level": "ERROR",
    "month_value_error_level": "ERROR",
    "pub_date_presence_error_level": "CRITICAL",
    "collection_date_presence_error_level": "CRITICAL",
    "publication_format_error_level": "CRITICAL",
    "pub_date_required_elements_error_level": "CRITICAL",
    "collection_date_year_error_level": "CRITICAL",
    "collection_date_day_error_level": "ERROR",
    "pub_date_uniqueness_error_level": "ERROR",
    "pub_date_future_error_level": "CRITICAL",
    "pub_date_past_collection_error_level": "CRITICAL",
    "pub_date_future_tolerance_days": 7,
    "pub_date_past_collection_tolerance_months": 12,
    "today": None,
}

PARTS = (
    ("year", re.compile(r"\d{4}"), "YYYY", "2024"),
    ("month", re.compile(r"\d{2}"), "MM", "03"),
    ("day", re.compile(r"\d{2}"), "DD", "15"),
)


def today(rules):
    """``rules["today"]`` (``date`` ou ISO) ou a data de hoje."""
    value = rules.get("today")
    if isinstance(value, str):
        return date.fromisoformat(value)
    return value or date.today()


def pub_date_type(node):
    """``pub`` ou ``collection`` (aceita o antigo ``@pub-type``)."""
    if node.get("date-type"):
        return node.get("date-type")
    return "pub" if node.get("pub-type") == "epub" else "collection"


def pub_dates(document, date_type):
    meta = metadata(document)
    if meta is None:
        return []
    return [node for node in meta.findall("pub-date") if pub_date_type(node) == date_type]


def date_value(node):
    """
    A data de ``node`` (``<pub-date>`` ou ``<date>``) se tem dia, mês e ano
    válidos; senão ``None``.
    """
    if node is None:
        return None
    try:
        return date(*(int(node_text(node.find(name))) for name, *_ in PARTS))
    except (TypeError, ValueError):
        return None


def year_value(node):
    """
    O ano de ``<year>`` de ``node`` se tem 4 dígitos e existe (de 0001 a
    9999); senão ``None``.
    """
    text = node_text(node.find("year")) if node is not None else None
    if not text or not PARTS[0][1].fullmatch(text) or int(text) < 1:
        return None
    return int(text)


def publication_date(document):
    """
    A data completa de ``<pub-date date-type="pub">`` do documento ou, na
    falta, a do artigo.
    """
    for doc in (document, root_of(document.getroottree())):
        for node in pub_dates(doc, "pub"):
            value = date_value(node)
            if value:
                return value
    return None


def validate_date_parts_format_and_value(node, rules):
    """
    Formato de ``<day>`` (DD), ``<month>`` (MM) e ``<year>`` (YYYY) de
    ``node`` (aponta todas as partes fora do formato) e, se o formato está
    certo, se a data existe (sem ano 0000, mês 00, dia 00 ou 31/02, por
    exemplo). A presença das partes é verificada à parte.
    """
    values = {}
    format_errors = False
    for name, pattern, expected_format, example in PARTS:
        part = node.find(name)
        if part is None:
            continue
        response = checks.valid_format(
            part,
            None,
            pattern.fullmatch,
            rules[f"{name}_format_error_level"],
            expected_format=expected_format,
            example=example,
            title=f"{name} format",
        )
        if response is None:
            continue
        yield response
        if response["response"] != "OK":
            # aponta o formato de todas as partes antes de parar
            format_errors = True
            continue
        values[name] = (part, int(node_text(part)))

    if format_errors or "year" not in values:
        return
    year_node, year = values["year"]
    if year < 1:
        yield result(
            year_node,
            title="year value",
            item=node.tag,
            sub_item="year",
            validation_type="value",
            is_valid=False,
            error_level=rules["year_value_error_level"],
            expected="0001 to 9999",
            obtained=node_text(year_node),
            problem=N_('The year "{value}" of {date} does not exist'),
            advice=N_("Correct <year> of {date} with the year with 4 digits. Example: 2024"),
            params={"value": node_text(year_node), "date": start_tag(node)},
            related=[node],
        )
        return
    if "month" not in values:
        return
    month_node, month = values["month"]
    if not 1 <= month <= 12:
        yield result(
            month_node,
            title="month value",
            item=node.tag,
            sub_item="month",
            validation_type="value",
            is_valid=False,
            error_level=rules["month_value_error_level"],
            expected="01 to 12",
            obtained=node_text(month_node),
            problem=N_('The month "{value}" of {date} does not exist'),
            advice=N_("Correct <month> of {date} with a number from 01 to 12"),
            params={"value": node_text(month_node), "date": start_tag(node)},
            related=[node],
        )
        return
    if "day" not in values:
        return
    day_node, day = values["day"]
    try:
        date(year, month, day)
        is_valid = True
    except ValueError:
        is_valid = False
    yield result(
        day_node,
        title="day value",
        item=node.tag,
        sub_item="day",
        validation_type="value",
        is_valid=is_valid,
        error_level=rules["day_value_error_level"],
        expected=f"valid day of {year}-{month:02d}",
        obtained=node_text(day_node),
        problem=N_('The day "{value}" of {date} does not exist in {month}/{year}'),
        advice=N_("Correct <day> of {date} with a day that exists in {month}/{year}"),
        params={
            "value": node_text(day_node),
            "date": start_tag(node),
            "month": f"{month:02d}",
            "year": year,
        },
        related=[node],
    )


def _meta(article):
    meta = metadata(article)
    return article if meta is None else meta


def validate_document_has_pub_date_pub(article, rules):
    """O artigo deve ter ``<pub-date date-type="pub">``."""
    return checks.required_element(
        _meta(article),
        "pub-date[@date-type='pub' or @pub-type='epub']",
        rules["pub_date_presence_error_level"],
        title="pub-date pub presence",
        item="pub-date",
        sub_item="pub",
        expected='<pub-date date-type="pub">',
        problem=N_('{element} does not have the publication date of the document (<pub-date date-type="pub">)'),
        advice=N_('Add <pub-date publication-format="electronic" date-type="pub"> with <day>, <month> and <year>'),
    )


def validate_document_has_pub_date_collection(article, rules):
    """O artigo deve ter ``<pub-date date-type="collection">``."""
    return checks.required_element(
        _meta(article),
        "pub-date[@date-type='collection' or @pub-type='epub-ppub' or @pub-type='collection']",
        rules["collection_date_presence_error_level"],
        title="pub-date collection presence",
        item="pub-date",
        sub_item="collection",
        expected='<pub-date date-type="collection">',
        problem=N_('{element} does not have the date of the issue (<pub-date date-type="collection">)'),
        advice=N_('Add <pub-date publication-format="electronic" date-type="collection"> with <year>'),
    )


def validate_pub_date_type_is_unique(nodes, date_type, rules):
    """No máximo um ``<pub-date>`` de cada tipo (``nodes``: os do tipo)."""
    for extra in nodes[1:]:
        yield result(
            extra,
            title=f"pub-date {date_type} uniqueness",
            item="pub-date",
            sub_item=date_type,
            validation_type="uniqueness",
            is_valid=False,
            error_level=rules["pub_date_uniqueness_error_level"],
            expected=f'at most one <pub-date date-type="{date_type}">',
            obtained=len(nodes),
            problem=N_('There is more than one <pub-date date-type="{date_type}"> (lines {lines}); only one is allowed'),
            advice=N_('Keep only one <pub-date date-type="{date_type}"> and remove the others'),
            params={
                "date_type": date_type,
                "lines": ", ".join(str(node.sourceline) for node in nodes),
            },
            related=[nodes[0]],
        )


def validate_pub_date_publication_format_is_allowed(node, rules):
    """``@publication-format`` de ``<pub-date>`` deve ser ``electronic``."""
    return checks.allowed_value(
        node,
        "publication-format",
        ["electronic"],
        rules["publication_format_error_level"],
        title="pub-date publication-format",
    )


def validate_pub_date_pub_has_day_month_year(node, rules):
    """``<pub-date date-type="pub">``: dia, mês e ano."""
    for name in ("day", "month", "year"):
        yield checks.required_element(
            node,
            name,
            rules["pub_date_required_elements_error_level"],
            title=f"pub-date pub {name}",
            item="pub-date",
            sub_item="pub",
        )


def validate_pub_date_collection_has_year(node, rules):
    """``<pub-date date-type="collection">`` deve ter ``<year>``."""
    return checks.required_element(
        node,
        "year",
        rules["collection_date_year_error_level"],
        title="pub-date collection year",
        item="pub-date",
        sub_item="collection",
    )


def validate_pub_date_collection_has_no_day(node, rules):
    """``<pub-date date-type="collection">`` não tem ``<day>``."""
    yield from checks.forbidden(
        node,
        "day",
        rules["collection_date_day_error_level"],
        title="pub-date collection day",
    )


def validate_pub_date_collection_year_limit(node, rules, current):
    """O ano do fascículo vai no máximo até o ano seguinte ao atual."""
    year = year_value(node)
    if year:
        limit = current.year + 1
        yield result(
            node.find("year"),
            title="year value",
            item="pub-date",
            sub_item="collection",
            validation_type="value",
            is_valid=year <= limit,
            error_level=rules["year_value_error_level"],
            expected=f"year until {limit}",
            obtained=node_text(node.find("year")),
            problem=N_("The year {year} of the issue is later than {limit}"),
            advice=N_("Check the year of the issue in {date}: it can be at most the next year ({limit})"),
            params={"year": node_text(node.find("year")), "limit": limit, "date": start_tag(node)},
        )


def validate_pub_date_pub_is_not_in_future(pub, rules, current):
    """A data de publicação não pode ser futura (com tolerância)."""
    pub_date = date_value(pub)
    if not pub_date:
        return None
    days = rules["pub_date_future_tolerance_days"]
    limit = current + timedelta(days=days)
    return result(
        pub,
        title="pub-date pub not in future",
        item="pub-date",
        sub_item="pub",
        validation_type="value",
        is_valid=pub_date <= limit,
        error_level=rules["pub_date_future_error_level"],
        expected=f"until {limit.isoformat()}",
        obtained=pub_date.isoformat(),
        problem=N_("The publication date {date} is later than {limit} (today, {today}, plus {days} days)"),
        advice=N_("Check <day>, <month> and <year> of {element}: a document with a future publication date is not shown on the website"),
        params={
            "date": pub_date.isoformat(),
            "limit": limit.isoformat(),
            "today": current.isoformat(),
            "days": days,
        },
    )


def validate_pub_date_pub_is_not_too_far_before_collection(pub, collection, rules):
    """A data de publicação não pode ser muito anterior ao ano do fascículo."""
    pub_date = date_value(pub)
    # ano inválido (ex.: 0000) é apontado em validate_date_parts_format_and_value
    year = year_value(collection)
    if not pub_date or not year:
        return None
    months = rules["pub_date_past_collection_tolerance_months"]
    try:
        earliest = date(year, 1, 1) - timedelta(days=30 * months)
    except OverflowError:
        earliest = date.min
    return result(
        pub,
        title="pub-date pub not too far before collection",
        item="pub-date",
        sub_item="pub",
        validation_type="value",
        is_valid=pub_date >= earliest,
        error_level=rules["pub_date_past_collection_error_level"],
        expected=f"from {earliest.isoformat()}",
        obtained=pub_date.isoformat(),
        problem=N_('The publication date {date} is more than {months} months before the year of the issue ({year}, in <pub-date date-type="collection">)'),
        advice=N_('Check the publication date in {element} and the year of the issue in <pub-date date-type="collection">: one of them may be wrong'),
        params={"date": pub_date.isoformat(), "months": months, "year": node_text(collection.find("year"))},
        related=[collection],
    )


def validate_document_pub_dates(document, rules, current):
    """``<pub-date>`` de um documento (artigo ou ``<sub-article>``)."""
    meta = metadata(document)
    is_article = document.tag == "article"
    if is_article:
        yield validate_document_has_pub_date_pub(document, rules)
        yield validate_document_has_pub_date_collection(document, rules)
    if meta is None:
        return
    nodes = meta.findall("pub-date")
    pub = [node for node in nodes if pub_date_type(node) == "pub"]
    collection = [node for node in nodes if pub_date_type(node) == "collection"]

    for node in nodes:
        yield validate_pub_date_publication_format_is_allowed(node, rules)
    yield from validate_pub_date_type_is_unique(pub, "pub", rules)
    yield from validate_pub_date_type_is_unique(collection, "collection", rules)
    if pub:
        yield from validate_pub_date_pub_has_day_month_year(pub[0], rules)
    if collection:
        yield validate_pub_date_collection_has_year(collection[0], rules)
        yield from validate_pub_date_collection_has_no_day(collection[0], rules)
        yield from validate_pub_date_collection_year_limit(collection[0], rules, current)
    for node in nodes:
        yield from validate_date_parts_format_and_value(node, rules)
    if is_article and pub:
        yield validate_pub_date_pub_is_not_in_future(pub[0], rules, current)
        yield validate_pub_date_pub_is_not_too_far_before_collection(
            pub[0], collection[0] if collection else None, rules
        )


class FulltextDatesValidation:
    """Valida os ``<pub-date>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, node, params=None):
        self.xmltree = node
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        current = today(self.params)
        for document in documents(self.xmltree):
            for response in validate_document_pub_dates(document, self.params, current):
                if response:
                    yield response
