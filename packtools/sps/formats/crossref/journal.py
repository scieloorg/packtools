from lxml import etree as ET

from packtools.sps.models import dates, front_articlemeta_issue, journal_meta


def xml_crossref_body_pipe(xml_crossref):
    """
    Adiciona o elemento 'body' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    Returns
    -------
    lxml.etree._Element
        <?xml version="1.0" encoding="UTF-8"?>
        <doi_batch ...>
            </head>
            <body/>
        </doi_batch>
    """
    body = ET.Element("body")

    xml_crossref.append(body)


def xml_crossref_journal_pipe(xml_crossref):
    """
    Adiciona o elemento 'journal' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    Returns
    -------
    lxml.etree._Element
        <?xml version="1.0" encoding="UTF-8"?>
        <doi_batch ...>
            </head>
            <body>
                <journal/>
            </body>
        </doi_batch>
    """
    journal = ET.Element("journal")

    xml_crossref.find("./body").append(journal)


def xml_crossref_journal_metadata_pipe(xml_crossref):
    """
    Adiciona o elemento 'journal_metadata' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    Returns
    -------
    lxml.etree._Element
        <?xml version="1.0" encoding="UTF-8"?>
        <doi_batch ...>
            </head>
            <body>
                <journal>
                    <journal_metadata/>
                </journal>
            </body>
        </doi_batch>
    """
    journal_metadata = ET.Element("journal_metadata")

    xml_crossref.find("./body/journal").append(journal_metadata)


def xml_crossref_journal_title_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'full_title' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    xml_tree : lxml.etree._Element
        Elemento XML no padrão SciELO com os dados de origem

    Returns
    -------
    lxml.etree._Element
        <?xml version="1.0" encoding="UTF-8"?>
        <doi_batch ...>
            </head>
            <body>
                <journal>
                    <journal_metadata/>
                </journal>
            </body>
        </doi_batch>
    """
    titles = journal_meta.Title(xml_tree)
    full_title = ET.Element("full_title")
    full_title.text = titles.journal_title

    xml_crossref.find("./body/journal/journal_metadata").append(full_title)


def xml_crossref_abbreviated_journal_title_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'abbrev_title' ao xml_crossref.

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
             <journal_metadata>
                <abbrev_title>Acta Paul Enferm</abbrev_title>
             </journal_metadata>
          </journal>
       </body>
    </doi_batch>
    """
    titles = journal_meta.Title(xml_tree)
    abbrev_title = ET.Element("abbrev_title")
    abbrev_title.text = titles.abbreviated_journal_title

    xml_crossref.find("./body/journal/journal_metadata").append(abbrev_title)


def xml_crossref_issn_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'issn' ao xml_crossref.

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
             <journal_metadata>
                <issn media_type="electronic">1982-0194</issn>
                <issn media_type="print">0103-2100</issn>
             </journal_metadata>
          </journal>
       </body>
    </doi_batch>
    """
    issns = journal_meta.ISSN(xml_tree)

    issn = ET.Element("issn")
    issn.text = issns.epub
    issn.set("media_type", "electronic")
    xml_crossref.find("./body/journal/journal_metadata").append(issn)

    issn = ET.Element("issn")
    issn.text = issns.ppub
    issn.set("media_type", "print")
    xml_crossref.find("./body/journal/journal_metadata").append(issn)


def xml_crossref_journal_issue_pipe(xml_crossref):
    """
    Adiciona o elemento 'journal_issue' ao xml_crossref.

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
             <journal_issue />
          </journal>
       </body>
    </doi_batch>
    """
    journal_issue = ET.Element("journal_issue")

    xml_crossref.find("./body/journal").append(journal_issue)


def xml_crossref_pubdate_pipe(xml_crossref, xml_tree):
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
    <doi_batch>
       <body>
          <journal>
             <journal_issue>
                <publication_date media_type="online">
                   <year>2022</year>
                </publication_date>
             </journal_issue>
          </journal>
       </body>
    </doi_batch>
    """
    try:
        year = ET.Element("year")
        year.text = dates.ArticleDates(xml_tree).article_date.get("year")

        publication_date = ET.Element("publication_date")
        publication_date.set("media_type", "online")
        publication_date.append(year)

        xml_crossref.find("./body/journal/journal_issue").append(publication_date)

    except AttributeError:
        pass


def xml_crossref_journal_volume_pipe(xml_crossref):
    """
    Adiciona o elemento 'journal_volume' ao xml_crossref.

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
             <journal_issue>
                <journal_volume />
             </journal_issue>
          </journal>
       </body>
    </doi_batch>
    """
    journal_volume = ET.Element("journal_volume")

    xml_crossref.find("./body/journal/journal_issue").append(journal_volume)


def xml_crossref_volume_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'volume' ao xml_crossref.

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
             <journal_issue>
                <journal_volume>
                   <volume>30</volume>
                </journal_volume>
             </journal_issue>
          </journal>
       </body>
    </doi_batch>
    """
    volume = ET.Element("volume")
    volume.text = front_articlemeta_issue.ArticleMetaIssue(xml_tree).volume

    xml_crossref.find("./body/journal/journal_issue/journal_volume").append(volume)


def xml_crossref_issue_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'issue' ao xml_crossref.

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
             <journal_issue>
                <journal_volume>
                   <issue>4</issue>
                </journal_volume>
             </journal_issue>
          </journal>
       </body>
    </doi_batch>
    """
    issue = ET.Element("issue")
    issue.text = front_articlemeta_issue.ArticleMetaIssue(xml_tree).issue

    xml_crossref.find("./body/journal/journal_issue/journal_volume").append(issue)
