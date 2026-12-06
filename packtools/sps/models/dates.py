from datetime import date
from functools import cached_property

from packtools.sps.models.article_and_subarticles import Fulltext

PUB_DATE = ".//pub-date[@date-type='pub' or @pub-type='epub']"
COLLECTION_DATE = (
    ".//pub-date[@date-type='collection' or @pub-type='epub-ppub' or @pub-type='collection']"
)
PEER_REVIEW_INTERVALS = (
    ("preprint", "received"),
    ("received", "accepted"),
    ("accepted", "published"),
    ("preprint", "published"),
    ("received", "published"),
)


def get_days(start_date, end_date):
    try:
        return (end_date - start_date).days
    except (AttributeError, TypeError):
        return None


class Date:
    """<pub-date> ou <history>/<date>."""

    def __init__(self, node):
        self.node = node
        self.year = node.findtext("year")
        self.season = node.findtext("season")
        self.month = node.findtext("month")
        self.day = node.findtext("day")
        self.publication_format = node.get("publication-format")
        self.type = node.get("date-type") or (
            "pub" if node.get("pub-type") == "epub" else "collection"
        )

    @property
    def data(self):
        return {
            "year": self.year,
            "season": self.season,
            "month": self.month,
            "day": self.day,
            "type": self.type,
            "display": self.display,
            "is_complete": bool(self.date),
        }

    @cached_property
    def display(self):
        if self.season:
            return "/".join(item for item in (self.season, self.year) if item)
        parts = []
        if self.year and len(self.year) == 4:
            parts.append(self.year)
            if self.month:
                parts.append(self.month.zfill(2))
                if self.day:
                    parts.append(self.day.zfill(2))
        return "-".join(parts)

    @cached_property
    def date(self):
        try:
            return date(int(self.year), int(self.month), int(self.day))
        except (ValueError, TypeError):
            return None

    def get_date(self, default_day=15, default_month=6):
        """{"date": date} ou, se incompleta, {"estimated": True, "date": date estimada ou None}."""
        if self.date:
            return {"date": self.date}
        try:
            estimated = date(
                int(self.year), int(self.month or default_month), int(self.day or default_day)
            )
        except (ValueError, TypeError):
            estimated = None
        return {"estimated": True, "date": estimated}


class FulltextDates(Fulltext):
    """Datas de um article, sub-article ou response (sem descer aos sub-articles)."""

    def _dates(self, xpath):
        front = self.front
        return [Date(node) for node in front.xpath(xpath)] if front is not None else []

    @cached_property
    def pub_date_models(self):
        return self._dates(".//pub-date")

    @cached_property
    def epub_date_model(self):
        return next(iter(self._dates(PUB_DATE)), None)

    @cached_property
    def collection_date_model(self):
        return next(iter(self._dates(COLLECTION_DATE)), None)

    @property
    def article_date(self):
        return self.epub_date_model and self.epub_date_model.data

    @property
    def collection_date(self):
        return self.collection_date_model and self.collection_date_model.data

    @property
    def pub_dates(self):
        return [item for item in (self.collection_date, self.article_date) if item]

    @cached_property
    def history_date_models(self):
        return self._dates(".//history//date")

    @property
    def history_dates(self):
        return [item.data for item in self.history_date_models]

    @property
    def history_dates_dict(self):
        """{date-type: data}; com tipos repetidos, fica a última data."""
        return {item["type"]: item for item in self.history_dates}

    @property
    def date_types_ordered_by_date(self):
        items = sorted(self.history_dates_dict.items(), key=lambda item: item[1]["display"])
        return [date_type for date_type, _ in items]

    def get_peer_reviewed_stats(self, default_month=6, default_day=15, serialize_dates=False):
        models = {
            date_type: next((d for d in self.history_date_models if d.type == date_type), None)
            for date_type in ("preprint", "received", "accepted")
        }
        models["published"] = self.epub_date_model or self.collection_date_model
        dates = {
            event: model.get_date(default_day=default_day, default_month=default_month)
            if model
            else {}
            for event, model in models.items()
        }
        stats = {}
        for event, item in dates.items():
            value = item.get("date")
            stats[f"{event}_date"] = value.isoformat() if serialize_dates and value else value
        for start, end in PEER_REVIEW_INTERVALS:
            stats[f"days_from_{start}_to_{end}"] = get_days(
                dates[start].get("date"), dates[end].get("date")
            )
            stats[f"estimated_days_from_{start}_to_{end}"] = dates[start].get(
                "estimated"
            ) or dates[end].get("estimated")
        return stats


class ArticleDates(FulltextDates):
    """Datas do article (raiz do xmltree)."""

    def __init__(self, xmltree):
        super().__init__(xmltree.find("."))
        self.xmltree = xmltree

