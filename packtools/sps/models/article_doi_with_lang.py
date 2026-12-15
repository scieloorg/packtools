"""DOI de cada texto (article e sub-articles), com idioma, título e autores."""
from functools import cached_property

from packtools.sps.models.article_and_subarticles import XML_LANG
from packtools.sps.models.article_contribs import XMLContribs
from packtools.sps.models.article_titles import ArticleTitles

DOI = './/article-id[@pub-id-type="doi"]'


def _findtext(node, xpath):
    found = node.xpath(xpath)
    return found[0].text if found else None


class DoiWithLang:
    """`data`/`all_data`: {lang, value, parent, parent_article_type, [parent_id], article_title, authors}."""

    def __init__(self, xmltree):
        self._xmltree = xmltree

    @cached_property
    def _titles(self):
        return ArticleTitles(self._xmltree).article_title_dict

    @cached_property
    def _authors(self):
        authors = []
        for author in XMLContribs(self._xmltree).contribs:
            try:
                name = author["contrib_name"]
                authors.append(f'{name["surname"]}, {name["given-names"]}')
            except KeyError:
                pass
        return authors

    @property
    def main_doi(self):
        return _findtext(self._xmltree, './/front//article-id[@pub-id-type="doi"]')

    @property
    def main_lang(self):
        return self._xmltree.find(".").get(XML_LANG)

    def _item(self, lang, value, parent, article_type, **extra):
        return {
            "lang": lang,
            "value": value,
            "parent": parent,
            "parent_article_type": article_type,
            **extra,
            "article_title": (self._titles.get(lang) or {}).get("plain_text"),
            "authors": self._authors,
        }

    def _data(self, sub_article_xpath, article_type=None):
        yield self._item(self.main_lang, self.main_doi, "article", self._xmltree.get("article-type"))
        for sub_article in self._xmltree.xpath(sub_article_xpath):
            yield self._item(
                sub_article.get(XML_LANG),
                _findtext(sub_article, DOI),
                "sub-article",
                article_type or sub_article.get("article-type"),
                parent_id=sub_article.get("id"),
            )

    @property
    def data(self):
        """O article e as traduções."""
        return list(self._data(".//sub-article[@article-type='translation']", "translation"))

    @property
    def all_data(self):
        """O article e todos os sub-articles."""
        return list(self._data(".//sub-article"))
