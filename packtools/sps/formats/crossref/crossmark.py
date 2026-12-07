from lxml import etree as ET

from packtools.sps.formats.crossref.utils import add

XLINK_HREF = "{http://www.w3.org/1999/xlink}href"

# related-article-type (JATS) -> tipo de atualização do Crossmark.
# Só os tipos usados no documento que atualiza (errata, retratação...) e aponta o
# atualizado; os *-forward ficam no atualizado e apontam a errata, e o Crossmark
# não tem como registrar essa direção em <updates>.
UPDATE_TYPES = {
    "addendum": "addendum",
    "corrected-article": "correction",
    "expression-of-concern": "expression_of_concern",
    "partial-retraction": "partial_retraction",
    "retracted-article": "retraction",
    "updated-article": "new_version",
    "withdrawn-article": "withdrawal",
}

# tipo de atualização -> date-type de <history> com a data da atualização
HISTORY_DATE_TYPES = {
    "addendum": "addendum",
    "correction": "corrected",
    "expression_of_concern": "expression-of-concern",
    "new_version": "corrected",
    "partial_retraction": "retracted",
    "retraction": "retracted",
    "withdrawal": "withdrawn",
}

# <assertion> do histórico: (date-type de <history> ou "published", name, label)
PUBLICATION_HISTORY = (
    ("received", "received", "Received"),
    ("rev-recd", "revised", "Revised"),
    ("accepted", "accepted", "Accepted"),
    ("published", "published", "Published"),
)


def _iso_date(date):
    if date is not None and date.year:
        return f"{date.year}-{(date.month or '1').zfill(2)}-{(date.day or '1').zfill(2)}"


def _updates(xml_tree, article_dates, history):
    for node in xml_tree.xpath(".//article-meta//related-article"):
        update_type = UPDATE_TYPES.get(node.get("related-article-type"))
        doi = node.get(XLINK_HREF)
        if update_type and doi:
            date = (
                history.get(HISTORY_DATE_TYPES[update_type])
                or article_dates.epub_date_model
                or article_dates.collection_date_model
            )
            yield update_type, doi, _iso_date(date)


def _display_date(date):
    return "-".join(part.zfill(2) for part in (date.year, date.month, date.day) if part)


def _add_publication_history(node, history, published):
    """<custom_metadata> com uma <assertion> por data do histórico (received, revised, accepted, published)."""
    metadata = ET.Element("custom_metadata")
    for date_type, name, label in PUBLICATION_HISTORY:
        date = published if date_type == "published" else history.get(date_type)
        if date is not None and date.year:
            add(
                metadata,
                "assertion",
                _display_date(date),
                name=name,
                label=label,
                group_name="publication_history",
                group_label="Publication History",
                order=str(len(metadata)),
            )
    if len(metadata):
        node.append(metadata)


def crossmark(xml_tree, article_dates, policy):
    """<crossmark> com a política, as atualizações (errata, retratação...) indicadas em
    <related-article> e o histórico de publicação em custom_metadata.

    None se não houver política de Crossmark.
    """
    if not policy:
        return None
    history = {}
    for date in article_dates.history_date_models:
        # a primeira de cada tipo é a do artigo; as seguintes, dos sub-articles
        history.setdefault(date.type, date)
    node = ET.Element("crossmark")
    add(node, "crossmark_version", "1")
    add(node, "crossmark_policy", policy)
    updates = ET.Element("updates")
    for update_type, doi, date in _updates(xml_tree, article_dates, history):
        if date:
            add(updates, "update", doi, type=update_type, date=date)
    if len(updates):
        node.append(updates)
    _add_publication_history(node, history, article_dates.epub_date_model)
    return node
