from packtools.sps.models.article_and_subarticles import iter_fulltexts


VALID_SEC_TYPES = [
    "cases",
    "conclusions",
    "data-availability",
    "discussion",
    "intro",
    "materials",
    "methods",
    "results",
    "subjects",
    "supplementary-material",
    "transcript",
]

NON_COMBINABLE_SEC_TYPES = [
    "data-availability",
    "supplementary-material",
    "transcript",
]


def sec_data(node):
    """Dados de um <sec> usados na validação."""
    title = node.find("title")
    title = None if title is None else title.text or ""
    return {
        "sec_id": node.get("id"),
        "sec_type": node.get("sec-type"),
        "title": title,
        "has_title": title is not None,
        "paragraph_count": len(node.findall("p")),
    }


class ArticleSecs:
    """<sec> do article e das traduções."""

    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def main_article_type(self):
        return self.xmltree.find(".").get("article-type")

    @property
    def all_secs(self):
        for ft in iter_fulltexts(self.xmltree, translations_only=True):
            for node in ft.content_nodes("sec"):
                yield {**sec_data(node), **ft.attribs_parent_prefixed}

    def _first_level_sec_types(self, part):
        return [
            sec_type
            for ft in iter_fulltexts(self.xmltree, translations_only=True)
            for sec_type in ft.node.xpath(f"./{part}/sec/@sec-type")
            if sec_type
        ]

    @property
    def body_sec_types(self):
        """@sec-type dos <sec> de primeiro nível em <body>."""
        return self._first_level_sec_types("body")

    @property
    def back_sec_types(self):
        """@sec-type dos <sec> de primeiro nível em <back>."""
        return self._first_level_sec_types("back")
