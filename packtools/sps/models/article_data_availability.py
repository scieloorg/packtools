from packtools.sps.models.article_and_subarticles import Fulltext

DATA_AVAILABILITY = " | ".join(
    f"./{part}//{tag}[@{tag}-type='data-availability']"
    for part in ("body", "back")
    for tag in ("sec", "fn")
)


class DataAvailability:
    """Declarações de disponibilidade de dados do article e das traduções.

    Um texto sem declaração gera só os dados do pai (parent, parent_lang...).
    """

    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def items(self):
        for node in self.xmltree.xpath(". | ./sub-article[@article-type='translation']"):
            parent = Fulltext(node).attribs_parent_prefixed
            items = node.xpath(DATA_AVAILABILITY)
            if not items:
                yield parent
            for item in items:
                yield {
                    "tag": item.tag,
                    "specific_use": item.get("specific-use"),
                    "text": " ".join(item.xpath("./p//text()")),
                    **parent,
                }

    @property
    def items_by_lang(self):
        response = {}
        for item in self.items:
            response.setdefault(item["parent_lang"], []).append(item)
        return response
