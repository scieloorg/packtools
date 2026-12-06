"""XML de depósito na Crossref a partir do XML SciELO (SPS)."""
from packtools.sps.formats.crossref.pipeline import pipeline_crossref

# nomes usados pelos testes atuais; saem à medida que cada módulo for simplificado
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
from packtools.sps.formats.crossref.contributors import xml_crossref_article_contributors_pipe
from packtools.sps.formats.crossref.abstract import xml_crossref_article_abstract_pipe
from packtools.sps.formats.crossref.doi_data import (
    xml_crossref_doi_data_pipe,
    xml_crossref_doi_pipe,
    xml_crossref_resource_pipe,
    xml_crossref_collection_pipe,
)
from packtools.sps.formats.crossref.crossmark import xml_crossref_crossmark_pipe
from packtools.sps.formats.crossref.citations import xml_crossref_article_citations_pipe
