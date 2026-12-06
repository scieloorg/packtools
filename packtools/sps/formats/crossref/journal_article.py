from copy import deepcopy

from lxml import etree as ET

from packtools.sps.formats.crossref.abstract import abstracts
from packtools.sps.formats.crossref.citations import citation_list
from packtools.sps.formats.crossref.contributors import contributors
from packtools.sps.formats.crossref.crossmark import crossmark
from packtools.sps.formats.crossref.doi_data import add_doi_data
from packtools.sps.formats.crossref.utils import add, add_date, add_text
from packtools.sps.models import (
    article_and_subarticles,
    article_ids,
    article_license,
    article_titles,
    front_articlemeta_issue,
)

AI = "{http://www.crossref.org/AccessIndicators.xsd}"
REL = "{http://www.crossref.org/relations.xsd}"


def texts(xml_tree):
    """Dados (lang, article_type, doi) do artigo e das traduções com DOI próprio."""
    items = article_and_subarticles.ArticleAndSubArticles(xml_tree).data
    main, *others = items
    return [main] + [item for item in others if item["article_type"] == "translation" and item["doi"]]


def _add_titles(journal_article, lang, titles, main_lang):
    node = add(journal_article, "titles")
    add(node, "title", (titles.get(lang) or {}).get("plain_text"))
    if lang != main_lang:
        original = (titles.get(main_lang) or {}).get("plain_text")
        add_text(node, "original_language_title", original, language=main_lang)


def _add_pages(journal_article, issue):
    if issue.get("fpage"):
        pages = add(journal_article, "pages")
        add(pages, "first_page", issue["fpage"])
        add_text(pages, "last_page", issue.get("lpage"))


def _add_publisher_item(journal_article, issue, pid):
    if issue.get("elocation_id") or pid:
        publisher_item = add(journal_article, "publisher_item")
        add_text(publisher_item, "item_number", issue.get("elocation_id"), item_number_type="article_number")
        add_text(publisher_item, "identifier", pid, id_type="pii")


def access_indicators(xml_tree):
    """<ai:program>: free_to_read e a licença para vor, am e tdm."""
    program = ET.Element(f"{AI}program", name="AccessIndicators")
    ET.SubElement(program, f"{AI}free_to_read")
    licenses = article_license.ArticleLicense(xml_tree).licenses
    if licenses and licenses[0]["link"]:
        for applies_to in ("vor", "am", "tdm"):
            add(program, f"{AI}license_ref", licenses[0]["link"], applies_to=applies_to)
    return program


def _add_relations(journal_article, text, texts, titles):
    related = [item for item in texts if item is not text and item["doi"]]
    if not related:
        return
    program = add(journal_article, f"{REL}program")
    main = texts[0]
    for item in related:
        if text is main:
            relation = "hasTranslation"
        elif item is main:
            relation = "isTranslationOf"
        else:
            continue
        related_item = add(program, f"{REL}related_item")
        add_text(related_item, f"{REL}description", (titles.get(item["lang"]) or {}).get("plain_text"))
        add(
            related_item,
            f"{REL}intra_work_relation",
            item["doi"],
            **{"relationship-type": relation, "identifier-type": "doi"},
        )
    if not len(program):
        journal_article.remove(program)


def add_journal_articles(journal, xml_tree, article_dates, data):
    """Um <journal_article> para o artigo e para cada tradução com DOI."""
    items = texts(xml_tree)
    main_lang = items[0]["lang"]
    titles = article_titles.ArticleTitles(xml_tree).article_title_dict
    authors = contributors(xml_tree)
    abstract_nodes = abstracts(xml_tree)
    pub_date = article_dates.epub_date_model or article_dates.collection_date_model
    issue = front_articlemeta_issue.ArticleMetaIssue(xml_tree).data
    pid = article_ids.ArticleIds(xml_tree).v2
    license_program = access_indicators(xml_tree)
    crossmark_node = crossmark(xml_tree, article_dates, (data or {}).get("crossmark_policy"))
    if crossmark_node is not None:
        # com crossmark, o ai:program vai em crossmark/custom_metadata
        add(crossmark_node, "custom_metadata").append(license_program)
    citations = citation_list(xml_tree)

    for text in items:
        lang = text["lang"]
        journal_article = add(journal, "journal_article", language=lang, publication_type="full_text")
        _add_titles(journal_article, lang, titles, main_lang)
        for node in (authors, *abstract_nodes):
            if node is not None:
                journal_article.append(deepcopy(node))
        add_date(journal_article, "publication_date", pub_date, media_type="online")
        _add_pages(journal_article, issue)
        _add_publisher_item(journal_article, issue, pid)
        journal_article.append(deepcopy(crossmark_node if crossmark_node is not None else license_program))
        _add_relations(journal_article, text, items, titles)
        add_doi_data(journal_article, text["doi"], pid, lang)
        if citations is not None:
            journal_article.append(deepcopy(citations))
