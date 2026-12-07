# PMC: article/@article-type só com os valores da lista do PMC.
# https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/tags/#el-art
# Valores do SPS (validation_rules/article_type_rules.json) que não estão na lista.
ARTICLE_TYPES = {
    "rapid-communication": "brief-report",
    "data-article": "data-paper",
    "partial-retraction": "retraction",
    "clinical-instruction": "other",
}


def xml_pmc_article_type(root):
    """Troca o @article-type do article (root) pelo equivalente da lista do PMC."""
    pmc_type = ARTICLE_TYPES.get(root.get("article-type"))
    if pmc_type:
        root.set("article-type", pmc_type)
