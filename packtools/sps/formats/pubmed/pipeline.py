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
from packtools.sps.formats.pubmed.journal import (
    xml_pubmed_issn_pipe,
    xml_pubmed_issue_pipe,
    xml_pubmed_journal_pipe,
    xml_pubmed_journal_title_pipe,
    xml_pubmed_pub_date_pipe,
    xml_pubmed_publisher_name_pipe,
    xml_pubmed_volume_pipe,
)
from packtools.sps.formats.pubmed.object_list import xml_pubmed_object_list
from packtools.sps.formats.pubmed.references import (
    xml_pubmed_citations,
    xml_pubmed_title_reference_list,
)

DOCTYPE = (
    '<!DOCTYPE ArticleSet PUBLIC "-//NLM//DTD PubMed 2.8//EN" '
    '"https://dtd.nlm.nih.gov/ncbi/pubmed/in/PubMed.dtd">'
)


def xml_pubmed_article_pipe():
    return ET.Element("Article")


def pipeline_pubmed(xml_tree, pretty_print=True):
    xml_pubmed = xml_pubmed_article_pipe()
    xml_pubmed_journal_pipe(xml_pubmed)
    xml_pubmed_publisher_name_pipe(xml_pubmed, xml_tree)
    xml_pubmed_journal_title_pipe(xml_pubmed, xml_tree)
    xml_pubmed_issn_pipe(xml_pubmed, xml_tree)
    xml_pubmed_volume_pipe(xml_pubmed, xml_tree)
    xml_pubmed_issue_pipe(xml_pubmed, xml_tree)
    xml_pubmed_pub_date_pipe(xml_pubmed, xml_tree)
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

    article_set = ET.Element("ArticleSet")
    article_set.append(xml_pubmed)
    return ET.tostring(article_set, pretty_print=pretty_print, encoding="unicode", doctype=DOCTYPE)
