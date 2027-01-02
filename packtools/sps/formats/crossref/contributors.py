from copy import deepcopy

from lxml import etree as ET

from packtools.sps.models import article_and_subarticles, article_contribs


def get_one_contributor(seq, author):
    """
    Obtem os dados referentes a um autor de uma publicação.

    Parameters
    ----------
    xml_tree : lxml.etree._Element
        Elemento XML no padrão SciELO que será convertido para o padrão CrossRef

    seq : int
        Número que indica a ordem dos autores na publicação

    author: dict
        Dicionário com os dados dos autores da publicação, por exemplo:
        {
            "surname": "Oliveira",
            "given_names": "Josiana Araujo de",
            "rid": "aff1",
            "contrib-type": "author",
        }

    Returns
    -------
    lxml.etree._Element
        <person_name contributor_role="author" sequence="first">
            <given_name>Josiana Araujo de</given_name>
            <surname>Oliveira</surname>
            <affiliation>Universidade do Estado do Rio de Janeiro, Brasil</affiliation>
        </person_name>
    """
    person_name = ET.Element("person_name")

    person_name.set("contributor_role", author.get("contrib_type"))
    if seq == 0:
        person_name.set("sequence", "first")
    else:
        person_name.set("sequence", "additional")

    _given_name = author.get("contrib_name", {}).get("given-names")
    if _given_name:
        given_name = ET.Element("given_name")
        given_name.text = _given_name
        person_name.append(given_name)

    _surname = author.get("contrib_name", {}).get("surname")
    if _surname:
        surname = ET.Element("surname")
        surname.text = _surname
        person_name.append(surname)

    try:
        _author_aff = author.get("affs")[0]
        if _author_aff:
            affiliation = ET.Element("affiliation")
            affiliation.text = ", ".join(
                [_author_aff.get("orgname"), _author_aff.get("country_name")]
            )
            person_name.append(affiliation)
    except TypeError:
        pass

    _orcid = author.get("contrib_ids", {}).get("orcid")
    if _orcid:
        orcid = ET.Element("ORCID")
        orcid.text = "http://orcid.org/" + _orcid
        person_name.append(orcid)

    return person_name


def xml_crossref_article_contributors_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'contributors' ao xml_crossref.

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
                <contributors>
                   <person_name contributor_role="author" sequence="first">
                      <given_name>Josiana Araujo de</given_name>
                      <surname>Oliveira</surname>
                      <affiliation>Universidade do Estado do Rio de Janeiro, Brasil</affiliation>
                   </person_name>
                   <person_name contributor_role="author" sequence="additional">
                      <given_name>Ricardo Gonçalves</given_name>
                      <surname>Cordeiro</surname>
                      <affiliation>Universidade do Estado do Rio de Janeiro, Brasil</affiliation>
                   </person_name>
                   <person_name contributor_role="author" sequence="additional">
                      <given_name>Ronilson Gonçalves</given_name>
                      <surname>Rocha</surname>
                      <affiliation>Universidade do Estado do Rio de Janeiro, Brasil</affiliation>
                   </person_name>
                   <person_name contributor_role="author" sequence="additional">
                      <given_name>Tereza Cristina Felippe</given_name>
                      <surname>Guimarães</surname>
                      <affiliation>Instituto Nacional de Cardiologia, Brasil</affiliation>
                   </person_name>
                   <person_name contributor_role="author" sequence="additional">
                      <given_name>Denilson Campos de</given_name>
                      <surname>Albuquerque</surname>
                      <affiliation>Universidade do Estado do Rio de Janeiro, Brasil</affiliation>
                   </person_name>
                </contributors>
             </journal_article>
             <journal_article language="en" publication_type="translation" reference_distribution_opts="any">
                <contributors>
                   <person_name contributor_role="author" sequence="first">
                      <given_name>Josiana Araujo de</given_name>
                      <surname>Oliveira</surname>
                      <affiliation>Universidade do Estado do Rio de Janeiro, Brasil</affiliation>
                   </person_name>
                   <person_name contributor_role="author" sequence="additional">
                      <given_name>Ricardo Gonçalves</given_name>
                      <surname>Cordeiro</surname>
                      <affiliation>Universidade do Estado do Rio de Janeiro, Brasil</affiliation>
                   </person_name>
                   <person_name contributor_role="author" sequence="additional">
                      <given_name>Ronilson Gonçalves</given_name>
                      <surname>Rocha</surname>
                      <affiliation>Universidade do Estado do Rio de Janeiro, Brasil</affiliation>
                   </person_name>
                   <person_name contributor_role="author" sequence="additional">
                      <given_name>Tereza Cristina Felippe</given_name>
                      <surname>Guimarães</surname>
                      <affiliation>Instituto Nacional de Cardiologia, Brasil</affiliation>
                   </person_name>
                   <person_name contributor_role="author" sequence="additional">
                      <given_name>Denilson Campos de</given_name>
                      <surname>Albuquerque</surname>
                      <affiliation>Universidade do Estado do Rio de Janeiro, Brasil</affiliation>
                   </person_name>
                </contributors>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """

    articles = article_and_subarticles.ArticleAndSubArticles(xml_tree).data


    authors = list(article_contribs.XMLContribs(xml_tree).contribs)

    contributors = ET.Element("contributors")

    for seq, author in enumerate(authors):
        person_name = get_one_contributor(seq, author)
        contributors.append(person_name)

    for article in articles:
        if article.get("article_type") != "reviewer-report":
            xml_crossref.find(
                f"./body/journal/journal_article[@language='{article['lang']}']"
            ).append(deepcopy(contributors))
