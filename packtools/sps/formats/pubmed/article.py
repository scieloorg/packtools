"""Dados do artigo: títulos, páginas, ELocationID, idiomas, tipo de publicação e ids."""
from lxml import etree as ET

from packtools.sps.formats.pubmed.utils import add_text

# (chave em ArticleIds.data, EIdType/IdType no PubMed)
ID_TYPES = (("v2", "pii"), ("doi", "doi"))
# @article-type (SPS) -> PublicationType (vocabulário do PubMed); os demais ficam sem
# PublicationType, que é opcional: "Journal Article" classificaria como artigo o que pode não ser
PUBLICATION_TYPES = {
    "article-commentary": "Comment",
    "brief-report": "Journal Article",
    "case-report": "Case Reports",
    "clinical-trial": "Clinical Trial",
    "correction": "Published Erratum",
    "data-article": "Dataset",
    "editorial": "Editorial",
    "expression-of-concern": "Expression of Concern",
    "guideline": "Guideline",
    "interview": "Interview",
    "letter": "Letter",
    "news": "News",
    "partial-retraction": "Retraction of Publication",
    "rapid-communication": "Journal Article",
    "reply": "Letter",
    "research-article": "Journal Article",
    "retraction": "Retraction of Publication",
    "review-article": "Review",
    "systematic-review": "Systematic Review",
}


def add_article_title(article, titles):
    """titles: ArticleTitles.article_title_dict."""
    add_text(article, "ArticleTitle", titles.get("en", {}).get("text"))


def add_vernacular_title(article, titles, main_lang):
    add_text(article, "VernacularTitle", titles.get(main_lang, {}).get("text"))


def add_pages(article, issue):
    """FirstPage e LastPage de fpage e lpage; sem fpage, FirstPage é o elocation-id.

    issue: ArticleMetaIssue."""
    add_text(article, "FirstPage", issue.fpage or issue.elocation_id, LZero="save")
    if issue.fpage:
        add_text(article, "LastPage", issue.lpage)


def add_elocation_ids(article, ids):
    """ids: ArticleIds.data."""
    for key, id_type in ID_TYPES:
        add_text(article, "ELocationID", ids.get(key), EIdType=id_type)


def add_languages(article, texts):
    """texts: ArticleAndSubArticles.data (article e sub-articles)."""
    for item in texts:
        if item["lang"] is not None:
            add_text(article, "Language", item["lang"].upper())


def add_publication_type(article, article_type):
    add_text(article, "PublicationType", PUBLICATION_TYPES.get(article_type))


def add_article_id_list(article, ids):
    """ids: ArticleIds.data."""
    if any(key in ids for key, _ in ID_TYPES):
        id_list = ET.SubElement(article, "ArticleIdList")
        for key, id_type in ID_TYPES:
            add_text(id_list, "ArticleId", ids.get(key), IdType=id_type)
