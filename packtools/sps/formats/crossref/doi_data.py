from packtools.sps.formats.crossref.utils import add

URL = "http://www.scielo.br/scielo.php?script={script}&pid={pid}&tlng={lang}"


def add_doi_data(journal_article, doi, pid, lang):
    """<doi_data>: DOI, URL do texto e, em collection, a URL do PDF (para o iParadigms)."""
    doi_data = add(journal_article, "doi_data")
    add(doi_data, "doi", doi)
    add(doi_data, "resource", URL.format(script="sci_arttext", pid=pid, lang=lang))
    collection = add(doi_data, "collection", property="crawler-based")
    item = add(collection, "item", crawler="iParadigms")
    add(item, "resource", URL.format(script="sci_pdf", pid=pid, lang=lang))
    return doi_data
