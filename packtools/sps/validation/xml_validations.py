from packtools.sps.validation.aff import FulltextAffiliationsValidation
from packtools.sps.validation.article_abstract import (
    XMLAbstractsValidation,
)
from packtools.sps.validation.article_and_subarticles import (
    ArticleIdValidation,
    ArticleLangValidation,
    ArticleTypeValidation,
    JATSAndDTDVersionValidation,
)
from packtools.sps.validation.article_contribs import XMLContribsValidation
from packtools.sps.validation.article_data_availability import (
    DataAvailabilityValidation,
)
from packtools.sps.validation.article_doi import ArticleDoiValidation
from packtools.sps.validation.article_toc_sections import XMLTocSectionsValidation
from packtools.sps.validation.article_xref import ArticleXrefValidation
from packtools.sps.validation.author_notes import XMLAuthorNotesValidation
from packtools.sps.validation.dates import FulltextDatesValidation
from packtools.sps.validation.fig import ArticleFigValidation
from packtools.sps.validation.fn import XMLFnGroupValidation
from packtools.sps.validation.formula import (
    ArticleDispFormulaValidation,
    ArticleInlineFormulaValidation,
)
from packtools.sps.validation.front_articlemeta_issue import (
    PaginationValidation,
    IssueValidation,
)
from packtools.sps.validation.funding_group import FundingGroupValidation
from packtools.sps.validation.journal_meta import XMLJournalMetaValidation
from packtools.sps.validation.metadata_langs import MetadataLanguagesValidation
from packtools.sps.validation.peer_review import XMLPeerReviewValidation
from packtools.sps.validation.references import ReferencesValidation
from packtools.sps.validation.related_articles import XMLRelatedArticlesValidation
from packtools.sps.validation.tablewrap import ArticleTableWrapValidation
from packtools.sps.validation.alternatives import XMLAlternativesValidation

from packtools.sps.validation.media import XMLMediaValidation
from packtools.sps.validation.accessibility_data import XMLAccessibilityDataValidation
from packtools.sps.validation.app_group import AppValidation

from packtools.sps.validation.supplementary_material import XmlSupplementaryMaterialValidation
from packtools.sps.validation.history import HistoryValidation
from packtools.sps.validation.ext_link import ExtLinkValidation
from packtools.sps.validation.list import ArticleListValidation
from packtools.sps.validation.graphic import XMLGraphicValidation
from packtools.sps.validation.crossref import XMLCrossrefValidation
from packtools.sps.validation.file_name import XMLFileNameValidation
from packtools.sps.validation.response import ResponseValidation
from packtools.sps.validation.sec import XMLSecValidation
from packtools.sps.validation.product import ArticleProductValidation
from packtools.sps.validation.permissions import PermissionsValidation


def validate_affiliations(xmltree, params):
    aff_rules = {}
    aff_rules.update(params["aff_rules"])
    aff_rules["country_codes_list"] = params["country_codes_list"]
    validator = FulltextAffiliationsValidation(xmltree, aff_rules)
    yield from validator.validate()


def validate_abstracts(xmltree, params):
    validator = XMLAbstractsValidation(xmltree, params)
    yield from validator.validate()


def validate_article(xmltree, params):
    validator = JATSAndDTDVersionValidation(xmltree, params["article_rules"])
    yield from validator.validate()
    yield from validator.validate_sps_version_is_current()


def validate_article_languages(xmltree, params):
    rules = {}
    rules.update(params["article_languages_rules"])
    rules["language_codes_list"] = params["language_codes_list"]
    validator = ArticleLangValidation(xmltree, rules)
    yield from validator.validate_language()


def validate_article_type(xmltree, params):
    validator = ArticleTypeValidation(xmltree, params["article_type_rules"])
    yield from validator.validate_article_type()
    yield from validator.validate_article_type_vs_subject_similarity()


def validate_article_ids(xmltree, params):

    validator = ArticleIdValidation(xmltree, params["article_ids_rules"])
    yield from validator.validate_article_id_other()

    # cópia: não altera as regras compartilhadas
    article_doi_rules = {**params["article_doi_rules"]}
    if params.get("doi_api_get"):
        article_doi_rules["doi_api_get"] = params["doi_api_get"]
    validator = ArticleDoiValidation(xmltree, article_doi_rules)
    yield from validator.validate()


def validate_references(xmltree, params):
    references_rules = params["references_rules"]
    validator = ReferencesValidation(xmltree, references_rules)
    yield from validator.validate()


