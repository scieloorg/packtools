"""
Validação de ``<history>`` e de suas ``<date>`` (SPS 1.10).

Em cada documento (``<article-meta>`` do artigo e ``<front-stub>`` de cada
``<sub-article>``/``<response>``):

- no máximo um ``<history>``;
- ``@date-type`` presente, com valor permitido e sem repetição (exceto os
  de ``review_round_events``: cada rodada de revisão tem seu
  ``rev-request``/``rev-recd``);
- ``<year>`` em toda data; dia, mês e ano nas datas de
  ``complete_date_required_types``; formato das partes e data existente
  (``dates.validate_date_parts_format_and_value``);
- datas obrigatórias: as de ``date_list`` com ``required`` (exceto nos tipos
  de documento isentos), ``required_events``, a do tipo de documento
  (``required_history_events_for_article_type``) e as exigidas por
  ``<related-article>`` (``required_history_events_for_related_article_type``).
  Uma tradução sem ``<history>`` usa as datas do original e não é cobrada;
- datas anteriores à publicação (``pre_pub_ordered_events``) até a data de
  publicação; as demais até a data limite (``limit_date`` ou hoje mais
  ``limit_date_tolerance_days`` dias);
- eventos em ordem cronológica (``pre_pub_ordered_events`` seguido de
  ``pos_pub_ordered_events``); as rodadas de revisão
  (``review_round_events``, na ordem do XML) seguem uma após a outra.

``<pub-date>`` é validado em ``dates.py``.
"""

from datetime import date, timedelta

from packtools.sps.validation import checks
from packtools.sps.validation.dates import (
    DEFAULT_RULES as DATE_RULES,
    date_value,
    publication_date,
    today,
    validate_date_parts_format_and_value,
)
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    article_type,
    documents,
    is_translation,
    metadata,
)

# valores de @date-type segundo SPS 1.10
ALLOWED_DATE_TYPES = [
    "received",
    "accepted",
    "corrected",
    "expression-of-concern",
    "pub",
    "preprint",
    "resubmitted",
    "retracted",
    "rev-recd",
    "rev-request",
    "reviewer-report-received",
]

# tipos de data que exigem dia, mês e ano
COMPLETE_DATE_REQUIRED_TYPES = [
    "received",
    "accepted",
    "corrected",
    "retracted",
    "expression-of-concern",
]

# tipos de documento sem as datas obrigatórias de date_list
EXEMPT_ARTICLE_TYPES = [
    "correction",
    "retraction",
    "partial-retraction",
    "addendum",
    "expression-of-concern",
    "reviewer-report",
    "editorial",
    "letter",
    "article-commentary",
    "reply",
    "clinical-instruction",
    "obituary",
    "other",
]

# níveis que, sem valor próprio, assumem rules["error_level"]
HISTORY_LEVELS = (
    "history_uniqueness_error_level",
    "date_type_presence_error_level",
    "date_type_value_error_level",
    "date_type_uniqueness_error_level",
    "required_date_error_level",
    "complete_date_error_level",
    "year_presence_error_level",
)

DEFAULT_RULES = {
    **{key: value for key, value in DATE_RULES.items() if "format" in key or "value" in key},
    "history_uniqueness_error_level": "ERROR",
    "date_type_presence_error_level": "CRITICAL",
    "date_type_value_error_level": "CRITICAL",
    "date_type_uniqueness_error_level": "ERROR",
    "required_date_error_level": "CRITICAL",
    "missing_events_error_level": "CRITICAL",
    "complete_date_error_level": "CRITICAL",
    "year_presence_error_level": "CRITICAL",
    "limit_error_level": "CRITICAL",
    "history_order_error_level": "CRITICAL",
    "allowed_date_types": ALLOWED_DATE_TYPES,
    "complete_date_required_types": COMPLETE_DATE_REQUIRED_TYPES,
    "exempt_article_types": EXEMPT_ARTICLE_TYPES,
    "date_list": [
        {"type": "received", "required": True},
        {"type": "accepted", "required": True},
    ],
    "required_events": [],
    "required_history_events_for_article_type": {
        "reviewer-report": "reviewer-report-received",
    },
    "required_history_events_for_related_article_type": {
        "addendum": "corrected",
        "correction-forward": "corrected",
        "retraction-forward": "retracted",
        "partial-retraction": "retracted",
        "expression-of-concern": "expression-of-concern",
        "preprint": "preprint",
    },
    "pre_pub_ordered_events": [
        "preprint", "received", "rev-request", "rev-recd", "revised",
        "reviewer-report-received", "accepted",
    ],
    "pos_pub_ordered_events": [
        "pub", "resubmitted", "corrected", "expression-of-concern", "retracted",
    ],
    # eventos que se repetem a cada rodada de revisão, na ordem da rodada
    "review_round_events": ["rev-request", "rev-recd"],
    "limit_date": None,
    "limit_date_tolerance_days": 60,
    "today": None,
}

