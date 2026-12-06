from lxml import etree as ET

from packtools.sps.models import (
    article_and_subarticles,
    article_doi_with_lang,
    article_ids,
    article_license,
    article_titles,
    dates,
    front_articlemeta_issue,
)


def xml_crossref_journal_article_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'journal_article' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    xml_tree : lxml.etree._Element
        Elemento XML no padrão SciELO com os dados de origem

    Returns
    -------
    <?xml version="1.0" encoding="UTF-8"?>
    <doi_batch>
       <body>
          <journal>
             <journal_article language="en" publication_type="research-article" reference_distribution_opts="any" />
             <journal_article language="pt" publication_type="translation" reference_distribution_opts="any" />
          </journal>
       </body>
    </doi_batch>
    """
    articles = article_and_subarticles.ArticleAndSubArticles(xml_tree).data
    for article in articles:
        journal_article = ET.Element("journal_article")
        journal_article.set("language", article["lang"])
        journal_article.set("publication_type", article["article_type"])
        journal_article.set("reference_distribution_opts", "any")
        xml_crossref.find("./body/journal").append(journal_article)


def xml_crossref_article_titles_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'titles' ao xml_crossref.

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
                <titles>
                   <title>Impacto do monitoramento telefônico em pacientes com insuficiência cardíaca: ensaio clínico randomizado</title>
                   <original_language_title language="en">Impact of telephone monitoring on patients with heart failure: a randomized clinical trial</original_language_title>
                </titles>
             </journal_article>
             <journal_article language="en" publication_type="translation" reference_distribution_opts="any">
                <titles>
                   <title>Impact of telephone monitoring on patients with heart failure: a randomized clinical trial</title>
                   <original_language_title language="pt">Impacto do monitoramento telefônico em pacientes com insuficiência cardíaca: ensaio clínico randomizado</original_language_title>
                </titles>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    art_titles = article_titles.ArticleTitles(xml_tree).article_title_dict

    art_lang = [
        lang.get("lang")
        for lang in article_and_subarticles.ArticleAndSubArticles(xml_tree).data
    ]

    for lang in art_lang:
        titles = ET.Element("titles")
        title = ET.Element("title")
        title.text = art_titles.get(lang, {}).get("text")
        titles.append(title)
        original_language_title = ET.Element("original_language_title")
        orig_lang = "pt" if lang == "en" else "en"
        original_language_title.set("language", orig_lang)
        original_language_title.text = art_titles.get(orig_lang, {}).get("text")
        titles.append(original_language_title)
        xml_crossref.find(f"./body/journal/journal_article[@language='{lang}']").append(
            titles
        )


def xml_crossref_article_pubdate_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'publication_date' ao xml_crossref.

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
                <publication_date media_type="online">
                   <year>2017</year>
                </publication_date>
             </journal_article>
             <journal_article language="en" publication_type="translation" reference_distribution_opts="any">
                <publication_date media_type="online">
                   <year>2017</year>
                </publication_date>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    articles = article_and_subarticles.ArticleAndSubArticles(xml_tree).data
    pub_date = dates.ArticleDates(xml_tree).collection_date

    for article in articles:
        publication_date = ET.Element("publication_date")
        publication_date.set("media_type", "online")

        year = ET.Element("year")
        year.text = pub_date.get("year")

        publication_date.append(year)

        xml_crossref.find(
            f"./body/journal/journal_article[@language='{article['lang']}']"
        ).append(publication_date)


def xml_crossref_pages_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'pages' ao xml_crossref.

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
                <pages>
                   <first_page>333</first_page>
                   <last_page>342</last_page>
                </pages>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    _data = front_articlemeta_issue.ArticleMetaIssue(xml_tree).data

    page = ET.Element("pages")
    fpage = ET.Element("first_page")
    lpage = ET.Element("last_page")
    fpage.text = _data.get("fpage")
    lpage.text = _data.get("lpage")
    page.append(fpage)
    page.append(lpage)
    xml_crossref.find("./body/journal/journal_article").append(page)


def xml_crossref_pid_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'publisher_item' ao xml_crossref.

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
                <publisher_item>
                   <identifier id_type="pii">S0103-21002017000400333</identifier>
                </publisher_item>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    pid_v2 = article_ids.ArticleIds(xml_tree).v2

    identifier = ET.Element("identifier")
    identifier.set("id_type", "pii")
    identifier.text = pid_v2

    publisher_item = ET.Element("publisher_item")
    publisher_item.append(identifier)

    xml_crossref.find("./body/journal/journal_article").append(publisher_item)


def xml_crossref_elocation_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'item_number' ao xml_crossref.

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
                <publisher_item>
                   <item_number item_number_type="article_number" />
                </publisher_item>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    _data = front_articlemeta_issue.ArticleMetaIssue(xml_tree).data

    item_number = ET.Element("item_number")
    item_number.set("item_number_type", "article_number")
    item_number.text = _data.get("elocation_id")
    xml_crossref.find("./body/journal/journal_article/publisher_item").append(
        item_number
    )


def xml_crossref_permissions_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'program' ao xml_crossref.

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
                <ai:program name="AccessIndicators">
                   <ai:free_to_read />
                   <ai:license_ref applies_to="vor">https://creativecommons.org/licenses/by/4.0/</ai:license_ref>
                   <ai:license_ref applies_to="am">https://creativecommons.org/licenses/by/4.0/</ai:license_ref>
                   <ai:license_ref applies_to="tdm">https://creativecommons.org/licenses/by/4.0/</ai:license_ref>
                </ai:program>
             </journal_article>
             <journal_article language="en" publication_type="translation" reference_distribution_opts="any">
                <ai:program name="AccessIndicators">
                   <ai:free_to_read />
                   <ai:license_ref applies_to="vor">https://creativecommons.org/licenses/by/4.0/</ai:license_ref>
                   <ai:license_ref applies_to="am">https://creativecommons.org/licenses/by/4.0/</ai:license_ref>
                   <ai:license_ref applies_to="tdm">https://creativecommons.org/licenses/by/4.0/</ai:license_ref>
                </ai:program>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    art_license = list(article_license.ArticleLicense(xml_tree).licenses)

    articles = article_and_subarticles.ArticleAndSubArticles(xml_tree).data

    for article in articles:
        free_to_read = ET.Element(
            "{http://www.crossref.org/AccessIndicators.xsd}free_to_read"
        )

        program = ET.Element("{http://www.crossref.org/AccessIndicators.xsd}program")
        program.set("name", "AccessIndicators")
        program.append(free_to_read)

        for context in ["vor", "am", "tdm"]:
            license_ref = ET.Element(
                "{http://www.crossref.org/AccessIndicators.xsd}license_ref"
            )
            license_ref.set("applies_to", context)
            license_ref.text = art_license[0].get("link")
            program.append(license_ref)

        xml_crossref.find(
            f"./body/journal/journal_article[@language='{article['lang']}']"
        ).append(program)


def xml_crossref_program_related_item_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'program' ao xml_crossref.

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
                <program xmlns="http://www.crossref.org/relations.xsd">
                   <related_item>
                      <description>Impact of telephone monitoring on patients with heart failure: a randomized clinical trial</description>
                      <intra_work_relation relationship-type="hasTranslation" identifier-type="doi" />
                   </related_item>
                </program>
             </journal_article>
             <journal_article language="en" publication_type="translation" reference_distribution_opts="any">
                <program xmlns="http://www.crossref.org/relations.xsd">
                   <related_item>
                      <description>Impacto do monitoramento telefônico em pacientes com insuficiência cardíaca: ensaio clínico randomizado</description>
                      <intra_work_relation relationship-type="isTranslationOf" identifier-type="doi">10.1590/1982-0194201700050</intra_work_relation>
                   </related_item>
                </program>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    art_titles = article_titles.ArticleTitles(xml_tree).article_title_dict

    art_lang = [
        lang.get("lang")
        for lang in article_and_subarticles.ArticleAndSubArticles(xml_tree).data
    ]
    doi = {}
    for d in article_doi_with_lang.DoiWithLang(xml_tree).data:
        doi[d.get("lang")] = d.get("value")
    for lang in art_lang:
        related_item = ET.Element("related_item")

        orig_lang = "pt" if lang == "en" else "en"
        description = ET.Element("description")
        description.text = art_titles.get(orig_lang, {}).get("text")

        intra_work_relation = ET.Element("intra_work_relation")
        intra_work_relation_type = (
            "isTranslationOf" if lang == "en" else "hasTranslation"
        )
        intra_work_relation.set("relationship-type", intra_work_relation_type)
        intra_work_relation.set("identifier-type", "doi")
        intra_work_relation.text = doi.get(orig_lang)

        related_item.append(description)
        related_item.append(intra_work_relation)

        program = ET.Element("program")
        program.set("xmlns", "http://www.crossref.org/relations.xsd")
        program.append(related_item)

        xml_crossref.find(f"./body/journal/journal_article[@language='{lang}']").append(
            program
        )