def validate_article_contribs(xmltree, params):
    rules = {}
    rules.update(params["article_contribs_rules"])

    # callable (customized) which checks orcid is registered
    rules["is_orcid_registered"] = params.get("is_orcid_registered")
    validator = XMLContribsValidation(xmltree, rules)
    yield from validator.validate()


def validate_open_science_actions(xmltree, params):
    data_availability_rules = params["data_availability_rules"]

    validator = DataAvailabilityValidation(xmltree, data_availability_rules)
    yield from validator.validate_data_availability()

    validator = XMLFnGroupValidation(xmltree, params["fn_rules"])
    yield from validator.validate_edited_by()


def validate_article_toc_sections(xmltree, params):
    validator = XMLTocSectionsValidation(xmltree, params["article_toc_section_rules"])
    yield from validator.validate()


def validate_id_and_rid_match(xmltree, params):
    id_and_rid_match_rules = params.get("id_and_rid_match_rules") or {}
    xref_rules = params.get("xref_rules") or {}
    merged_rules = {}
    merged_rules.update(id_and_rid_match_rules)
    merged_rules.update(xref_rules)
    validator = ArticleXrefValidation(xmltree, merged_rules)
    yield from validator.validate()


def validate_article_dates(xmltree, params):
    article_dates_rules = params["article_dates_rules"]
    validator = FulltextDatesValidation(xmltree, article_dates_rules)
    yield from validator.validate()


def validate_figs(xmltree, params):
    validator = ArticleFigValidation(xmltree, params["fig_rules"])
    yield from validator.validate()


def validate_tablewraps(xmltree, params):
    validator = ArticleTableWrapValidation(xmltree, params["table_wrap_rules"])
    yield from validator.validate()


def validate_alternatives(xmltree, params):
    validator = XMLAlternativesValidation(xmltree, params.get("alternatives_rules"))
    yield from validator.validate()


def validate_equations(xmltree, params):
    validator = ArticleDispFormulaValidation(xmltree, params["disp_formula_rules"])
    yield from validator.validate()


def validate_inline_equations(xmltree, params):
    validator = ArticleInlineFormulaValidation(xmltree, params["inline_formula_rules"])
    yield from validator.validate()


def validate_bibliographic_strip(xmltree, params):
    rules = {
        **params.get("front_articlemeta_issue_rules", {}),
        "journal_data": params.get("journal_data"),
    }

    validator = IssueValidation(xmltree, rules)
    yield from validator.validate()

    # PaginationValidation.validate() retorna um resultado ou None
    response = PaginationValidation(xmltree, rules).validate()
    if response:
        yield response


def validate_funding_data(xmltree, params):
    validator = FundingGroupValidation(xmltree, params["funding_data_rules"])
    yield from validator.validate()


def validate_journal_meta(xmltree, params):
    validator = XMLJournalMetaValidation(
        xmltree, params.get("journal_rules"), params.get("journal_data")
    )
    yield from validator.validate()


def validate_metadata_languages(xmltree, params):
    validator = MetadataLanguagesValidation(xmltree)
    yield from validator.validate(params["metadata_languages_rules"]["error_level"])


def validate_related_articles(xmltree, params):
    validator = XMLRelatedArticlesValidation(xmltree, params["related_article_rules"])
    yield from validator.validate()


def validate_fns(xmltree, params):
    validator = XMLFnGroupValidation(xmltree, params["fn_rules"])
    yield from validator.validate()


def validate_author_notes(xmltree, params):
    validator = XMLAuthorNotesValidation(xmltree, params["author_notes_rules"])
    yield from validator.validate()


def validate_peer_reviews(xmltree, params):
    validator = XMLPeerReviewValidation(xmltree, params["peer_review_rules"])
    yield from validator.validate()


def validate_accessibility_data(xmltree, params):
    rules = {}
    rules.update(params["accessibility_data_rules"])
    validator = XMLAccessibilityDataValidation(xmltree, rules)
    yield from validator.validate()


def validate_media(xmltree, params):
    rules = {}
    rules.update(params["visual_resource_base_rules"])
    validator = XMLMediaValidation(xmltree, rules)
    yield from validator.validate()


def validate_app_group(xmltree, params):
    rules = {}
    rules.update(params["app_group_rules"])
    validator = AppValidation(xmltree, rules)
    yield from validator.validate()


def validate_supplementary_materials(xmltree, params):
    # <media> e <graphic> de <supplementary-material> são validados em
    # validate_media e validate_graphics
    validator = XmlSupplementaryMaterialValidation(
        xmltree, params["supplementary_materials_rules"]
    )
    yield from validator.validate()