DATE_EXAMPLE = '<date date-type="{date_type}"><day>15</day><month>03</month><year>2024</year></date>'


def get_rules(params=None):
    """
    Mescla ``params`` com ``DEFAULT_RULES``. ``params["error_level"]``
    (``history_dates_rules``) vale para os níveis de ``HISTORY_LEVELS`` que
    não forem informados.
    """
    params = params or {}
    rules = dict(DEFAULT_RULES)
    if params.get("error_level"):
        rules.update({key: params["error_level"] for key in HISTORY_LEVELS})
    rules.update(params)
    return rules


# ---------------------------------------------------------------------------
# cada <date>
# ---------------------------------------------------------------------------


def validate_date_has_date_type(node, rules):
    """``<date>`` deve ter ``@date-type``."""
    return checks.required_attribute(
        node,
        "date-type",
        rules["date_type_presence_error_level"],
        example='<date date-type="received">',
        title="date-type presence",
    )


def validate_date_type_is_allowed(node, rules):
    """``@date-type`` (se houver) deve ter um valor de ``allowed_date_types``."""
    return checks.allowed_value(
        node,
        "date-type",
        rules["allowed_date_types"],
        rules["date_type_value_error_level"],
        required=False,
        title="date-type value",
    )


def validate_date_has_year(node, rules):
    """``<date>`` deve ter ``<year>``."""
    return checks.required_element(
        node,
        "year",
        rules["year_presence_error_level"],
        title=f"year presence for {node.get('date-type')}",
    )


def validate_date_is_complete(node, rules):
    """
    As datas de ``complete_date_required_types`` devem ter ``<month>`` e
    ``<day>``.
    """
    date_type = node.get("date-type")
    if date_type in rules["complete_date_required_types"]:
        for name in ("month", "day"):
            yield checks.required_element(
                node,
                name,
                rules["complete_date_error_level"],
                title=f"complete date for {date_type}",
                problem=N_("{element} does not have {child}; this type of date must have day, month and year"),
            )


def _limit(date_type, pub_date, rules, current):
    """Retorna a data máxima e o modelo de mensagem que explica sua origem."""
    if pub_date and date_type in rules["pre_pub_ordered_events"]:
        return pub_date, N_('The date {date} of {element} is later than the publication date of the document ({limit}, in <pub-date date-type="pub">)')
    if rules.get("limit_date"):
        return date.fromisoformat(rules["limit_date"]), N_("The date {date} of {element} is later than the limit date {limit} defined in the validation rules")
    days = rules["limit_date_tolerance_days"]
    return current + timedelta(days=days), N_("The date {date} of {element} is later than {limit} (the validation date, {today}, plus {days} days)")


def validate_date_is_not_after_limit(node, pub_date, rules, current):
    """
    Datas anteriores à publicação vão até a data de publicação; as demais,
    até a data limite (``limit_date`` ou hoje mais a tolerância).
    """
    value = date_value(node)
    if not value:
        return
    limit, problem = _limit(node.get("date-type"), pub_date, rules, current)
    yield result(
        node,
        title="history date limit",
        item="date",
        sub_item=node.get("date-type"),
        validation_type="value",
        is_valid=value <= limit,
        error_level=rules["limit_error_level"],
        expected=f"until {limit.isoformat()}",
        obtained=value.isoformat(),
        problem=problem,
        advice=N_("Check <day>, <month> and <year> of {element}. If the date is correct, check the publication date of the document"),
        params={
            "date": value.isoformat(),
            "limit": limit.isoformat(),
            "today": current.isoformat(),
            "days": rules["limit_date_tolerance_days"],
        },
    )


