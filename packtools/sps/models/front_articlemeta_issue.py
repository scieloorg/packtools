"""volume, issue, supplement, fpage, lpage e elocation-id de <article-meta>."""
from packtools.sps.models.dates import ArticleDates

SPE_SUPPL = ("spe", "suppl")


def extract_number_and_supplement_from_issue_element(issue):
    """
    (number, suppl) a partir do conteúdo de <issue>. Exemplos de valores:
    5 (suppl), 5 Suppl, 5 Suppl 1, 5 spe, 5 suppl, 5 suppl 1, 5 suppl. 1,
    25 Suppl 1, 2-5 suppl 1, 2spe, Spe, Supl. 1, Suppl, Suppl 12,
    s2, spe, spe 1, spe pr, spe2, spe.2, spepr, supp 1, supp5 1, suppl,
    suppl 1, suppl 5 pr, suppl 12, suppl 1-2, suppl. 1
    """
    if not issue:
        return None, None
    splitted = [
        "spe" if "spe" in s.lower() and s.isalpha() else s
        for s in issue.strip().replace(".", "").split()
    ]
    if len(splitted) == 1:
        issue = splitted[0]
        if issue.isdigit():
            return issue, None
        if "sup" in issue.lower():
            return None, "0"
        if issue.startswith("s") and issue[1:].isdigit():
            return None, issue[1:]
        # spe, 2-5, 3B
        return issue, None
    if len(splitted) == 2:
        if "sup" in splitted[0].lower():
            return None, splitted[1]
        if "sup" in splitted[1].lower():
            return splitted[0], "0"
        # spe 4 -> spe4
        return "".join(splitted), None
    if len(splitted) == 3 and "sup" in splitted[1].lower():
        return splitted[0], splitted[2]
    return "".join(splitted), None


class ArticleMetaIssue:
    def __init__(self, xmltree):
        self.xmltree = xmltree

    def _text(self, tag):
        return self.xmltree.findtext(f".//front/article-meta/{tag}")

    @property
    def data(self):
        """volume, number, suppl, fpage, fpage_seq, lpage, elocation_id e pub_year, só os não vazios."""
        data = {
            "volume": self.volume,
            "number": self.number,
            "suppl": self.suppl,
            "fpage": self.fpage,
            "fpage_seq": self.fpage_seq,
            "lpage": self.lpage,
            "elocation_id": self.elocation_id,
        }
        data = {key: value for key, value in data.items() if value}
        collection_date = ArticleDates(self.xmltree).collection_date
        if collection_date and "year" in collection_date:
            data["pub_year"] = collection_date["year"]
        return data

    @property
    def volume(self):
        return self._text("volume")

    @property
    def issue(self):
        return self._text("issue")

    @property
    def parsed_issue(self):
        """Partes de <issue> separadas por espaço: number, type, type_value, type_valid_format."""
        parts = (self.issue or "").split()
        if not parts:
            return {}
        if len(parts) == 1:
            return {"number": parts[0]}
        if len(parts) == 3:
            return {
                "number": parts[0],
                "type_value": parts[-1],
                "type": parts[1],
                "type_valid_format": parts[1] in SPE_SUPPL,
            }
        if len(parts) == 2:
            if parts[0] not in SPE_SUPPL and parts[1] in SPE_SUPPL:
                return {"number": parts[0], "type_value": None, "type": parts[1], "type_valid_format": True}
            return {
                "type_value": parts[-1],
                "type": parts[0],
                "type_valid_format": parts[0] in SPE_SUPPL,
            }

    @property
    def number(self):
        return extract_number_and_supplement_from_issue_element(self.issue)[0]

    @property
    def suppl(self):
        node = self.xmltree.find(".//front/article-meta/supplement")
        if node is not None:
            # o valor de supplement pode ser 0 (ou vazio)
            return node.text
        return extract_number_and_supplement_from_issue_element(self.issue)[1]

    @property
    def elocation_id(self):
        return self._text("elocation-id")

    @property
    def fpage(self):
        return self._text("fpage")

    @property
    def fpage_seq(self):
        node = self.xmltree.find(".//front/article-meta/fpage")
        return node.get("seq") if node is not None else None

    @property
    def lpage(self):
        return self._text("lpage")
