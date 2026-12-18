from packtools.sps.validation import xml_validations
from packtools.sps.validation.xml_validator_rules import (
    flatten_rules,
    get_default_rules,
    unreported_error_levels,
)


def is_reported(item, unreported):
    """
    ``False`` para o resultado de uma validação cujo nível está em
    ``unreported`` (inclusive quando ``response`` é ``OK``).
    """
    return item.get("error_level", item.get("response")) not in unreported


def reported(items, unreported):
    """Os itens de ``items`` cujo nível não está em ``unreported``."""
    for item in items:
        if item and is_reported(item, unreported):
            yield item


def get_validation_results(xmltree, params):
    """
    Resultados das validações de ``xmltree`` (``validate_xml_content``), um a
    um, com o grupo.
    """
    for result in validate_xml_content(xmltree, params):
        try:
            group = None
            group = result["group"]
            for index, item in enumerate(result["items"]):
                if not item:
                    continue
                try:
                    data = {}
                    data.update(item)
                    data["group"] = group
                    yield data
                except Exception as e:
                    data = {
                        "response": "exception",
                        "group": group,
                        "error": str(e),
                        "type": str(type(e)),
                    }
                    data.update(item)
                    yield data
        except Exception as e:
            yield {
                "response": "exception",
                "group": group,
                "error": str(e),
                "type": str(type(e)),
            }


def validate_xml_content(xmltree, rules):
    """
    Validações de ``xmltree`` por grupo (``{"group": ..., "items": ...}``),
    sem os resultados de nível não reportado, inclusive ``OK``:
    ``error_level_rules.unreported_error_levels`` de ``rules`` ou, se ausente,
    de ``error_level_rules.json`` (hoje ``["IGNORED"]``). O packtools não
    devolve esses níveis.
    """
    params = get_default_rules()
    # regras do app podem vir no formato dos *_rules.json (com guide)
    params.update(flatten_rules(rules))
    unreported = unreported_error_levels(params)
    for result in _validate_xml_content(xmltree, params):
        yield {**result, "items": reported(result["items"], unreported)}


def _validate_xml_content(xmltree, params):
    yield {
        "group": "journal-meta",
        "items": xml_validations.validate_journal_meta(xmltree, params),
    }
    yield {
        "group": "bibliographic strip",
        "items": xml_validations.validate_bibliographic_strip(xmltree, params),
    }
    yield {
        "group": "article attributes",
        "items": xml_validations.validate_article(xmltree, params),
    }
    yield {
        "group": "article-id",
        "items": xml_validations.validate_article_ids(xmltree, params),
    }
    yield {
        "group": "article dates",
        "items": xml_validations.validate_article_dates(xmltree, params),
    }
    yield {
        "group": "history",
        "items": xml_validations.validate_history(xmltree, params),
    }
    yield {
        "group": "article languages",
        "items": xml_validations.validate_article_languages(xmltree, params),
    }
    yield {
        "group": "article languages",
        "items": xml_validations.validate_metadata_languages(xmltree, params),
    }
    yield {
        "group": "subject",
        "items": xml_validations.validate_article_toc_sections(xmltree, params),
    }
    yield {
        "group": "article-type",
        "items": xml_validations.validate_article_type(xmltree, params),
    }
    yield {
        "group": "contrib",
        "items": xml_validations.validate_article_contribs(xmltree, params),
    }
    yield {
        "group": "aff",
        "items": xml_validations.validate_affiliations(xmltree, params),
    }
    yield {
        "group": "author-notes",
        "items": xml_validations.validate_author_notes(xmltree, params),
    }
    yield {
        "group": "abstract",
        "items": xml_validations.validate_abstracts(xmltree, params),
    }
    yield {
        "group": "open science",
        "items": xml_validations.validate_open_science_actions(xmltree, params),
    }
    yield {
        "group": "funding data",
        "items": xml_validations.validate_funding_data(xmltree, params),
    }
    yield {
        "group": "id and rid",
        "items": xml_validations.validate_id_and_rid_match(xmltree, params),
    }
    yield {"group": "fig", "items": xml_validations.validate_figs(xmltree, params)}
    yield {
        "group": "table-wrap",
        "items": xml_validations.validate_tablewraps(xmltree, params),
    }
    yield {
        "group": "alternatives",
        "items": xml_validations.validate_alternatives(xmltree, params),
    }
    yield {
        "group": "disp-formula",
        "items": xml_validations.validate_equations(xmltree, params),
    }
    yield {
        "group": "inline-formula",
        "items": xml_validations.validate_inline_equations(xmltree, params),
    }
    yield {
        "group": "reference",
        "items": xml_validations.validate_references(xmltree, params),
    }
    yield {
        "group": "related-article",
        "items": xml_validations.validate_related_articles(xmltree, params),
    }
    yield {
        "group": "fn",
        "items": xml_validations.validate_fns(xmltree, params),
    }
    yield {
        "group": "reviewer-report",
        "items": xml_validations.validate_peer_reviews(xmltree, params),
    }
    yield {
        "group": "accessibility",
        "items": xml_validations.validate_accessibility_data(xmltree, params),
    }
    yield {
        "group": "media",
        "items": xml_validations.validate_media(xmltree, params),
    }
    yield {
        "group": "app",
        "items": xml_validations.validate_app_group(xmltree, params),
    }
    yield {
        "group": "supplementary-material",
        "items": xml_validations.validate_supplementary_materials(xmltree, params),
    }
    yield {
        "group": "ext-link",
        "items": xml_validations.validate_ext_links(xmltree, params),
    }
    yield {
        "group": "list",
        "items": xml_validations.validate_lists(xmltree, params),
    }
    yield {
        "group": "graphic",
        "items": xml_validations.validate_graphics(xmltree, params),
    }
    yield {
        "group": "crossref",
        "items": xml_validations.validate_crossref(xmltree, params),
    }
    yield {
        "group": "file name",
        "items": xml_validations.validate_file_names(xmltree, params),
    }
    yield {
        "group": "response",
        "items": xml_validations.validate_response(xmltree, params),
    }
    yield {
        "group": "sec",
        "items": xml_validations.validate_secs(xmltree, params),
    }
    yield {
        "group": "product",
        "items": xml_validations.validate_products(xmltree, params),
    }
    yield {
        "group": "permissions",
        "items": xml_validations.validate_permissions(xmltree, params),
    }