def validate_history(xmltree, params):
    """
    Valida <history> (SPS 1.10). As regras de article_dates_rules que tratam
    de datas de <history> (eventos obrigatórios, ordem, limite, formato) são
    combinadas com history_dates_rules, que prevalece.
    """
    rules = {
        **params.get("article_dates_rules", {}),
        **params.get("history_dates_rules", {}),
    }
    validator = HistoryValidation(xmltree, rules)
    yield from validator.validate()

def validate_ext_links(xmltree, params):
    """
    Validates ext-link elements according to SPS 1.10 specification.

    Validates:
    - Mandatory attributes (@ext-link-type, @xlink:href)
    - URL format (must start with http:// or https://)
    - Allowed ext-link-type values
    - Descriptive text (accessibility): generic text without @xlink:title
    """
    validator = ExtLinkValidation(xmltree, params["ext_link_rules"])
    yield from validator.validate()


def validate_lists(xmltree, params):
    rules = params["list_rules"]
    validator = ArticleListValidation(xmltree, rules)
    yield from validator.validate()


def validate_file_names(xmltree, params):
    """
    Confere os caracteres dos nomes de pasta e de arquivo citados em
    @xlink:href (graphic, inline-graphic, media, inline-media,
    supplementary-material, inline-supplementary-material). Os nomes do
    pacote são conferidos por file_name.validate_package_file_names.
    """
    validator = XMLFileNameValidation(xmltree, params["file_name_rules"])
    yield from validator.validate()


def validate_crossref(xmltree, params):
    """
    Confere os valores que o depósito de DOI no Crossref restringe (tamanho
    máximo e formato, schema 5.4.0), para que o problema apareça antes do
    registro do DOI.
    """
    validator = XMLCrossrefValidation(xmltree, params["crossref_rules"])
    yield from validator.validate()


def validate_graphics(xmltree, params):
    """
    Validates <graphic> and <inline-graphic> elements according to SPS 1.10 specification.

    Validates:
    - @xlink:href attribute (required, with valid file extension)
    - File extensions (.jpg, .jpeg, .png, .tif, .tiff, .svg)
    - .svg only allowed inside <alternatives>

    Note: Accessibility validation (<alt-text>, <long-desc>) is handled separately
    by validate_accessibility_data() via XMLAccessibilityDataValidation.
    """
    graphic_rules = params["graphic_rules"]
    validator = XMLGraphicValidation(xmltree, graphic_rules)
    yield from validator.validate()


def validate_response(xmltree, params):
    """
    Validates <response> elements according to SPS 1.10 specification.

    Validates:
    - @response-type presence and value ("reply")
    - @xml:lang presence
    - @id presence and uniqueness
    - <front-stub> presence
    - <body> presence
    """
    response_rules = params.get("response_rules", {})
    validator = ResponseValidation(xmltree, response_rules)
    yield from validator.validate()

    
def validate_secs(xmltree, params):
    """
    Validates <sec> elements according to SPS 1.10 specification.

    Validates:
    - <title> presence (accessibility requirement)
    - @sec-type valid values
    - @id for transcript sections
    - Combined sec-type format
    - Non-combinable sec-types
    - Content presence

    The data-availability presence is validated by article_data_availability.
    """
    sec_rules = params["sec_rules"]
    validator = XMLSecValidation(xmltree, sec_rules)
    yield from validator.validate()

    
def validate_products(xmltree, params):
    """
    Validates <product> elements according to SPS 1.10 specification.

    Validates:
    - @product-type attribute presence and value
    - <source> element presence
    - Consistency with @article-type="book-review"
    - Recommended elements (author, publisher-name, year)
    """
    product_rules = params["product_rules"]
    validator = ArticleProductValidation(xmltree, product_rules)
    yield from validator.validate()
    
    
def validate_permissions(xmltree, params):
    """
    Valida <permissions> e <license> do artigo e dos <sub-article>
    (permissions.py), inclusive o código da licença comparado ao do
    periódico (journal_data["license_code"]; níveis em license_rules).
    """
    rules = {**(params.get("permissions_rules") or {})}
    license_rules = params.get("license_rules") or {}
    if "error_level" in license_rules:
        rules["license_code_error_level"] = license_rules["error_level"]
    if "unchecked_code_error_level" in license_rules:
        rules["unchecked_license_code_error_level"] = license_rules["unchecked_code_error_level"]
    rules["journal_license_code"] = (params.get("journal_data") or {}).get("license_code")
    validator = PermissionsValidation(xmltree, rules)
    yield from validator.validate()
