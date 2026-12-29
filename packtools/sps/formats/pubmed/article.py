"""Dados do artigo: títulos, páginas, ELocationID, idiomas, tipo de publicação e ids."""
from lxml import etree as ET

from packtools.sps.formats.pubmed.utils import add_formatted_text, add_text

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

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


def get_title_nodes(xml_tree):
    """{idioma: nó do título}: article-title, trans-title e títulos das traduções.

    Mesma precedência de ArticleTitles.article_title_dict; lê os nós porque o
    model entrega o título com as subtags como texto."""
    root = xml_tree.getroot() if hasattr(xml_tree, "getroot") else xml_tree
    parents = [
        (root, root.find(".//article-meta//article-title")),
        *((group, group.find("trans-title")) for group in root.xpath(".//article-meta//trans-title-group")),
        *(
            (sub_article, sub_article.find(".//front-stub//article-title"))
            for sub_article in root.xpath(".//sub-article[@article-type='translation']")
        ),
    ]
    nodes = {parent.get(XML_LANG): node for parent, node in parents if node is not None}
    nodes.pop(None, None)
    return nodes


def add_article_title(article, titles):
    """titles: get_title_nodes."""
    add_formatted_text(article, "ArticleTitle", titles.get("en"))


def add_vernacular_title(article, titles, main_lang):
    """titles: get_title_nodes."""
    add_formatted_text(article, "VernacularTitle", titles.get(main_lang))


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
