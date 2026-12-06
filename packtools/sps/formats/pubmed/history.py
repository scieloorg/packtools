"""<History>: datas de recebimento, aceite e coleção."""
from lxml import etree as ET

from packtools.sps.formats.pubmed.utils import add_pub_date


def add_history(article, dates):
    """<History> (sempre presente) com received, accepted e ecollection, se houver.

    dates: ArticleDates."""
    history_dates = dates.history_dates_dict
    history = ET.SubElement(article, "History")
    for status, date in (
        ("received", history_dates.get("received")),
        ("accepted", history_dates.get("accepted")),
        ("ecollection", dates.collection_date),
    ):
        if date is not None:
            add_pub_date(history, date, status)
