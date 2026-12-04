import re

from packtools.sps.models.references import XMLReferences
from packtools.sps.utils.xml_utils import get_documents, get_parent_data
from packtools.sps.validation.exceptions import ValidationReferencesException
from packtools.sps.validation.utils import build_crossref_max_length_responses, build_response
from packtools.sps import i18n


PAGE_VALUE_PATTERNS = (
    re.compile(r"[ivxlcdm]+", re.IGNORECASE),
    re.compile(r"[A-Za-z]*\d[A-Za-z0-9]*"),
    re.compile(r"\d+\.[A-Za-z]+\d+"),
    re.compile(r"(?=.*[A-Za-z])[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+"),
    re.compile(r"[A-Za-z0-9]+:\d+"),
)
ARTICLE_NUMBER_PATTERN = re.compile(
    r"(?:art|artigo|article|art[ií]culo)\.?\s*[A-Za-z]?\d+", re.IGNORECASE
)
PAGE_RANGE_PATTERN = re.compile(r"(\w+)\s*(?:[-\u2010-\u2014\u2212]|\s)\s*(\w+)")


def is_page_value(value):
    return any(pattern.fullmatch(value) for pattern in PAGE_VALUE_PATTERNS)


def page_value_problem(value):
    """
    Returns None when value is a page, otherwise one of:
    "article_number", "range", "other"
    """
    if is_page_value(value):
        return None
    if ARTICLE_NUMBER_PATTERN.fullmatch(value):
        return "article_number"
    match = PAGE_RANGE_PATTERN.fullmatch(value)
    if match and all(is_page_value(page) for page in match.groups()):
        return "range"
    return "other"


def _classify_fpage_without_lpage(fpage, mixed_citation):
    pages_pattern = rf"(?<!\w){re.escape(fpage)}\s*(?:pp?|p[áa]g(?:s|inas)?|pages)\b"
    if re.search(pages_pattern, mixed_citation or "", re.IGNORECASE):
        return "size"
    if re.fullmatch(r"[ivxlcdm]+", fpage, re.IGNORECASE):
        return None
    if re.search(r"[A-Za-z]", fpage) or (fpage.isdigit() and len(fpage) >= 5):
        return "elocation-id"
    return None


