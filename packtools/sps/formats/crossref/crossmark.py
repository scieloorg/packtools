from lxml import etree as ET

from packtools.sps.formats.crossref.utils import add

XLINK_HREF = "{http://www.w3.org/1999/xlink}href"

# related-article-type (JATS) -> tipo de atualização do Crossmark
UPDATE_TYPES = {
    "addendum": "addendum",
    "corrected-article": "correction",
    "correction-forward": "correction",
    "expression-of-concern": "expression_of_concern",
    "expression-of-concern-forward": "expression_of_concern",
    "partial-retraction": "partial_retraction",
    "partial-retraction-forward": "partial_retraction",
    "retracted-article": "retraction",
    "retraction-forward": "retraction",
    "updated-article": "new_version",
    "withdrawn-article": "withdrawal",
    "withdrawal-forward": "withdrawal",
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


def _iso_date(date):
    if date is not None and date.year:
        return f"{date.year}-{(date.month or '1').zfill(2)}-{(date.day or '1').zfill(2)}"


def _updates(xml_tree, article_dates):
    history = {date.type: date for date in article_dates.history_date_models}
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


def crossmark(xml_tree, article_dates, policy):
    """<crossmark> com as atualizações (errata, retratação...) indicadas em <related-article>.

    None se não houver política de Crossmark ou atualização com data.
    """
    if not policy:
        return None
    updates = ET.Element("updates")
    for update_type, doi, date in _updates(xml_tree, article_dates):
        if date:
            add(updates, "update", doi, type=update_type, date=date)
    if not len(updates):
        return None
    node = ET.Element("crossmark")
    add(node, "crossmark_version", "1")
    add(node, "crossmark_policy", policy)
    node.append(updates)
    return node
