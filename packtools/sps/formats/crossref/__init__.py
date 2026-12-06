"""XML de depósito na Crossref a partir do XML SciELO (SPS)."""
from packtools.sps.formats.crossref.pipeline import pipeline_crossref

# nomes usados pelos testes atuais; saem à medida que cada módulo for simplificado
from packtools.sps.formats.crossref.crossmark import xml_crossref_crossmark_pipe
from packtools.sps.formats.crossref.citations import xml_crossref_article_citations_pipe
