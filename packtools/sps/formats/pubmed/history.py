"""<History>: datas de recebimento, revisão, aceite, publicação e coleção."""
from lxml import etree as ET

from packtools.sps.formats.pubmed.utils import add_pub_date, epub_status


def add_history(article, dates, issue):
    """<History> (sempre presente) com received, revised, accepted, a data de
    publicação (epublish ou aheadofprint, como em Journal) e ecollection, se houver.

    dates: ArticleDates; issue: ArticleMetaIssue."""
    history_dates = dates.history_dates_dict
    history = ET.SubElement(article, "History")
    if "received" in history_dates:
        add_pub_date(history, history_dates["received"], "received")
    for date in dates.history_dates:
        if date["type"] == "rev-recd":
            add_pub_date(history, date, "revised")
    if "accepted" in history_dates:
        add_pub_date(history, history_dates["accepted"], "accepted")
    if dates.article_date is not None:
        add_pub_date(history, dates.article_date, epub_status(issue))
    if dates.collection_date is not None:
        add_pub_date(history, dates.collection_date, "ecollection")
