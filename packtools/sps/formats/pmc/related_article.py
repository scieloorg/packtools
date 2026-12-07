# PMC: @related-article-type de uma lista controlada, que diz o tipo do artigo
# apontado. https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/tags/#el-relart
# Peer review: https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/dobs/#dob-peerreviewdocs
RELATED_ARTICLE_TYPES = {
    "correction-forward": "correction",
    "retraction-forward": "retraction",
    "partial-retraction": "retraction",
    "commentary": "commentary-article",
    "peer-reviewed-material": "reviewed-article",
    "peer-review": "reviewer-report",
}


def xml_pmc_related_article(xml_tree):
    """Troca os valores SPS de @related-article-type pelos do PMC."""
    for node in xml_tree.iter("related-article"):
        pmc_type = RELATED_ARTICLE_TYPES.get(node.get("related-article-type"))
        if pmc_type:
            node.set("related-article-type", pmc_type)
