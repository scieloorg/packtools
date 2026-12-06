"""Dados do artigo: títulos, primeira página, ELocationID, idiomas, tipo de publicação e ids."""
from lxml import etree as ET

from packtools.sps.models import (
    article_and_subarticles,
    article_ids,
    article_titles,
    front_articlemeta_issue,
)


def get_article_titles(xml_tree):
    title = article_titles.ArticleTitles(xml_tree)

    return title.article_title_dict


def xml_pubmed_article_title_pipe(xml_pubmed, xml_tree):
    """
    <ArticleTitle>
        Spontaneous Coronary Artery Dissection: Are There Differences between Men and Women?
    </ArticleTitle>
    """
    titles = get_article_titles(xml_tree)
    title_by_lang = titles.get("en", {}).get("text")
    if title_by_lang is not None:
        el = ET.Element("ArticleTitle")
        el.text = title_by_lang
        xml_pubmed.append(el)


def xml_pubmed_vernacular_title_pipe(xml_pubmed, xml_tree):
    """
    <VernacularTitle>
        Dissecção Espontânea da Artéria Coronária: Existem Diferenças entre Homens e Mulheres?
    </VernacularTitle>
    """
    main_lang = article_and_subarticles.ArticleAndSubArticles(xml_tree).main_lang
    titles = get_article_titles(xml_tree)
    title_by_lang = titles.get(main_lang, {}).get("text")
    if title_by_lang is not None:
        el = ET.Element("VernacularTitle")
        el.text = title_by_lang
        xml_pubmed.append(el)


def get_first_page(xml_tree):
    issue = front_articlemeta_issue.ArticleMetaIssue(xml_tree)

    return issue.elocation_id


def xml_pubmed_first_page_pipe(xml_pubmed, xml_tree):
    """
    <FirstPage LZero="save">e20220291</FirstPage>
    """
    first_page = get_first_page(xml_tree)
    if first_page is not None:
        el = ET.Element("FirstPage")
        el.set("LZero", "save")
        el.text = first_page
        xml_pubmed.append(el)


def get_elocation(xml_tree):
    ids = article_ids.ArticleIds(xml_tree)

    return ids.data


def add_elocation(xml_pubmed, value, key):
    if value is not None:
        el = ET.Element("ELocationID")
        el.set("EIdType", key)
        el.text = value
        xml_pubmed.append(el)


def xml_pubmed_elocation_pipe(xml_pubmed, xml_tree):
    """
    <ELocationID EIdType="pii">S0001-37652022000501309</ELocationID>
    <ELocationID EIdType="doi">10.1590/0001-3765202220201894</ELocationID>
    """
    ids = get_elocation(xml_tree)
    add_elocation(xml_pubmed, ids.get("v2"), "pii")
    add_elocation(xml_pubmed, ids.get("doi"), "doi")


def get_langs(xml_tree):
    langs = article_and_subarticles.ArticleAndSubArticles(xml_tree)

    return langs.data


def add_langs(xml_pubmed, xml_tree):
    langs = get_langs(xml_tree)
    for lang in langs:
        if lang.get("lang") is not None:
            el = ET.Element("Language")
            el.text = lang.get("lang").upper()
            xml_pubmed.append(el)


def xml_pubmed_language_pipe(xml_pubmed, xml_tree):
    """
    <Language>PT</Language>
    <Language>EN</Language>
    """
    add_langs(xml_pubmed, xml_tree)


def get_publication_type(xml_tree):
    publication_type = article_and_subarticles.ArticleAndSubArticles(
        xml_tree
    ).main_article_type
    if publication_type is not None:
        return publication_type.replace("-", " ").title()


def xml_pubmed_publication_type(xml_pubmed, xml_tree):
    """
    <PublicationType>Journal Article</PublicationType>
    """
    publication_type = get_publication_type(xml_tree)
    if publication_type is not None:
        el = ET.Element("PublicationType")
        el.text = publication_type
        xml_pubmed.append(el)


def get_article_id_pii(xml_tree):
    return article_ids.ArticleIds(xml_tree).v2


def get_article_id_doi(xml_tree):
    return article_ids.ArticleIds(xml_tree).doi


def xml_pubmed_article_id(xml_pubmed, xml_tree):
    """
    <ArticleIdList>
        <ArticleId IdType="pii">S0102-311X2022001205003</ArticleId>
        <ArticleId IdType="doi">10.1590/0102-311XEN083822</ArticleId>
    </ArticleIdList>
    """
    pii = get_article_id_pii(xml_tree)
    doi = get_article_id_doi(xml_tree)
    if pii is not None or doi is not None:
        article_id_list = ET.Element("ArticleIdList")
        if pii is not None:
            article_id = ET.Element("ArticleId")
            article_id.set("IdType", "pii")
            article_id.text = pii
            article_id_list.append(article_id)
        if doi is not None:
            article_id = ET.Element("ArticleId")
            article_id.set("IdType", "doi")
            article_id.text = doi
            article_id_list.append(article_id)
        xml_pubmed.append(article_id_list)


def xml_pubmed_copyright_information(xml_pubmed, xml_tree):
    ...
    # TODO
    # The Copyright information associated with this article.
    # There is no example of using this value in the files.


def xml_pubmed_coi_statement(xml_pubmed, xml_tree):
    ...
    # TODO
    # The Conflict of Interest statement associated with this article.
    # There is no example of using this value in the files.