class ReferenceValidation:
    def __init__(self, reference_data, params):
        self.data = reference_data
        self.params = self.get_default_params()
        self.params.update(params or {})
        self.publication_type_list = list(self.params["publication_type_requires"].keys())
        self.requires = self.params["publication_type_requires"].get(self.publication_type) or ["source", "year"]

    @property
    def info(self):
        ref = self.data.get("ref_id") or self.data.get("mixed_citation") or self.data
        return f'{ref} ({self.publication_type})'

    @property
    def publication_type(self):
        return self.data.get("publication_type")

    def get_default_params(self):
        return {
            # Error levels for different validations
            "year_error_level": "ERROR",
            "year_max_years_after_citing_year": 1,
            "source_error_level": "ERROR",
            "article_title_error_level": "ERROR",
            "authors_error_level": "ERROR",
            "publication_type_error_level": "ERROR",
            "comment_error_level": "ERROR",
            "mixed_citation_sub_tags_error_level": "ERROR",
            "mixed_citation_error_level": "ERROR",
            "title_tag_by_dtd_version_error_level": "ERROR",

            # Allowed tags in mixed citations
            "allowed_tags": [
                "bold",
                "italic",
                "sup",
                "sub",
                "ext-link",
                # "named-content"
            ],
            
            "dtd_version": "1.1"  # Default DTD version
        }

    def _validate_item(
        self,
        label,
        item_name,
        element_name=None,
        valid=None,
        advice=None,
        advice_text=None,
        advice_params=None,
        expected=None,
        error_level=None,
        validation_type=None,
        message_text=None,
        message_params=None,
    ):
        value = self.data.get(item_name)
        element_name = element_name or item_name
        advice = advice or f"Mark {label} with <{element_name}>"
        advice_text = advice_text or i18n._(
            "Mark {label} with <{element_name}>"
        )
        advice_params = advice_params or {
            "label": label,
            "element_name": element_name,
        }
        expected = expected or f"reference {element_name}"

        advice = f'{self.info} : {advice}'
        advice_text = "{info}: " + advice_text
        advice_params["info"] = self.info

        if valid is None:
            valid = bool(value)

        yield build_response(
            title=f"reference {element_name}",
            parent=self.data,
            item="element-citation",
            sub_item=element_name,
            is_valid=valid,
            validation_type=validation_type or "exist",
            expected=expected,
            obtained=value,
            advice=advice,
            advice_text=advice_text,
            advice_params=advice_params,
            message_text=message_text,
            message_params=message_params,
            data=self.data,
            error_level=error_level,
        )

    def validate_year(self):
        # data do artigo que cita a referência
        citing_year = self.data["citing_pub_year"]
        if not citing_year:
            raise ValueError("ReferenceValidation.validate_year requires valid value for end_year")
        try:
            end_year = str(int(citing_year) + int(self.params["year_max_years_after_citing_year"]))
        except (TypeError, ValueError):
            end_year = citing_year
        year = self.data.get("year")
        try:
            is_valid = int(year) <= int(end_year)
        except (TypeError, ValueError):
            is_valid = False

        if year:
            advice = (
                f"Mark the reference year ({year}) with <year> and it must be previous or equal to {end_year}"
            )
            advice_text = i18n._("Mark the reference year ({year}) with <year>; it must be earlier than or equal to {end_year}")
            advice_params = {
                "year": year,
                "end_year": end_year,
            }
            expected = f"reference year ({year}) previous or equal to {end_year}"
        else:
            advice = (
                f"Mark the reference year with <year> and it must be previous or equal to {end_year}"
            )
            advice_text = i18n._("Mark the reference year with <year>; it must be earlier than or equal to {end_year}")
            advice_params = {"end_year": end_year}
            expected = f"reference year previous or equal to {end_year}"

        yield from self._validate_item(
            "reference year",
            "year",
            valid=is_valid,
            advice=advice,
            advice_text=advice_text,
            advice_params=advice_params,
            expected=expected,
            error_level=self.params["year_error_level"],
            validation_type="format",
            message_text=(
                i18n._(
                    "Reference year {year} must be numeric and no later "
                    "than {end_year}"
                )
            ),
            message_params={"year": year, "end_year": end_year},
        )

    def validate_source(self):
        if "source" in self.requires:
            yield from self._validate_item(
                "reference source",
                "source", error_level=self.params["source_error_level"])

    def validate_article_title(self):
        if "article-title" in self.requires:
            article_title = self.data.get("article_title")
            yield from self._validate_item(
                "article title",
                "article_title", "article-title", error_level=self.params["article_title_error_level"])

    def validate_authors(self):
        if "person-group" in self.requires:
            number_authors = (
                len(self.data.get("all_authors"))
                if self.data.get("all_authors")
                else 0
            )
            valid = number_authors > 0
            yield from self._validate_item(
                "reference authors",
                "all_authors",
                element_name="person-group//name or person-group//collab",
                valid=valid,
                advice='Mark reference authors with <name> (person) or <collab> (institutional)',
                advice_text=i18n._("Mark reference authors with <name> (person) or <collab> (institutional)"),
                advice_params={},
                error_level=self.params["authors_error_level"],
            )

    def validate_publication_type(self):
        publication_type_list = self.publication_type_list
        error_level = self.params["publication_type_error_level"]
        if publication_type_list is None:
            raise ValidationReferencesException(
                "Function requires list of publications type"
            )
        publication_type = self.publication_type
        valid = publication_type in publication_type_list
        advice = (
            f'Complete publication-type="" in <element-citation publication-type=""> with valid value: {publication_type_list}'
        )

        yield from self._validate_item(
            "reference type", "publication_type",
            advice=advice,
            advice_text=i18n._('Complete publication-type="" in <element-citation publication-type=""> with valid value: {publication_type_list}'),
            advice_params={"publication_type_list": publication_type_list},
            valid=valid,
            error_level=error_level, expected=publication_type_list, validation_type="value in list"
        )

    def validate_comment_is_required_or_not(self):
        text_before_extlink = self.data.get("text_before_extlink")

        ext_link_uri = self.data.get("ext_link_uri")
        ext_link_text = self.data.get("ext_link_text")
        full_comment = self.data.get("full_comment")
        text_between = self.data.get("text_between")
        has_comment = self.data.get("has_comment")

        ext_link_xml = f'<ext-link xlink:href="{ext_link_uri}">{ext_link_text}</ext-link>'
        ext_link_tag_with_attrib = f'<ext-link xlink:href="{ext_link_uri}">'

        scenarios = [
            {
                "condition": has_comment and not full_comment and text_before_extlink,
                "expected": f"<comment>{text_before_extlink}{ext_link_xml}</comment>",
                "obtained": f"<comment></comment>{text_before_extlink}{ext_link_xml}",
                "advice": f"Wrap {text_before_extlink}{ext_link_xml} with <comment> tag",
                "advice_text": i18n._(
                    "{info}: Wrap {text_before_extlink}{ext_link_xml} "
                    "with <comment> tag"
                ),
            },
            {
                "condition": has_comment
                and not full_comment
                and not text_before_extlink,
                "expected": ext_link_xml,
                "obtained": f"<comment></comment>{ext_link_xml}",
                "advice": f"Analyze and decide to remove <comment> or mark the text between <comment> and {ext_link_tag_with_attrib}",
                "advice_text": i18n._(
                    "{info}: Analyze and decide to remove <comment> or "
                    "mark the text between <comment> and "
                    "{ext_link_tag_with_attrib}"
                ),
            },
            {
                "condition": not has_comment and text_before_extlink,
                "expected": f"<comment>{text_before_extlink}{ext_link_xml}</comment>",
                "obtained": f"{text_before_extlink}{ext_link_xml}",
                "advice": f"Wrap the {text_before_extlink}{ext_link_xml} with <comment> tag",
                "advice_text": i18n._(
                    "{info}: Wrap the "
                    "{text_before_extlink}{ext_link_xml} with <comment> tag"
                ),
            },
            {
                "condition": full_comment and not text_between,
                "expected": ext_link_xml,
                "obtained": f"<comment>{ext_link_xml}</comment>",
                "advice": f"Analyze and decide to remove <comment> or mark the text between <comment> and {ext_link_tag_with_attrib}",
                "advice_text": i18n._(
                    "{info}: Analyze and decide to remove <comment> or "
                    "mark the text between <comment> and "
                    "{ext_link_tag_with_attrib}"
                ),
            },
        ]

        for scenario in scenarios:
            advice = scenario["advice"]
            advice = f'{self.info} : {advice}'

            if scenario["condition"]:
                yield build_response(
                    title="comment is required or not",
                    parent=self.data,
                    item="element-citation",
                    sub_item="comment",
                    is_valid=False,
                    validation_type="exist",
                    expected=scenario["expected"],
                    obtained=scenario["obtained"],
                    advice=advice,
                    advice_text=scenario["advice_text"],
                    advice_params={
                        "info": self.info,
                        "text_before_extlink": text_before_extlink,
                        "ext_link_xml": ext_link_xml,
                        "ext_link_tag_with_attrib": ext_link_tag_with_attrib,
                    },
                    message_text=i18n._(
                        "{info}: Got {obtained}, expected {expected}"
                    ),
                    message_params={
                        "info": self.info,
                        "obtained": scenario["obtained"],
                        "expected": scenario["expected"],
                    },
                    data=self.data,
                    error_level=self.params["comment_error_level"],
                )

    def validate_mixed_citation_sub_tags(self):
        allowed_tags = self.params["allowed_tags"]
        if found_sub_tags := self.data.get("mixed_citation_sub_tags"):
            remaining_tags = list(dict.fromkeys(tag for tag in found_sub_tags if tag not in allowed_tags))
            if remaining_tags:
                yield build_response(
                    title="mixed-citation sub elements",
                    parent=self.data,
                    item="mixed-citation",
                    sub_item=None,
                    is_valid=False,
                    validation_type="exist",
                    expected=allowed_tags,
                    obtained=self.data.get("mixed_citation_sub_tags"),
                    advice=f"remove {remaining_tags} from mixed-citation",
                    advice_text=i18n._("remove {remaining_tags} from mixed-citation"),
                    advice_params={"remaining_tags": remaining_tags},
                    data=self.data,
                    error_level=self.params["mixed_citation_sub_tags_error_level"],
                )

    def validate_mixed_citation(self):
        valid = self.data.get("mixed_citation")
        advice = f"{self.info}: mark the full reference with <mixed-citation>"
        yield build_response(
            title="mixed-citation",
            parent=self.data,
            item="mixed-citation",
            sub_item=None,
            is_valid=valid,
            validation_type="exist",
            expected="mixed-citation",
            obtained=None,
            advice=advice,
            advice_text=i18n._("{info}: mark the full reference with <mixed-citation>"),
            advice_params={"info": self.info},
            data=self.data,
            error_level=self.params["mixed_citation_error_level"],
        )

    def validate_title_tag_by_dtd_version(self):
        chapter_title = self.data.get("chapter_title")
        try:
            dtd_version = float(self.params.get("dtd_version"))
        except ValueError:
            raise ValueError("Invalid DTD version: expected a numeric value.")

        if dtd_version >= 1.3 and bool(chapter_title):
            yield build_response(
                title="part-title",
                parent=self.data,
                item="element-citation",
                sub_item="part-title",
                is_valid=False,
                validation_type="exist",
                expected="<part-title>",
                obtained="<chapter-title>",
                advice=f'{self.info} : replace <chapter-title> by <part-title>',
                advice_text=i18n._("{info}: replace <chapter-title> by <part-title>"),
                advice_params={"info": self.info},
                data=self.data,
                error_level=self.params.get("title_tag_by_dtd_version_error_level"),
            )

    def validate_unmatched_marks(self):
        # {"not_marked": not_marked, "marked": marked, "unmatched": unmatched}
        is_valid = not self.data["unmatched"]
        for item in self.data["unmatched"]:
            yield build_response(
                title="element-citation versus mixed-citation",
                parent=self.data,
                item="element-citation",
                sub_item=None,
                is_valid=False,
                validation_type="match",
                expected=None,
                obtained=item,
                advice=f'{self.info} : {item.get("text")} ({item.get("tag")}) not found in <mixed-citation>{self.data.get("mixed_citation")}</mixed-citation>',
                advice_text=i18n._("{info}: {text} ({tag}) not found in <mixed-citation>{mixed_citation}</mixed-citation>"),
                advice_params={
                    "info": self.info,
                    "text": item.get("text"),
                    "tag": item.get("tag"),
                    "mixed_citation": self.data.get("mixed_citation"),
                },
                data=self.data,
                error_level=self.params.get("unmatched_data_error_level"),
            )

    def validate_not_marked(self):
        # {"not_marked": not_marked, "marked": marked, "unmatched": unmatched}
        is_valid = not self.data["filtered_not_marked"]
        for item in self.data["filtered_not_marked"]:
            yield build_response(
                title="element-citation versus mixed-citation",
                parent=self.data,
                item="element-citation",
                sub_item=None,
                is_valid=False,
                validation_type="match",
                expected=None,
                obtained=item,
                advice=f'{self.info} : "{item}" was not marked, analyze it and mark it with a corresponding tag',
                advice_text=i18n._('{info}: "{item}" was not marked, analyze it and mark it with a corresponding tag'),
                advice_params={
                    "info": self.info,
                    "item": item,
                },
                data=self.data,
                error_level=self.params.get("not_marked_data_error_level"),
            )

    def validate_element_citation(self):
        has_ec = self.data.get("has_element_citation", False)
        advice = f"{self.info}: mark the structured reference with <element-citation>"
        yield build_response(
            title="element-citation",
            parent=self.data,
            item="ref",
            sub_item="element-citation",
            is_valid=has_ec,
            validation_type="exist",
            expected="element-citation",
            obtained="element-citation" if has_ec else None,
            advice=advice,
            advice_text=i18n._("{info}: mark the structured reference with <element-citation>"),
            advice_params={"info": self.info},
            data=self.data,
            error_level=self.params.get("element_citation_error_level", "CRITICAL"),
        )

    def validate_ext_link_count_element_citation(self):
        count = self.data.get("ext_link_count_element_citation", 0)
        if count > 1:
            yield build_response(
                title="element-citation ext-link count",
                parent=self.data,
                item="element-citation",
                sub_item="ext-link",
                is_valid=False,
                validation_type="exist",
                expected="at most 1 <ext-link> in <element-citation>",
                obtained=f"{count} <ext-link> elements",
                advice=f"{self.info}: remove extra <ext-link> from <element-citation>, keep at most one",
                advice_text=i18n._("{info}: remove extra <ext-link> from <element-citation>, keep at most one"),
                advice_params={"info": self.info},
                data=self.data,
                error_level=self.params.get("ext_link_count_element_citation_error_level", "ERROR"),
            )

    def validate_ext_link_count_mixed_citation(self):
        count = self.data.get("ext_link_count_mixed_citation", 0)
        if count > 1:
            yield build_response(
                title="mixed-citation ext-link count",
                parent=self.data,
                item="mixed-citation",
                sub_item="ext-link",
                is_valid=False,
                validation_type="exist",
                expected="at most 1 <ext-link> in <mixed-citation>",
                obtained=f"{count} <ext-link> elements",
                advice=f"{self.info}: remove extra <ext-link> from <mixed-citation>, keep at most one",
                advice_text=i18n._("{info}: remove extra <ext-link> from <mixed-citation>, keep at most one"),
                advice_params={"info": self.info},
                data=self.data,
                error_level=self.params.get("ext_link_count_mixed_citation_error_level", "ERROR"),
            )

    def validate_lpage_when_fpage(self):
        fpage = self.data.get("fpage")
        lpage = self.data.get("lpage")
        if fpage and not lpage:
            fpage_kind = _classify_fpage_without_lpage(fpage, self.data.get("mixed_citation"))
            if fpage_kind == "elocation-id":
                advice = f"{self.info}: if <fpage>{fpage}</fpage> is an article number, mark it with <elocation-id> instead of <fpage>. Otherwise, add <lpage>"
                advice_text = i18n._(
                    "{info}: if <fpage>{fpage}</fpage> is an article number, "
                    "mark it with <elocation-id> instead of <fpage>. "
                    "Otherwise, add <lpage>"
                )
            elif fpage_kind == "size":
                advice = f'{self.info}: if <fpage>{fpage}</fpage> is the total number of pages, mark it with <size units="pages"> instead of <fpage>. Otherwise, add <lpage>'
                advice_text = i18n._(
                    "{info}: if <fpage>{fpage}</fpage> is the total number of pages, "
                    'mark it with <size units="pages"> instead of <fpage>. '
                    "Otherwise, add <lpage>"
                )
            else:
                advice = f"{self.info}: add <lpage> because <fpage> is present"
                advice_text = i18n._("{info}: add <lpage> because <fpage> is present")
            yield build_response(
                title="lpage when fpage",
                parent=self.data,
                item="element-citation",
                sub_item="lpage",
                is_valid=False,
                validation_type="exist",
                expected="<lpage> when <fpage> is present",
                obtained=f"<fpage>{fpage}</fpage> without <lpage>",
                advice=advice,
                advice_text=advice_text,
                advice_params={"info": self.info, "fpage": fpage},
                message_text=i18n._(
                    "<lpage> is required when <fpage> is present"
                ),
                message_params={},
                data=self.data,
                error_level=self.params.get("lpage_error_level", "ERROR"),
            )

    def validate_page_value(self):
        for element_name in ("fpage", "lpage"):
            value = self.data.get(element_name)
            if not value:
                continue
            problem = page_value_problem(value)
            if not problem:
                continue
            if problem == "article_number":
                advice = f"{self.info}: mark the article number <{element_name}>{value}</{element_name}> with <elocation-id> instead of <{element_name}>"
                advice_text = i18n._(
                    "{info}: mark the article number <{element_name}>{value}</{element_name}> "
                    "with <elocation-id> instead of <{element_name}>"
                )
            elif problem == "range":
                advice = f"{self.info}: <{element_name}>{value}</{element_name}> has more than one page. Mark the first page with <fpage> and the last page with <lpage>"
                advice_text = i18n._(
                    "{info}: <{element_name}>{value}</{element_name}> has more than one page. "
                    "Mark the first page with <fpage> and the last page with <lpage>"
                )
            else:
                advice = f"{self.info}: keep only the page number in <{element_name}>{value}</{element_name}>"
                advice_text = i18n._(
                    "{info}: keep only the page number in <{element_name}>{value}</{element_name}>"
                )
            yield build_response(
                title="page value",
                parent=self.data,
                item="element-citation",
                sub_item=element_name,
                is_valid=False,
                validation_type="format",
                expected=f"page number in <{element_name}>",
                obtained=f"<{element_name}>{value}</{element_name}>",
                advice=advice,
                advice_text=advice_text,
                advice_params={
                    "info": self.info,
                    "element_name": element_name,
                    "value": value,
                },
                message_text=i18n._(
                    "{info}: <{element_name}>{value}</{element_name}> is not a page number"
                ),
                message_params={
                    "info": self.info,
                    "element_name": element_name,
                    "value": value,
                },
                data=self.data,
                error_level=self.params.get("page_value_error_level", "ERROR"),
            )

    def validate_crossref_max_length(self):
        """
        <lpage> is not checked: the Crossref <citation> has no last_page.
        """
        yield from build_crossref_max_length_responses(
            values=[
                (element_name, self.data.get(element_name))
                for element_name in ("volume", "issue", "fpage")
            ],
            location=self.info,
            parent=self.data,
            item="element-citation",
            data=self.data,
            error_level=self.params.get("crossref_max_length_error_level", "CRITICAL"),
        )

    def validate_size_units(self):
        size_info = self.data.get("size_info")
        if size_info:
            units = size_info.get("units")
            if units != "pages":
                yield build_response(
                    title="size units",
                    parent=self.data,
                    item="element-citation",
                    sub_item="size/@units",
                    is_valid=False,
                    validation_type="value",
                    expected='<size units="pages">',
                    obtained=f'<size units="{units}">',
                    advice=f'{self.info}: set @units="pages" in <size>',
                    advice_text=i18n._('{info}: set @units="pages" in <size>'),
                    advice_params={"info": self.info},
                    data=self.data,
                    error_level=self.params.get("size_units_error_level", "ERROR"),
                )

    def validate_date_in_citation_content_type(self):
        content_type = self.data.get("date_in_citation_content_type")
        date_in_citation = self.data.get("date_in_citation")
        if date_in_citation and content_type != "access-date":
            yield build_response(
                title="date-in-citation content-type",
                parent=self.data,
                item="element-citation",
                sub_item="date-in-citation/@content-type",
                is_valid=False,
                validation_type="value",
                expected='<date-in-citation content-type="access-date">',
                obtained=f'<date-in-citation content-type="{content_type}">',
                advice=f'{self.info}: set @content-type="access-date" in <date-in-citation>',
                advice_text=i18n._('{info}: set @content-type="access-date" in <date-in-citation>'),
                advice_params={"info": self.info},
                data=self.data,
                error_level=self.params.get("date_in_citation_content_type_error_level", "ERROR"),
            )

    def validate_surname_in_name(self):
        names_without_surname = self.data.get("names_without_surname", [])
        for name in names_without_surname:
            yield build_response(
                title="surname in name",
                parent=self.data,
                item="person-group/name",
                sub_item="surname",
                is_valid=False,
                validation_type="exist",
                expected="<surname> in <name>",
                obtained=name,
                advice=f"{self.info}: add <surname> to <name> in <person-group>",
                advice_text=i18n._("{info}: add <surname> to <name> in <person-group>"),
                advice_params={"info": self.info},
                data=self.data,
                error_level=self.params.get("surname_error_level", "ERROR"),
            )

    def validate(self):
        yield from self.validate_element_citation()
        yield from self.validate_mixed_citation()
        yield from self.validate_year()
        yield from self.validate_source()
        yield from self.validate_publication_type()
        yield from self.validate_article_title()
        yield from self.validate_authors()
        yield from self.validate_comment_is_required_or_not()
        yield from self.validate_mixed_citation_sub_tags()
        yield from self.validate_title_tag_by_dtd_version()
        yield from self.validate_not_marked()
        yield from self.validate_ext_link_count_element_citation()
        yield from self.validate_ext_link_count_mixed_citation()
        yield from self.validate_lpage_when_fpage()
        yield from self.validate_page_value()
        yield from self.validate_crossref_max_length()
        yield from self.validate_size_units()
        yield from self.validate_date_in_citation_content_type()
        yield from self.validate_surname_in_name()
        # yield from self.validate_unmatched_marks()


