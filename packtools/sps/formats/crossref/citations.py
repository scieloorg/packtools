from copy import deepcopy

from lxml import etree as ET

from packtools.sps.models import references


def create_journal_title(item, citation):
    """
    Adiciona o título do periódico ao elemento 'citation'

    Parameters
    ----------
    item : dict
        Dicionário com dados de citação, como por exemplo:
        {
            "label": "1",
            "source": "Drug Alcohol Depend.",
            "main_author": {"surname": "Tran", "given_name": "B"},
            "all_authors": [
                {"surname": "Tran", "given_name": "B"},
                {"surname": "Falster", "given_name": "MO"},
                {"surname": "Douglas", "given_name": "K"},
                {"surname": "Blyth", "given_name": "F"},
                {"surname": "Jorm", "given_name": "LR"},
            ],
            "volume": "150",
            "fpage": "85",
            "lpage": "91",
            "year": "2015",
            "article_title": "Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in
                              older ages",
            "mixed_citation": "1. Tran B, Falster MO, Douglas K, Blyth F, Jorm LR. Smoking and potentially preventable
                               hospitalisation: the benefit of smoking cessation in older ages. Drug Alcohol Depend.
                               2015;150:85-91. DOI:\n            https://doi.org/10.1016/j.drugalcdep.2015.02.028",
        }

    citation : lxml.etree._Element
        Elemento xml, como por exemplo:
        <citation key="ref1" />

    Returns
    -------
    lxml.etree._Element
        <citation key="ref1">
            <source>Drug Alcohol Depend.</source>
        </citation>
    """
    if item.get("source") is not None:
        el = ET.Element("journal_title")
        el.text = item.get("source")
        citation.append(el)


def create_author(item, citation):
    """
    Adiciona nome de autor ao elemento 'citation'

    Parameters
    ----------
    item : dict
        Dicionário com dados de citação, como por exemplo:
        {
            "label": "1",
            "source": "Drug Alcohol Depend.",
            "main_author": {"surname": "Tran", "given_name": "B"},
            "all_authors": [
                {"surname": "Tran", "given_name": "B"},
                {"surname": "Falster", "given_name": "MO"},
                {"surname": "Douglas", "given_name": "K"},
                {"surname": "Blyth", "given_name": "F"},
                {"surname": "Jorm", "given_name": "LR"},
            ],
            "volume": "150",
            "fpage": "85",
            "lpage": "91",
            "year": "2015",
            "article_title": "Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in
                              older ages",
            "mixed_citation": "1. Tran B, Falster MO, Douglas K, Blyth F, Jorm LR. Smoking and potentially preventable
                               hospitalisation: the benefit of smoking cessation in older ages. Drug Alcohol Depend.
                               2015;150:85-91. DOI:\n            https://doi.org/10.1016/j.drugalcdep.2015.02.028",
        }

    citation : lxml.etree._Element
        Elemento xml, como por exemplo:
        <citation key="ref1" />

    Returns
    -------
    lxml.etree._Element
        <citation key="ref1">
            <author>Tran B</author>
        </citation>
    """
    try:
        main_author = (item.get("all_authors") or [None])[0]
        el = ET.Element("author")
        el.text = " ".join([main_author.get("surname"), main_author.get("given-names")])
        citation.append(el)
    except (TypeError, AttributeError):
        pass


def create_volume(item, citation):
    """
    Adiciona identificação do volume ao elemento 'citation'

    Parameters
    ----------
    item : dict
        Dicionário com dados de citação, como por exemplo:
        {
            "label": "1",
            "source": "Drug Alcohol Depend.",
            "main_author": {"surname": "Tran", "given_name": "B"},
            "all_authors": [
                {"surname": "Tran", "given_name": "B"},
                {"surname": "Falster", "given_name": "MO"},
                {"surname": "Douglas", "given_name": "K"},
                {"surname": "Blyth", "given_name": "F"},
                {"surname": "Jorm", "given_name": "LR"},
            ],
            "volume": "150",
            "fpage": "85",
            "lpage": "91",
            "year": "2015",
            "article_title": "Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in
                              older ages",
            "mixed_citation": "1. Tran B, Falster MO, Douglas K, Blyth F, Jorm LR. Smoking and potentially preventable
                               hospitalisation: the benefit of smoking cessation in older ages. Drug Alcohol Depend.
                               2015;150:85-91. DOI:\n            https://doi.org/10.1016/j.drugalcdep.2015.02.028",
        }

    citation : lxml.etree._Element
        Elemento xml, como por exemplo:
        <citation key="ref1" />

    Returns
    -------
    lxml.etree._Element
        <citation key="ref1">
            <volume>150</volume>
        </citation>
    """
    if item.get("volume") is not None:
        el = ET.Element("volume")
        el.text = item.get("volume")
        citation.append(el)


