"""Monta o XML PubMed (<ArticleSet><Article>) a partir do XML SciELO."""
from lxml import etree as ET

from packtools.sps.formats.pubmed.abstract import add_abstracts
from packtools.sps.formats.pubmed.article import (
    add_article_id_list,
    add_article_title,
    add_elocation_ids,
    add_languages,
    add_pages,
    add_publication_type,
    add_vernacular_title,
    get_title_nodes,
)
from packtools.sps.formats.pubmed.authors import add_author_list, add_group_list
from packtools.sps.formats.pubmed.history import add_history
from packtools.sps.formats.pubmed.journal import add_journal, check_journal
from packtools.sps.formats.pubmed.object_list import add_object_list
from packtools.sps.formats.pubmed.references import add_reference_list
from packtools.sps.formats.pubmed.statements import add_coi_statement, add_copyright_information
from packtools.sps.models.article_and_subarticles import ArticleAndSubArticles
from packtools.sps.models.article_ids import ArticleIds
from packtools.sps.models.dates import ArticleDates
from packtools.sps.models.front_articlemeta_issue import ArticleMetaIssue

DOCTYPE = (
    '<!DOCTYPE ArticleSet PUBLIC "-//NLM//DTD PubMed 3.0//EN" '
    '"https://dtd.nlm.nih.gov/ncbi/pubmed/in/PubMed.dtd">'
)


def pipeline_pubmed(xml_tree, pretty_print=True):
    """Levanta MissingRequiredElementError se falta dado obrigatório de <Journal>."""
    # cada model é lido uma vez e o seu dado vai para as partes que o usam
    issue = ArticleMetaIssue(xml_tree)
    dates = ArticleDates(xml_tree)
    main = ArticleAndSubArticles(xml_tree)
    ids = ArticleIds(xml_tree).data
    titles = get_title_nodes(xml_tree)

    article_set = ET.Element("ArticleSet")
    article = ET.SubElement(article_set, "Article")
    add_journal(article, xml_tree, issue, dates)
    check_journal(article)
    add_article_title(article, titles)
    if main.main_lang != "en":
        add_vernacular_title(article, titles, main.main_lang)
    add_pages(article, issue)
    add_elocation_ids(article, ids)
    add_languages(article, main.data)
    add_author_list(article, xml_tree)
    add_group_list(article, xml_tree)
    add_publication_type(article, main.main_article_type)
    add_article_id_list(article, ids)
    add_history(article, dates, issue)
    add_abstracts(article, xml_tree)
    add_copyright_information(article, xml_tree)
    add_coi_statement(article, xml_tree)
    add_object_list(article, xml_tree)
    add_reference_list(article, xml_tree)
    return ET.tostring(article_set, pretty_print=pretty_print, encoding="unicode", doctype=DOCTYPE)
