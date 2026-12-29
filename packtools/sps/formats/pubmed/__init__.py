"""Formato PubMed: XML de depósito gerado a partir do XML SciELO (SPS)."""
from packtools.sps.formats.pubmed.abstract import xml_pubmed_abstract, xml_pubmed_other_abstract
from packtools.sps.formats.pubmed.article import (
    xml_pubmed_article_id,
    xml_pubmed_article_title_pipe,
    xml_pubmed_elocation_pipe,
    xml_pubmed_first_page_pipe,
    xml_pubmed_language_pipe,
    xml_pubmed_publication_type,
    xml_pubmed_vernacular_title_pipe,
)
from packtools.sps.formats.pubmed.authors import xml_pubmed_author_list
from packtools.sps.formats.pubmed.history import xml_pubmed_history
from packtools.sps.formats.pubmed.journal import MissingRequiredElementError
from packtools.sps.formats.pubmed.object_list import xml_pubmed_object_list
from packtools.sps.formats.pubmed.pipeline import pipeline_pubmed
from packtools.sps.formats.pubmed.references import (
    xml_pubmed_citations,
    xml_pubmed_title_reference_list,
)