def create_issue(item, citation):
    """
    Adiciona identificação do fascículo ao elemento 'citation'

    Parameters
    ----------
    item : dict
        Dicionário com dados de citação, como por exemplo:
        {
            "label": "1",
            "source": "Drug Alcohol Depend.",
            "main_author": {"surname": "Tran", "given_name": "B"},
            "all_authors": [
                {"surname": "Tran", "given_name": "B"},
                {"surname": "Falster", "given_name": "MO"},
                {"surname": "Douglas", "given_name": "K"},
                {"surname": "Blyth", "given_name": "F"},
                {"surname": "Jorm", "given_name": "LR"},
            ],
            "volume": "150",
            "fpage": "85",
            "lpage": "91",
            "year": "2015",
            "issue": "4",
            "article_title": "Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in
                              older ages",
            "mixed_citation": "1. Tran B, Falster MO, Douglas K, Blyth F, Jorm LR. Smoking and potentially preventable
                               hospitalisation: the benefit of smoking cessation in older ages. Drug Alcohol Depend.
                               2015;150:85-91. DOI:\n            https://doi.org/10.1016/j.drugalcdep.2015.02.028",
        }

    citation : lxml.etree._Element
        Elemento xml, como por exemplo:
        <citation key="ref1" />

    Returns
    -------
    lxml.etree._Element
        <citation key="ref1">
            <issue>4</issue>
        </citation>
    """
    if item.get("issue") is not None:
        el = ET.Element("issue")
        el.text = item.get("issue")
        citation.append(el)


def create_first_page(item, citation):
    """
    Adiciona número da primeira página do artigo ao elemento 'citation'

    Parameters
    ----------
    item : dict
        Dicionário com dados de citação, como por exemplo:
        {
            "label": "1",
            "source": "Drug Alcohol Depend.",
            "main_author": {"surname": "Tran", "given_name": "B"},
            "all_authors": [
                {"surname": "Tran", "given_name": "B"},
                {"surname": "Falster", "given_name": "MO"},
                {"surname": "Douglas", "given_name": "K"},
                {"surname": "Blyth", "given_name": "F"},
                {"surname": "Jorm", "given_name": "LR"},
            ],
            "volume": "150",
            "fpage": "85",
            "lpage": "91",
            "year": "2015",
            "issue": "4",
            "article_title": "Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in
                              older ages",
            "mixed_citation": "1. Tran B, Falster MO, Douglas K, Blyth F, Jorm LR. Smoking and potentially preventable
                               hospitalisation: the benefit of smoking cessation in older ages. Drug Alcohol Depend.
                               2015;150:85-91. DOI:\n            https://doi.org/10.1016/j.drugalcdep.2015.02.028",
        }

    citation : lxml.etree._Element
        Elemento xml, como por exemplo:
        <citation key="ref1" />

    Returns
    -------
    lxml.etree._Element
        <citation key="ref1">
            <first_page>85</first_page>
        </citation>
    """
    if item.get("fpage") is not None:
        el = ET.Element("first_page")
        el.text = item.get("fpage")
        citation.append(el)


def create_year(item, citation):
    """
    Adiciona o ano de publicação do artigo ao elemento 'citation'

    Parameters
    ----------
    item : dict
        Dicionário com dados de citação, como por exemplo:
        {
            "label": "1",
            "source": "Drug Alcohol Depend.",
            "main_author": {"surname": "Tran", "given_name": "B"},
            "all_authors": [
                {"surname": "Tran", "given_name": "B"},
                {"surname": "Falster", "given_name": "MO"},
                {"surname": "Douglas", "given_name": "K"},
                {"surname": "Blyth", "given_name": "F"},
                {"surname": "Jorm", "given_name": "LR"},
            ],
            "volume": "150",
            "fpage": "85",
            "lpage": "91",
            "year": "2015",
            "issue": "4",
            "article_title": "Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in
                              older ages",
            "mixed_citation": "1. Tran B, Falster MO, Douglas K, Blyth F, Jorm LR. Smoking and potentially preventable
                               hospitalisation: the benefit of smoking cessation in older ages. Drug Alcohol Depend.
                               2015;150:85-91. DOI:\n            https://doi.org/10.1016/j.drugalcdep.2015.02.028",
        }

    citation : lxml.etree._Element
        Elemento xml, como por exemplo:
        <citation key="ref1" />

    Returns
    -------
    lxml.etree._Element
        <citation key="ref1">
            <year>2015</year>
        </citation>
    """
    if item.get("year") is not None:
        el = ET.Element("cYear")
        el.text = item.get("year")
        citation.append(el)


