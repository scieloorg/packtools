from packtools.sps.models.aff import aff_data
from packtools.sps.models.article_and_subarticles import XML_LANG, Fulltext


class FulltextAffiliations(Fulltext):
    """<aff> do front (ou front-stub) de um article, sub-article ou response."""

    def affiliations(self):
        if self.front is None:
            return []
        parent = self.attribs_parent_prefixed
        return [{**aff_data(node), **parent} for node in self.front.xpath(".//aff")]

    @property
    def items(self):
        """Afiliações deste texto e, recursivamente, dos sub-articles e responses."""
        yield from self.affiliations()
        for node in self.sub_articles + self.responses:
            yield from FulltextAffiliations(node).items

    @property
    def translations_data_by_lang(self):
        return {
            node.get(XML_LANG): FulltextAffiliations(node).affiliations()
            for node in self.translations
        }


class XMLAffiliations:
    def __init__(self, xml_tree):
        self.fulltext_affs = FulltextAffiliations(xml_tree.find("."))

    @property
    def article_affs(self):
        return self.fulltext_affs.affiliations()

    @property
    def items(self):
        return self.fulltext_affs.items

    @property
    def by_ids(self):
        return {item["id"]: item for item in self.items}
