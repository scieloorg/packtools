import re
from functools import cached_property

from packtools.sps.models.article_and_subarticles import XML_LANG, iter_fulltexts
from packtools.sps.utils.xml_utils import get_node_without_subtag


def has_digit(text):
    return bool(re.search("[0-9]", text))


def looks_like_award_ids(text, special_chars_award_id):
    """Palavras de `text` com dígitos (e 5 ou mais caracteres) que parecem número de contrato."""
    items = []
    if not has_digit(text):
        return items
    for word in text.split():
        if word.isalpha() or len(word) < 5 or not has_digit(word) or "doi.org" in word:
            continue
        chars = []
        for c in word:
            if c.isalnum() or (chars and c in special_chars_award_id):
                chars.append(c)
        while chars[-1] in special_chars_award_id:
            chars.pop()
        items.append("".join(chars))
    return items


def _texts(node, xpath):
    return " ".join(text for item in node.xpath(xpath) for text in item.xpath(".//text()"))


class FundingGroup:
    """
    funding-source e award-id de <funding-group> e textos (ack, fn, funding-statement)
    que podem conter números de contrato.

    params: {"special_chars_award_id": [...]}, caracteres aceitos nos números de contrato.
    """

    def __init__(self, xmltree, params=None):
        self._xmltree = xmltree
        self.params = params or {"special_chars_award_id": ["/", ".", "-"]}

    def _paragraphs(self, xpath, context):
        """{look-like-award-id, text, context} para cada nó `xpath`."""
        items = []
        for node in self._xmltree.xpath(xpath):
            text = " ".join(node.xpath(".//text()"))
            items.append({
                "look-like-award-id": looks_like_award_ids(text, self.params["special_chars_award_id"]),
                "text": text,
                "context": context,
            })
        return items

    @property
    def financial_disclosure(self):
        return self._paragraphs(".//fn-group/fn[@fn-type='financial-disclosure']/p", "financial-disclosure")

    @property
    def supported_by(self):
        return self._paragraphs(".//fn-group/fn[@fn-type='supported-by']/p", "supported-by")

    @property
    def funding_ack(self):
        return self._paragraphs(".//back//ack//p", "ack")

    @property
    def funding_statement_data(self):
        return self._paragraphs("(.//funding-group/funding-statement)[1]", "funding-statement")

    @cached_property
    def look_like_award_ids(self):
        return [
            item
            for item in (
                self.funding_ack + self.supported_by
                + self.financial_disclosure + self.funding_statement_data
            )
            if item["look-like-award-id"]
        ]

    @property
    def award_groups(self):
        """Lista de {"funding-source": [...], "award-id": [...]}, uma por <award-group>."""
        return [
            {
                "funding-source": [get_node_without_subtag(n) for n in node.xpath("funding-source")],
                "award-id": [get_node_without_subtag(n) for n in node.xpath("award-id")],
            }
            for node in self._xmltree.xpath(".//funding-group/award-group")
        ]

    @property
    def funding_sources(self):
        return [
            get_node_without_subtag(node)
            for node in self._xmltree.xpath(".//funding-group/award-group/funding-source")
        ]

    @property
    def award_ids(self):
        return [
            node.text
            for node in self._xmltree.xpath(".//funding-group/award-group/award-id")
            if node.text
        ]

    @property
    def funding_statement(self):
        """Texto do (primeiro) <funding-statement>, com espaços normalizados, ou None."""
        node = self._xmltree.find(".//funding-group/funding-statement")
        if node is not None:
            return " ".join("".join(node.itertext()).split()) or None

    @property
    def article_type(self):
        return self._xmltree.xpath(".")[0].get("article-type")

    @property
    def article_lang(self):
        return self._xmltree.xpath(".")[0].get(XML_LANG)

    @property
    def statements_by_lang(self):
        """{lang: {**parent, funding_statement, texts: {ack, supported_by, financial_disclosure}}}
        do article e das traduções."""
        langs = {}
        for fulltext in iter_fulltexts(self._xmltree, translations_only=True):
            node = fulltext.node
            langs[fulltext.lang] = {
                **fulltext.attribs_parent_prefixed,
                "funding_statement": fulltext.front.findtext(".//funding-statement"),
                "texts": {
                    "ack": _texts(node, "back/ack//p"),
                    "supported_by": _texts(
                        node, 'body//fn[@fn-type="supported-by"] | back//fn[@fn-type="supported-by"]'
                    ),
                    "financial_disclosure": _texts(
                        node,
                        'body//fn[@fn-type="financial-disclosure"] | back//fn[@fn-type="financial-disclosure"]',
                    ),
                },
            }
        return langs
