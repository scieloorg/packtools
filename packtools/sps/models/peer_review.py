from functools import cached_property

from packtools.sps.models.article_and_subarticles import Fulltext
from packtools.sps.models.article_contribs import Contrib
from packtools.sps.models.dates import FulltextDates


class PeerReview(Fulltext):
    """Parecer: article ou sub-article (reviewer-report)."""

    @cached_property
    def contribs(self):
        front = self.front
        if front is None:
            return []
        return [Contrib(node, self.attribs_parent_prefixed) for node in front.xpath(".//contrib")]

    @cached_property
    def history_dates(self):
        """{date-type: data} das datas de <history>."""
        return FulltextDates(self.node).history_dates_dict

    @cached_property
    def custom_meta_items(self):
        """[{meta_name, meta_value}] de cada <custom-meta>."""
        front = self.front
        if front is None:
            return []
        return [
            {"meta_name": item.findtext(".//meta-name"), "meta_value": item.findtext(".//meta-value")}
            for item in front.xpath(".//custom-meta")
        ]
