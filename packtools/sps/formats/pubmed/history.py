"""<History>: datas de recebimento, revisão, aceite e coleção."""
from lxml import etree as ET

from packtools.sps.formats.pubmed.utils import add_pub_date


def add_history(article, dates):
    """<History> (sempre presente) com received, revised, accepted e ecollection, se houver.

    dates: ArticleDates."""
    history_dates = dates.history_dates_dict
    history = ET.SubElement(article, "History")
    if "received" in history_dates:
        add_pub_date(history, history_dates["received"], "received")
    for date in dates.history_dates:
        if date["type"] == "rev-recd":
            add_pub_date(history, date, "revised")
    if "accepted" in history_dates:
        add_pub_date(history, history_dates["accepted"], "accepted")
    if dates.collection_date is not None:
        add_pub_date(history, dates.collection_date, "ecollection")