# ---------------------------------------------------------------------------
# <history> de cada documento
# ---------------------------------------------------------------------------


def required_events(document, rules):
    """
    Retorna ``[(date_type, motivo, nó relacionado)]`` das datas obrigatórias
    do documento. ``motivo``: ``"default"``, ``"article-type"`` ou o
    ``@related-article-type``.
    """
    meta = metadata(document)
    doc_type = article_type(document)
    events = []
    if doc_type not in rules["exempt_article_types"]:
        events.extend(
            (item["type"], "default", None)
            for item in rules["date_list"]
            if item.get("required")
        )
    events.extend((event, "default", None) for event in rules["required_events"])
    if event := rules["required_history_events_for_article_type"].get(doc_type):
        events.append((event, "article-type", None))
    for related in meta.xpath(".//related-article[@related-article-type]"):
        related_type = related.get("related-article-type")
        if event := rules["required_history_events_for_related_article_type"].get(related_type):
            events.append((event, related_type, related))

    unique, seen = [], set()
    for event in events:
        if event[0] not in seen:
            seen.add(event[0])
            unique.append(event)
    return unique


def validate_history_has_required_dates(document, dates, rules):
    """O documento deve ter as datas obrigatórias (ver ``required_events``)."""
    meta = metadata(document)
    history = meta.find("history")
    if history is None and is_translation(document):
        return
    found = {}
    for node in dates:
        found.setdefault(node.get("date-type"), node)
    for date_type, reason, related in required_events(document, rules):
        present = found.get(date_type)
        if reason == "default":
            problem = N_('{element} does not have <date date-type="{date_type}">, which is required')
        elif reason == "article-type":
            problem = N_('{element} does not have <date date-type="{date_type}">, which is required for documents of type {article_type}')
        else:
            problem = N_('{element} does not have <date date-type="{date_type}">, which is required because the document has <related-article related-article-type="{related_type}">')
        yield result(
            present if present is not None else (history if history is not None else meta),
            title=f"required date: {date_type}",
            item="history",
            sub_item=f"date[@date-type='{date_type}']",
            validation_type="exist",
            is_valid=present is not None,
            error_level=(
                rules["required_date_error_level"]
                if reason == "default"
                else rules["missing_events_error_level"]
            ),
            expected=f'<date date-type="{date_type}">',
            obtained=f'<date date-type="{date_type}">' if present is not None else None,
            problem=problem,
            advice=N_("Add the date inside <history>. Example: <history>{example}</history>"),
            params={
                "date_type": date_type,
                "article_type": article_type(document),
                "related_type": reason,
                "example": DATE_EXAMPLE.format(date_type=date_type),
            },
            related=[related] if related is not None else None,
        )


def _event_positions(dates, order, rules):
    """
    Retorna ``[(posição, data, nó)]`` dos eventos com data válida.
    ``posição`` é ``(índice em order, rodada, índice em order)``: os eventos
    de ``review_round_events`` ficam no lugar do primeiro deles em ``order``
    e a n-ésima ocorrência de cada um pertence à rodada n, de modo que
    ``rev-request`` 1 < ``rev-recd`` 1 < ``rev-request`` 2 < ``rev-recd`` 2.
    """
    round_events = [event for event in rules["review_round_events"] if event in order]
    round_place = min((order.index(event) for event in round_events), default=None)
    rounds = {}
    events = []
    for node in dates:
        date_type = node.get("date-type")
        value = date_value(node)
        if date_type not in order or not value:
            continue
        index = order.index(date_type)
        if date_type in round_events:
            number = rounds.get(date_type, 0)
            rounds[date_type] = number + 1
            position = (round_place, number, index)
        else:
            position = (index, 0, index)
        events.append((position, value, node))
    return events


