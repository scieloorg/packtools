from lxml import etree as ET

from packtools.sps.formats.crossref.citations import xml_crossref_article_citations_pipe
from packtools.sps.formats.crossref.crossmark import xml_crossref_crossmark_pipe
from packtools.sps.formats.crossref.head import add_head, doi_batch
from packtools.sps.formats.crossref.journal import add_journal_issue, add_journal_metadata
from packtools.sps.formats.crossref.journal_article import add_journal_articles
from packtools.sps.formats.crossref.utils import add
from packtools.sps.models import dates


def pipeline_crossref(xml_tree, data, pretty_print=True):
    """XML de depósito na Crossref (schema 5.5.0), como str."""
    xml_crossref = doi_batch()
    add_head(xml_crossref, data)
    journal = add(add(xml_crossref, "body"), "journal")
    article_dates = dates.ArticleDates(xml_tree)
    add_journal_metadata(journal, xml_tree)
    add_journal_issue(journal, xml_tree, article_dates)
    add_journal_articles(journal, xml_tree, article_dates)
    xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)
    xml_crossref_article_citations_pipe(xml_crossref, xml_tree)
    return ET.tostring(xml_crossref, pretty_print=pretty_print, encoding="utf-8").decode("utf-8")
