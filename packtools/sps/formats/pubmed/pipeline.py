"""Monta o XML PubMed (<ArticleSet><Article>) a partir do XML SciELO."""
from lxml import etree as ET

from packtools.sps.formats.pubmed.abstract import xml_pubmed_abstract, xml_pubmed_other_abstract
from packtools.sps.formats.pubmed.article import (
    add_article_id_list,
    add_article_title,
    add_elocation_ids,
    add_languages,
    add_pages,
    add_publication_type,
    add_vernacular_title,
)
from packtools.sps.formats.pubmed.authors import xml_pubmed_author_list
from packtools.sps.formats.pubmed.history import add_history
from packtools.sps.formats.pubmed.journal import add_journal, check_journal
from packtools.sps.formats.pubmed.object_list import xml_pubmed_object_list
from packtools.sps.formats.pubmed.references import (
    xml_pubmed_citations,
    xml_pubmed_title_reference_list,
)
from packtools.sps.models.article_and_subarticles import ArticleAndSubArticles
from packtools.sps.models.article_ids import ArticleIds
from packtools.sps.models.article_titles import ArticleTitles
from packtools.sps.models.dates import ArticleDates
from packtools.sps.models.front_articlemeta_issue import ArticleMetaIssue

DOCTYPE = (
    '<!DOCTYPE ArticleSet PUBLIC "-//NLM//DTD PubMed 3.0//EN" '
    '"https://dtd.nlm.nih.gov/ncbi/pubmed/in/PubMed.dtd">'
)


def pipeline_pubmed(xml_tree, pretty_print=True):
    """Levanta MissingRequiredElementError se falta dado obrigatório de <Journal>."""
    # models usados por mais de uma parte: um só por geração
    issue = ArticleMetaIssue(xml_tree)
    dates = ArticleDates(xml_tree)
    main = ArticleAndSubArticles(xml_tree)
    ids = ArticleIds(xml_tree).data

    article_set = ET.Element("ArticleSet")
    xml_pubmed = ET.SubElement(article_set, "Article")
    add_journal(xml_pubmed, xml_tree, issue, dates)
    check_journal(xml_pubmed)
    titles = ArticleTitles(xml_tree).article_title_dict
    add_article_title(xml_pubmed, titles)
    if main.main_lang != "en":
        add_vernacular_title(xml_pubmed, titles, main.main_lang)
    add_pages(xml_pubmed, issue)
    add_elocation_ids(xml_pubmed, ids)
    add_languages(xml_pubmed, main.data)
    xml_pubmed_author_list(xml_pubmed, xml_tree)
    add_publication_type(xml_pubmed, main.main_article_type)
    add_article_id_list(xml_pubmed, ids)
    add_history(xml_pubmed, dates)
    xml_pubmed_abstract(xml_pubmed, xml_tree)
    xml_pubmed_other_abstract(xml_pubmed, xml_tree)
    xml_pubmed_object_list(xml_pubmed, xml_tree)
    xml_pubmed_title_reference_list(xml_pubmed, xml_tree)
    xml_pubmed_citations(xml_pubmed, xml_tree)
    return ET.tostring(article_set, pretty_print=pretty_print, encoding="unicode", doctype=DOCTYPE)
