"""Identificadores do artigo (<article-id> em front/article-meta)."""

XPATHS = {
    "v3": "article-id[@specific-use='scielo-v3']",
    "v2": "article-id[@specific-use='scielo-v2']",
    "aop_pid": 'article-id[@specific-use="previous-pid" and @pub-id-type="publisher-id"]',
    "other": 'article-id[@pub-id-type="other"]',
    "doi": 'article-id[@pub-id-type="doi"]',
}


class ArticleIds:
    """Properties v3, v2, aop_pid, other e doi; `data` só com os ids presentes."""

    def __init__(self, xmltree):
        self._xmltree = xmltree

    def _get(self, key):
        found = self._xmltree.xpath(".//front/article-meta//" + XPATHS[key])
        return found[0].text if found else None

    v3 = property(lambda self: self._get("v3"))
    v2 = property(lambda self: self._get("v2"))
    aop_pid = property(lambda self: self._get("aop_pid"))
    other = property(lambda self: self._get("other"))
    doi = property(lambda self: self._get("doi"))

    @property
    def data(self):
        return {key: value for key in XPATHS if (value := self._get(key))}
