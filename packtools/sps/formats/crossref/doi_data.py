from lxml import etree as ET

from packtools.sps.models import article_and_subarticles, article_doi_with_lang, article_ids


def xml_crossref_doi_data_pipe(xml_crossref):
    """
    Adiciona o elemento 'doi_data' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    Returns
    -------
    <?xml version="1.0" encoding="UTF-8"?>
    <doi_batch ...>
       <body>
          <journal>
             <journal_article language="pt" publication_type="research-article" reference_distribution_opts="any">
                <doi_data />
             </journal_article>
             <journal_article language="en" publication_type="translation" reference_distribution_opts="any">
                <doi_data />
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    for journal_article in xml_crossref.findall("./body/journal//journal_article"):
        doi_data = ET.Element("doi_data")
        journal_article.append(doi_data)


def xml_crossref_doi_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'doi' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    xml_tree : lxml.etree._Element
        Elemento XML no padrão SciELO com os dados de origem

    Returns
    -------
    <?xml version="1.0" encoding="UTF-8"?>
    <doi_batch ...>
       <body>
          <journal>
             <journal_article language="pt" publication_type="research-article" reference_distribution_opts="any">
                <doi_data>
                   <doi>10.1590/1982-0194201700050</doi>
                </doi_data>
             </journal_article>
             <journal_article language="en" publication_type="translation" reference_distribution_opts="any">
                <doi_data>
                   <doi />
                </doi_data>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    art_lang = [
        lang.get("lang")
        for lang in article_and_subarticles.ArticleAndSubArticles(xml_tree).data
    ]
    dict_doi = {}
    for d in article_doi_with_lang.DoiWithLang(xml_tree).data:
        dict_doi[d.get("lang")] = d.get("value")
    for lang in art_lang:
        doi = ET.Element("doi")
        doi.text = dict_doi.get(lang)

        xml_crossref.find(
            f"./body/journal/journal_article[@language='{lang}']/doi_data"
        ).append(doi)


def xml_crossref_resource_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'doi' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    xml_tree : lxml.etree._Element
        Elemento XML no padrão SciELO com os dados de origem

    Returns
    -------
    <?xml version="1.0" encoding="UTF-8"?>
    <doi_batch ...>
       <body>
          <journal>
             <journal_article language="pt" publication_type="research-article" reference_distribution_opts="any">
                <doi_data>
                   <resource>http://www.scielo.br/scielo.php?script=sci_arttext&amp;pid=S0103-21002017000400333&amp;tlng=pt</resource>
                </doi_data>
             </journal_article>
             <journal_article language="en" publication_type="translation" reference_distribution_opts="any">
                <doi_data>
                   <resource>http://www.scielo.br/scielo.php?script=sci_arttext&amp;pid=S0103-21002017000400333&amp;tlng=en</resource>
                </doi_data>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    url = "http://www.scielo.br/scielo.php?script=sci_arttext&pid={}&tlng={}"

    art_lang = [
        lang.get("lang")
        for lang in article_and_subarticles.ArticleAndSubArticles(xml_tree).data
    ]
    pid_v2 = article_ids.ArticleIds(xml_tree).v2

    for lang in art_lang:
        resource = ET.Element("resource")
        resource.text = url.format(pid_v2, lang)
        xml_crossref.find(
            f"./body/journal/journal_article[@language='{lang}']/doi_data"
        ).append(resource)


def xml_crossref_collection_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'collection' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    xml_tree : lxml.etree._Element
        Elemento XML no padrão SciELO com os dados de origem

    Returns
    -------
    <?xml version="1.0" encoding="UTF-8"?>
    <doi_batch ...>
       <body>
          <journal>
             <journal_article language="pt" publication_type="research-article" reference_distribution_opts="any">
                <doi_data>
                   <collection property="crawler-based">
                      <item crawler="iParadigms">
                         <resource>http://www.scielo.br/scielo.php?script=sci_pdf&amp;pid=S0103-21002017000400333&amp;tlng=pt</resource>
                      </item>
                   </collection>
                </doi_data>
             </journal_article>
             <journal_article language="en" publication_type="translation" reference_distribution_opts="any">
                <doi_data>
                   <collection property="crawler-based">
                      <item crawler="iParadigms">
                         <resource>http://www.scielo.br/scielo.php?script=sci_pdf&amp;pid=S0103-21002017000400333&amp;tlng=en</resource>
                      </item>
                   </collection>
                </doi_data>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    url = "http://www.scielo.br/scielo.php?script=sci_pdf&pid={}&tlng={}"

    art_lang = [
        lang.get("lang")
        for lang in article_and_subarticles.ArticleAndSubArticles(xml_tree).data
    ]
    pid_v2 = article_ids.ArticleIds(xml_tree).v2

    for lang in art_lang:
        collection = ET.Element("collection")
        collection.set("property", "crawler-based")

        item = ET.Element("item")
        item.set("crawler", "iParadigms")

        resource = ET.Element("resource")
        resource.text = url.format(pid_v2, lang)

        item.append(resource)
        collection.append(item)
        xml_crossref.find(
            f"./body/journal/journal_article[@language='{lang}']/doi_data"
        ).append(collection)
