"""Dados de <journal-meta>: ISSN, sigla, títulos, editoras e nlm-ta."""


class _JournalMeta:
    def __init__(self, xmltree):
        self.xmltree = xmltree

    def _text(self, xpath):
        return self.xmltree.findtext(".//journal-meta//" + xpath)


class ISSN(_JournalMeta):
    @property
    def data(self):
        return [
            {"type": node.get("pub-type"), "value": node.text}
            for node in self.xmltree.xpath(".//journal-meta/issn")
        ]

    @property
    def epub(self):
        return self._text('issn[@pub-type="epub"]') or ""

    @property
    def ppub(self):
        return self._text('issn[@pub-type="ppub"]') or ""


class Acronym(_JournalMeta):
    @property
    def text(self):
        return self._text('journal-id[@journal-id-type="publisher-id"]')


class Title(_JournalMeta):
    @property
    def data(self):
        return [
            {"type": "main", "value": self.journal_title},
            {"type": "abbreviated", "value": self.abbreviated_journal_title},
        ]

    @property
    def abbreviated_journal_title(self):
        return self._text('journal-title-group//abbrev-journal-title[@abbrev-type="publisher"]')

    @property
    def journal_title(self):
        return self._text("journal-title-group//journal-title")


class Publisher(_JournalMeta):
    @property
    def publishers_names(self):
        return [node.text for node in self.xmltree.xpath(".//journal-meta//publisher//publisher-name")]


class JournalID(_JournalMeta):
    @property
    def nlm_ta(self):
        return self._text('journal-id[@journal-id-type="nlm-ta"]')
