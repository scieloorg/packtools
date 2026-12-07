from packtools.sps.formats.crossref.utils import add, add_text

REL = "{http://www.crossref.org/relations.xsd}"
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"

# related-article-type -> (elemento, relationship-type), como no articlemeta.
# commentary e letter dependem do article-type do documento atual.
RELATIONS = {
    "article-commentary": ("inter_work_relation", "isCommentOn"),
    "commentary-article": ("inter_work_relation", "isCommentOn"),
    "reply": ("inter_work_relation", "isReplyTo"),
    "reviewed-article": ("inter_work_relation", "isReviewOf"),
    "peer-reviewed-material": ("inter_work_relation", "isReviewOf"),
    "peer-review": ("inter_work_relation", "hasReview"),
    "reviewer-report": ("inter_work_relation", "hasReview"),
    "preprint": ("intra_work_relation", "hasPreprint"),
    "commentary": {
        "article-commentary": ("inter_work_relation", "isCommentOn"),
        "commentary-article": ("inter_work_relation", "isCommentOn"),
        "research-article": ("inter_work_relation", "hasComment"),
        "reply": ("inter_work_relation", "isReplyTo"),
    },
    "letter": {
        "article-commentary": ("inter_work_relation", "isCommentOn"),
        "commentary-article": ("inter_work_relation", "isCommentOn"),
        "reply": ("inter_work_relation", "isReplyTo"),
    },
}
IDENTIFIER_TYPES = {"doi", "uri"}

# related-article do artigo (front, body e back) e DOI dos pareceres (sub-article reviewer-report)
XPATH = (
    "front/article-meta//related-article | body//related-article | back//related-article"
    " | sub-article[@article-type='reviewer-report']/front-stub/article-id[@pub-id-type='doi']"
)


def related_items(xml_tree):
    """(elemento, relationship-type, identifier-type, identificador) de cada documento relacionado, sem repetir."""
    article_type = xml_tree.find(".").get("article-type")
    items = {}
    for node in xml_tree.xpath(XPATH):
        if node.tag == "article-id":
            relation, identifier_type, identifier = RELATIONS["reviewer-report"], "doi", node.text
        else:
            relation = RELATIONS.get(node.get("related-article-type"))
            if isinstance(relation, dict):
                relation = relation.get(article_type)
            identifier_type, identifier = node.get("ext-link-type") or "doi", node.get(XLINK_HREF)
        if relation and identifier_type in IDENTIFIER_TYPES and identifier:
            items[(*relation, identifier_type, identifier.strip())] = None
    return list(items)


def add_related_item(program, element, relationship_type, identifier_type, identifier, description=None):
    related_item = add(program, f"{REL}related_item")
    add_text(related_item, f"{REL}description", description)
    add(
        related_item,
        f"{REL}{element}",
        identifier,
        **{"relationship-type": relationship_type, "identifier-type": identifier_type},
    )
    return related_item