def create_article_title(item, citation):
    """
    Adiciona o título do artigo ao elemento 'citation'

    Parameters
    ----------
    item : dict
        Dicionário com dados de citação, como por exemplo:
        {
            "label": "1",
            "source": "Drug Alcohol Depend.",
            "main_author": {"surname": "Tran", "given_name": "B"},
            "all_authors": [
                {"surname": "Tran", "given_name": "B"},
                {"surname": "Falster", "given_name": "MO"},
                {"surname": "Douglas", "given_name": "K"},
                {"surname": "Blyth", "given_name": "F"},
                {"surname": "Jorm", "given_name": "LR"},
            ],
            "volume": "150",
            "fpage": "85",
            "lpage": "91",
            "year": "2015",
            "issue": "4",
            "article_title": "Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in
                              older ages",
            "mixed_citation": "1. Tran B, Falster MO, Douglas K, Blyth F, Jorm LR. Smoking and potentially preventable
                               hospitalisation: the benefit of smoking cessation in older ages. Drug Alcohol Depend.
                               2015;150:85-91. DOI:\n            https://doi.org/10.1016/j.drugalcdep.2015.02.028",
        }

    citation : lxml.etree._Element
        Elemento xml, como por exemplo:
        <citation key="ref1" />

    Returns
    -------
    lxml.etree._Element
        <citation key="ref1">
            <article_title>Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in
                              older ages</article_title>
        </citation>
    """
    if item.get("article_title") is not None:
        el = ET.Element("article_title")
        el.text = item.get("article_title")
        citation.append(el)


def get_citation(item):
    """
    Cria o elemento 'citation'.

    Parameters
    ----------
    item : dict
        Dicionário com dados de citação, como por exemplo:
        {
            "label": "1",
            "source": "Drug Alcohol Depend.",
            "main_author": {"surname": "Tran", "given_name": "B"},
            "all_authors": [
                {"surname": "Tran", "given_name": "B"},
                {"surname": "Falster", "given_name": "MO"},
                {"surname": "Douglas", "given_name": "K"},
                {"surname": "Blyth", "given_name": "F"},
                {"surname": "Jorm", "given_name": "LR"},
            ],
            "volume": "150",
            "fpage": "85",
            "lpage": "91",
            "year": "2015",
            "issue": "4",
            "article_title": "Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in
                              older ages",
            "mixed_citation": "1. Tran B, Falster MO, Douglas K, Blyth F, Jorm LR. Smoking and potentially preventable
                               hospitalisation: the benefit of smoking cessation in older ages. Drug Alcohol Depend.
                               2015;150:85-91. DOI:\n            https://doi.org/10.1016/j.drugalcdep.2015.02.028",
        }

    Returns
    -------
    lxml.etree._Element
        <citation key="ref1">
            <journal_title>Drug Alcohol Depend.</journal_title>
            <author>Tran B</author>
            <volume>150</volume>
            <first_page>85</first_page>
            <cYear>2015</cYear>
            <article_title>Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in older ages</article_title>
        </citation>
    """
    citation = ET.Element("citation")
    if item.get("label"):
        citation.set("key", "ref" + item.get("label"))

    create_journal_title(item, citation)
    create_author(item, citation)
    create_volume(item, citation)
    create_issue(item, citation)
    create_first_page(item, citation)
    create_year(item, citation)
    create_article_title(item, citation)

    return citation


def xml_crossref_article_citations_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'citation_list' ao xml_crossref.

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
                <citation_list>
                   <citation key="ref">
                      <journal_title>Circulation</journal_title>
                      <author>Go AS</author>
                      <volume>129</volume>
                      <issue>3</issue>
                      <first_page>e28</first_page>
                      <cYear>2014</cYear>
                      <article_title>Heart disease and stroke statistics-2014 update: a report from the American Heart Association</article_title>
                   </citation>
                   <citation key="ref">
                      <journal_title>Arq Bras Cardiol</journal_title>
                      <author>Albuquerque DC</author>
                      <volume>104</volume>
                      <issue>6</issue>
                      <first_page>433</first_page>
                      <cYear>2015</cYear>
                      <article_title>I Brazilian Registry of Heart Failure - clinical aspects, care quality and hospitalization outcomes</article_title>
                   </citation>
                </citation_list>
             </journal_article>
             <journal_article language="en" publication_type="translation" reference_distribution_opts="any">
                <citation_list>
                   <citation key="ref">
                      <journal_title>Circulation</journal_title>
                      <author>Go AS</author>
                      <volume>129</volume>
                      <issue>3</issue>
                      <first_page>e28</first_page>
                      <cYear>2014</cYear>
                      <article_title>Heart disease and stroke statistics-2014 update: a report from the American Heart Association</article_title>
                   </citation>
                   <citation key="ref">
                      <journal_title>Arq Bras Cardiol</journal_title>
                      <author>Albuquerque DC</author>
                      <volume>104</volume>
                      <issue>6</issue>
                      <first_page>433</first_page>
                      <cYear>2015</cYear>
                      <article_title>I Brazilian Registry of Heart Failure - clinical aspects, care quality and hospitalization outcomes</article_title>
                   </citation>
                </citation_list>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    citations = references.XMLReferences(xml_tree).items
    citation_list = ET.Element("citation_list")
    for item in citations:
        citation = get_citation(item)
        citation_list.append(citation)

    for journal_article in xml_crossref.findall("./body/journal//journal_article"):
        journal_article.append(deepcopy(citation_list))