class ReferencesValidation:
    def __init__(self, xml_tree, params):
        self.xml_tree = xml_tree
        self.params = params

    def _get_parent_data(self):
        article = self.xml_tree.find(".")
        return {
            "parent": "article",
            "parent_id": None,
            "parent_article_type": article.get("article-type"),
            "parent_lang": article.get("{http://www.w3.org/XML/1998/namespace}lang"),
        }

    def validate_ref_list_presence(self):
        exempt_types = self.params.get("ref_list_exempt_article_types", [
            "correction", "retraction", "partial-retraction", "addendum",
            "expression-of-concern", "reviewer-report",
        ])
        error_level = self.params.get("ref_list_presence_error_level", "CRITICAL")

        for document in get_documents(self.xml_tree):
            if document.get("article-type") in exempt_types:
                continue

            is_valid = bool(document.xpath("./back/ref-list"))
            parent_data = get_parent_data(document)

            yield build_response(
                title="ref-list presence",
                parent=parent_data,
                item="back",
                sub_item="ref-list",
                is_valid=is_valid,
                validation_type="exist",
                expected="<ref-list> in <back>",
                obtained="<ref-list>" if is_valid else None,
                advice="Add <ref-list> to <back> with at least one <ref>",
                advice_text=i18n._("Add <ref-list> to <back> with at least one <ref>"),
                advice_params={},
                data=parent_data,
                error_level=error_level,
            )

    def validate_ref_presence(self):
        ref_lists = self.xml_tree.xpath(".//back/ref-list/descendant-or-self::ref-list")
        for ref_list in ref_lists:
            refs = ref_list.xpath(".//ref")
            is_valid = len(refs) > 0

            yield build_response(
                title="ref presence in ref-list",
                parent=self._get_parent_data(),
                item="ref-list",
                sub_item="ref",
                is_valid=is_valid,
                validation_type="exist",
                expected="at least one <ref> in <ref-list>",
                obtained=f"{len(refs)} <ref> elements",
                advice="Add at least one <ref> to <ref-list>",
                advice_text=i18n._("Add at least one <ref> to <ref-list>"),
                advice_params={},
                data=self._get_parent_data(),
                error_level=self.params.get("ref_presence_error_level", "CRITICAL"),
            )

    def validate(self):
        yield from self.validate_ref_list_presence()
        yield from self.validate_ref_presence()

        xml_references = XMLReferences(self.xml_tree)

        for reference_data in xml_references.items:
            validator = ReferenceValidation(reference_data, self.params)
            yield from validator.validate()
