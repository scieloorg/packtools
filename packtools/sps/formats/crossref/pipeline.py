from lxml import etree as ET

from packtools.sps.formats.crossref.head import (
    setup_doi_batch_pipe,
    xml_crossref_head_pipe,
    xml_crossref_doi_batch_id_pipe,
    xml_crossref_timestamp_pipe,
    xml_crossref_depositor_pipe,
    xml_crossref_registrant_pipe,
)
from packtools.sps.formats.crossref.journal import (
    xml_crossref_body_pipe,
    xml_crossref_journal_pipe,
    xml_crossref_journal_metadata_pipe,
    xml_crossref_journal_title_pipe,
    xml_crossref_abbreviated_journal_title_pipe,
    xml_crossref_issn_pipe,
    xml_crossref_journal_issue_pipe,
    xml_crossref_pubdate_pipe,
    xml_crossref_journal_volume_pipe,
    xml_crossref_volume_pipe,
    xml_crossref_issue_pipe,
)
from packtools.sps.formats.crossref.journal_article import (
    xml_crossref_journal_article_pipe,
    xml_crossref_article_titles_pipe,
    xml_crossref_article_pubdate_pipe,
    xml_crossref_pages_pipe,
    xml_crossref_pid_pipe,
    xml_crossref_elocation_pipe,
    xml_crossref_permissions_pipe,
    xml_crossref_program_related_item_pipe,
)
from packtools.sps.formats.crossref.contributors import (
    xml_crossref_article_contributors_pipe,
)
from packtools.sps.formats.crossref.abstract import (
    xml_crossref_article_abstract_pipe,
)
from packtools.sps.formats.crossref.doi_data import (
    xml_crossref_doi_data_pipe,
    xml_crossref_doi_pipe,
    xml_crossref_resource_pipe,
    xml_crossref_collection_pipe,
)
from packtools.sps.formats.crossref.crossmark import (
    xml_crossref_crossmark_pipe,
)
from packtools.sps.formats.crossref.citations import (
    xml_crossref_article_citations_pipe,
)


def pipeline_crossref(xml_tree, data, pretty_print=True):
    xml_crossref = setup_doi_batch_pipe()
    xml_crossref_head_pipe(xml_crossref)
    xml_crossref_doi_batch_id_pipe(xml_crossref)
    xml_crossref_timestamp_pipe(xml_crossref)
    xml_crossref_depositor_pipe(xml_crossref, data)
    xml_crossref_registrant_pipe(xml_crossref, data)
    xml_crossref_body_pipe(xml_crossref)
    xml_crossref_journal_pipe(xml_crossref)
    xml_crossref_journal_metadata_pipe(xml_crossref)
    xml_crossref_journal_title_pipe(xml_crossref, xml_tree)
    xml_crossref_abbreviated_journal_title_pipe(xml_crossref, xml_tree)
    xml_crossref_issn_pipe(xml_crossref, xml_tree)
    xml_crossref_journal_issue_pipe(xml_crossref)
    xml_crossref_pubdate_pipe(xml_crossref, xml_tree)
    xml_crossref_journal_volume_pipe(xml_crossref)
    xml_crossref_volume_pipe(xml_crossref, xml_tree)
    xml_crossref_issue_pipe(xml_crossref, xml_tree)
    xml_crossref_journal_article_pipe(xml_crossref, xml_tree)
    xml_crossref_article_titles_pipe(xml_crossref, xml_tree)
    xml_crossref_article_contributors_pipe(xml_crossref, xml_tree)
    xml_crossref_article_abstract_pipe(xml_crossref, xml_tree)
    xml_crossref_article_pubdate_pipe(xml_crossref, xml_tree)
    xml_crossref_pages_pipe(xml_crossref, xml_tree)
    xml_crossref_pid_pipe(xml_crossref, xml_tree)
    xml_crossref_elocation_pipe(xml_crossref, xml_tree)
    xml_crossref_permissions_pipe(xml_crossref, xml_tree)
    xml_crossref_program_related_item_pipe(xml_crossref, xml_tree)
    xml_crossref_doi_data_pipe(xml_crossref)
    xml_crossref_doi_pipe(xml_crossref, xml_tree)
    xml_crossref_resource_pipe(xml_crossref, xml_tree)
    xml_crossref_collection_pipe(xml_crossref, xml_tree)
    xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)
    xml_crossref_article_citations_pipe(xml_crossref, xml_tree)
    xml_crossref_close_pipe(xml_crossref)

    xml_tree = ET.ElementTree(xml_crossref)
    return ET.tostring(xml_tree, pretty_print=pretty_print, encoding="utf-8").decode(
        "utf-8"
    )


def xml_crossref_close_pipe(xml_crossref):
    return '<?xml version="1.0" encoding="utf-8"?>' + ET.tostring(
        xml_crossref, encoding="utf-8", pretty_print=True
    ).decode("utf-8")
