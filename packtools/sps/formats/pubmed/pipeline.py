"""Monta o XML PubMed (<ArticleSet><Article>) a partir do XML SciELO."""
from lxml import etree as ET

from packtools.sps.formats.pubmed.abstract import xml_pubmed_abstract, xml_pubmed_other_abstract
from packtools.sps.formats.pubmed.article import (
    xml_pubmed_article_id,
    xml_pubmed_article_title_pipe,
    xml_pubmed_coi_statement,
    xml_pubmed_copyright_information,
    xml_pubmed_elocation_pipe,
    xml_pubmed_first_page_pipe,
    xml_pubmed_language_pipe,
    xml_pubmed_publication_type,
)
from packtools.sps.formats.pubmed.authors import xml_pubmed_author_list
from packtools.sps.formats.pubmed.history import xml_pubmed_history
from packtools.sps.formats.pubmed.journal import add_journal, check_journal
from packtools.sps.formats.pubmed.object_list import xml_pubmed_object_list
from packtools.sps.formats.pubmed.references import (
    xml_pubmed_citations,
    xml_pubmed_title_reference_list,
)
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

    article_set = ET.Element("ArticleSet")
    xml_pubmed = ET.SubElement(article_set, "Article")
    add_journal(xml_pubmed, xml_tree, issue, dates)
    check_journal(xml_pubmed)
    xml_pubmed_article_title_pipe(xml_pubmed, xml_tree)
    xml_pubmed_first_page_pipe(xml_pubmed, xml_tree)
    xml_pubmed_elocation_pipe(xml_pubmed, xml_tree)
    xml_pubmed_language_pipe(xml_pubmed, xml_tree)
    xml_pubmed_author_list(xml_pubmed, xml_tree)
    xml_pubmed_publication_type(xml_pubmed, xml_tree)
    xml_pubmed_article_id(xml_pubmed, xml_tree)
    xml_pubmed_history(xml_pubmed, xml_tree)
    xml_pubmed_abstract(xml_pubmed, xml_tree)
    xml_pubmed_other_abstract(xml_pubmed, xml_tree)
    xml_pubmed_copyright_information(xml_pubmed, xml_tree)
    xml_pubmed_coi_statement(xml_pubmed, xml_tree)
    xml_pubmed_object_list(xml_pubmed, xml_tree)
    xml_pubmed_title_reference_list(xml_pubmed, xml_tree)
    xml_pubmed_citations(xml_pubmed, xml_tree)
    return ET.tostring(article_set, pretty_print=pretty_print, encoding="unicode", doctype=DOCTYPE)