def validate_history_dates_are_chronological(history, dates, rules):
    """Os eventos devem seguir a ordem cronológica esperada."""
    order = rules["pre_pub_ordered_events"] + rules["pos_pub_ordered_events"]
    events = _event_positions(dates, order, rules)
    if len(events) < 2:
        return
    problems = 0
    for index, value, node in events:
        for other_index, other_value, other in events:
            if other_index < index and other_value > value:
                problems += 1
                problem = N_('The date {date} of {element} is earlier than {other_date} of <date date-type="{other_type}">, but "{other_type}" comes before "{date_type}"')
                advice = N_("Check the dates of {element} and <date date-type=\"{other_type}\">. The events of <history> follow this order: {order}")
                if other_index[1] < index[1] and other_index[0] == index[0]:
                    # rodadas de revisão diferentes
                    problem = N_('The date {date} of {element} (review round {round}) is earlier than {other_date} of <date date-type="{other_type}"> (review round {other_round}), but review round {other_round} comes before review round {round}')
                    advice = N_("Check the dates of {element} and <date date-type=\"{other_type}\">. Each review round ({round_events}) comes after the previous one")
                yield result(
                    node,
                    title="ordered events",
                    item="history",
                    sub_item=node.get("date-type"),
                    validation_type="match",
                    is_valid=False,
                    error_level=rules["history_order_error_level"],
                    expected=", ".join(order),
                    obtained=value.isoformat(),
                    problem=problem,
                    advice=advice,
                    params={
                        "date": value.isoformat(),
                        "round": index[1] + 1,
                        "other_round": other_index[1] + 1,
                        "round_events": ", ".join(rules["review_round_events"]),
                        "other_date": other_value.isoformat(),
                        "other_type": other.get("date-type"),
                        "date_type": node.get("date-type"),
                        "order": ", ".join(order),
                    },
                    related=[other],
                )
    if not problems:
        yield result(
            history,
            title="ordered events",
            item="history",
            validation_type="match",
            is_valid=True,
            error_level=rules["history_order_error_level"],
            expected="events in chronological order",
            obtained="events in chronological order",
            problem="",
            advice="",
        )


def validate_history_occurs_at_most_once(meta, rules):
    """No máximo um ``<history>`` em ``meta``."""
    yield from checks.at_most_one(
        meta, "history", rules["history_uniqueness_error_level"], title="history uniqueness"
    )


def validate_date_type_is_unique(dates, rules):
    """
    Cada ``@date-type`` aparece uma só vez em ``<history>``, exceto os de
    ``review_round_events``, que se repetem a cada rodada de revisão.
    """
    yield from checks.unique(
        [node for node in dates if node.get("date-type") not in rules["review_round_events"]],
        lambda node: node.get("date-type"),
        rules["date_type_uniqueness_error_level"],
        label="date-type",
    )


def validate_document_history(document, rules, current):
    """``<history>`` de um documento."""
    meta = metadata(document)
    if meta is None:
        return
    yield from validate_history_occurs_at_most_once(meta, rules)
    dates = meta.findall("history/date")
    pub_date = publication_date(document)
    for node in dates:
        yield validate_date_has_date_type(node, rules)
        yield validate_date_type_is_allowed(node, rules)
        yield validate_date_has_year(node, rules)
        yield from validate_date_is_complete(node, rules)
        yield from validate_date_parts_format_and_value(node, rules)
        yield from validate_date_is_not_after_limit(node, pub_date, rules, current)
    yield from validate_date_type_is_unique(dates, rules)
    yield from validate_history_has_required_dates(document, dates, rules)
    history = meta.find("history")
    if history is not None:
        yield from validate_history_dates_are_chronological(history, dates, rules)


class HistoryValidation:
    """Valida ``<history>`` do artigo e dos ``<sub-article>``/``<response>``."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = get_rules(params)

    def validate(self):
        current = today(self.params)
        for document in documents(self.xmltree):
            for response in validate_document_history(document, self.params, current):
                if response:
                    yield response
