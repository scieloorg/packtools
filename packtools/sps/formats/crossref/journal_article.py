from copy import deepcopy

from lxml import etree as ET

from packtools.sps.formats.crossref.abstract import abstracts
from packtools.sps.formats.crossref.citations import citation_list
from packtools.sps.formats.crossref.contributors import contributors
from packtools.sps.formats.crossref.crossmark import crossmark
from packtools.sps.formats.crossref.doi_data import add_doi_data
from packtools.sps.formats.crossref.funding import funding
from packtools.sps.formats.crossref.relations import REL, add_related_item, related_items
from packtools.sps.formats.crossref.utils import add, add_date, add_text
from packtools.sps.models import (
    article_and_subarticles,
    article_ids,
    article_license,
    article_titles,
    front_articlemeta_issue,
)

AI = "{http://www.crossref.org/AccessIndicators.xsd}"


def texts(xml_tree):
    """Dados (lang, article_type, doi) do artigo e das traduções com DOI próprio."""
    items = article_and_subarticles.ArticleAndSubArticles(xml_tree).data
    main, *others = items
    return [main] + [item for item in others if item["article_type"] == "translation" and item["doi"]]


def _title(titles, lang):
    return (titles.get(lang) or {}).get("plain_text")


def _add_titles(journal_article, lang, titles, main_lang):
    """Um <titles> com o título do texto (e o original, se for tradução) e um para cada outro idioma."""
    node = add(journal_article, "titles")
    add(node, "title", _title(titles, lang))
    if lang != main_lang:
        add_text(node, "original_language_title", _title(titles, main_lang), language=main_lang)
    for other in titles:
        if other not in (lang, main_lang) and _title(titles, other):
            add(add(journal_article, "titles"), "title", _title(titles, other))


def _add_pages(journal_article, pages):
    if pages["fpage"]:
        node = add(journal_article, "pages")
        add(node, "first_page", pages["fpage"])
        add_text(node, "last_page", pages["lpage"])
        add_text(node, "other_pages", pages["page_range"])


def _add_publisher_item(journal_article, elocation_id, ids):
    if elocation_id or ids.v2 or ids.v3:
        publisher_item = add(journal_article, "publisher_item")
        add_text(publisher_item, "item_number", elocation_id, item_number_type="article_number")
        add_text(publisher_item, "identifier", ids.v2, id_type="pii")
        add_text(publisher_item, "identifier", ids.v3, id_type="other")


def access_indicators(xml_tree):
    """<ai:program>: free_to_read e a licença para vor, am e tdm."""
    program = ET.Element(f"{AI}program", name="AccessIndicators")
    ET.SubElement(program, f"{AI}free_to_read")
    licenses = article_license.ArticleLicense(xml_tree).licenses
    if licenses and licenses[0]["link"]:
        for applies_to in ("vor", "am", "tdm"):
            add(program, f"{AI}license_ref", licenses[0]["link"], applies_to=applies_to)
    return program


def _add_relations(journal_article, text, texts, titles, related):
    """<rel:program>: traduções (hasTranslation, isTranslationOf) e, no artigo, os documentos relacionados."""
    program = ET.Element(f"{REL}program")
    main = texts[0]
    for item in texts:
        if item is text or not item["doi"]:
            continue
        if text is main:
            relation = "hasTranslation"
        elif item is main:
            relation = "isTranslationOf"
        else:
            continue
        add_related_item(program, "intra_work_relation", relation, "doi", item["doi"], _title(titles, item["lang"]))
    if text is main:
        for item in related:
            add_related_item(program, *item)
    if len(program):
        journal_article.append(program)


def add_journal_articles(journal, xml_tree, article_dates, data):
    """Um <journal_article> para o artigo e para cada tradução com DOI."""
    items = texts(xml_tree)
    main_lang = items[0]["lang"]
    titles = article_titles.ArticleTitles(xml_tree).article_title_dict
    authors = contributors(xml_tree)
    abstract_nodes = abstracts(xml_tree)
    pub_date = article_dates.epub_date_model or article_dates.collection_date_model
    accepted = next((date for date in article_dates.history_date_models if date.type == "accepted"), None)
    issue = front_articlemeta_issue.ArticleMetaIssue(xml_tree)
    pages = {
        "fpage": issue.fpage,
        "lpage": issue.lpage,
        "page_range": xml_tree.findtext("front/article-meta/page-range"),
    }
    elocation_id = issue.elocation_id
    ids = article_ids.ArticleIds(xml_tree)
    programs = [node for node in (funding(xml_tree), access_indicators(xml_tree)) if node is not None]
    crossmark_node = crossmark(xml_tree, article_dates, (data or {}).get("crossmark_policy"))
    if crossmark_node is not None:
        # com crossmark, fr:program e ai:program vão em crossmark/custom_metadata
        metadata = crossmark_node.find("custom_metadata")
        if metadata is None:
            metadata = add(crossmark_node, "custom_metadata")
        metadata.extend(programs)
        programs = [crossmark_node]
    related = related_items(xml_tree)
    citations = citation_list(xml_tree)

    for text in items:
        lang = text["lang"]
        journal_article = add(journal, "journal_article", language=lang, publication_type="full_text")
        _add_titles(journal_article, lang, titles, main_lang)
        for node in (authors, *abstract_nodes):
            if node is not None:
                journal_article.append(deepcopy(node))
        add_date(journal_article, "publication_date", pub_date, media_type="online")
        add_date(journal_article, "acceptance_date", accepted)
        _add_pages(journal_article, pages)
        _add_publisher_item(journal_article, elocation_id, ids)
        for node in programs:
            journal_article.append(deepcopy(node))
        _add_relations(journal_article, text, items, titles, related)
        add_doi_data(journal_article, text["doi"], ids.v2, lang, data, ids.v3)
        if citations is not None:
            journal_article.append(deepcopy(citations))
