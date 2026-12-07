from packtools.sps.formats.crossref.utils import add

# Modelos de URL; data pode substituí-los (resource_url, pdf_url) e informar xml_url.
# Campos disponíveis: {pid} (v2), {pid_v3}, {lang} e {doi}.
URLS = {
    "resource_url": "http://www.scielo.br/scielo.php?script=sci_arttext&pid={pid}&tlng={lang}",
    "pdf_url": "http://www.scielo.br/scielo.php?script=sci_pdf&pid={pid}&tlng={lang}",
}


def urls(data, **values):
    """{resource_url, pdf_url, xml_url} com os modelos de data (ou os de URLS) preenchidos."""
    data = data or {}
    templates = {key: data.get(key) or URLS.get(key) for key in ("resource_url", "pdf_url", "xml_url")}
    return {key: template and template.format(**values) for key, template in templates.items()}


def _add_text_mining(doi_data, pdf_url, xml_url):
    collection = add(doi_data, "collection", property="text-mining")
    for url, mime_type in ((pdf_url, "application/pdf"), (xml_url, "application/xml")):
        if url:
            add(add(collection, "item"), "resource", url, mime_type=mime_type, content_version="vor")


def add_doi_data(journal_article, doi, pid, lang, data=None, pid_v3=None):
    """<doi_data>: DOI, URL do texto e as coleções crawler-based (PDF, para o iParadigms)
    e text-mining (PDF e, se houver, XML)."""
    found = urls(data, pid=pid, pid_v3=pid_v3, lang=lang, doi=doi)
    doi_data = add(journal_article, "doi_data")
    add(doi_data, "doi", doi)
    add(doi_data, "resource", found["resource_url"])
    if found["pdf_url"]:
        collection = add(doi_data, "collection", property="crawler-based")
        add(add(collection, "item", crawler="iParadigms"), "resource", found["pdf_url"])
    if found["pdf_url"] or found["xml_url"]:
        _add_text_mining(doi_data, found["pdf_url"], found["xml_url"])
    return doi_data
