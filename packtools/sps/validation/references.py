"""
Validação das referências bibliográficas: ``<ref-list>`` e ``<ref>`` (SPS 1.10).

- ``<ref-list>`` em ``<back>`` dos documentos (exceto os tipos isentos) e
  pelo menos um ``<ref>`` em cada ``<ref-list>``;
- em cada ``<ref>``: ``<element-citation>`` e ``<mixed-citation>``;
- em ``<element-citation>``: ``@publication-type``, os elementos exigidos
  para o tipo de publicação, o ano (formato e limite em relação ao ano de
  publicação do documento), páginas, tamanho máximo aceito pelo Crossref,
  ``<comment>`` com o texto que antecede o link, ``<size>``,
  ``<date-in-citation>``, ``<surname>`` em ``<name>``, no máximo um
  ``<ext-link>`` e ``<part-title>`` no lugar de ``<chapter-title>`` a partir
  da DTD 1.3;
- em ``<mixed-citation>``: só os elementos permitidos, no máximo um
  ``<ext-link>`` e o texto que não foi identificado em ``<element-citation>``.

As referências do artigo e de cada ``<sub-article>``/``<response>`` são
validadas uma vez cada, com o contexto do documento a que pertencem.
"""

import re

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, add_subject, result
from packtools.sps.validation.utils import CROSSREF_MAX_LENGTH
from packtools.sps.validation.xml_node import (
    documents,
    metadata,
    node_text,
    own,
    root_of,
    start_tag,
    tag,
)

DEFAULT_RULES = {
    "year_error_level": "CRITICAL",
    "year_max_years_after_citing_year": 1,
    "source_error_level": "CRITICAL",
    "article_title_error_level": "ERROR",
    "publisher_name_error_level": "ERROR",
    "authors_error_level": "ERROR",
    "publication_type_error_level": "CRITICAL",
    "comment_error_level": "ERROR",
    "mixed_citation_error_level": "CRITICAL",
    "mixed_citation_sub_tags_error_level": "CRITICAL",
    "title_tag_by_dtd_version_error_level": "CRITICAL",
    "not_marked_data_error_level": "WARNING",
    "ref_list_presence_error_level": "CRITICAL",
    "ref_presence_error_level": "CRITICAL",
    "element_citation_error_level": "CRITICAL",
    "ext_link_count_element_citation_error_level": "ERROR",
    "ext_link_count_mixed_citation_error_level": "ERROR",
    "lpage_error_level": "ERROR",
    "page_value_error_level": "ERROR",
    "crossref_max_length_error_level": "CRITICAL",
    "size_units_error_level": "ERROR",
    "date_in_citation_content_type_error_level": "ERROR",
    "surname_error_level": "ERROR",
    "allowed_tags": ["bold", "italic", "sup", "sub", "ext-link"],
    "allowed_date_in_citation_content_types": ["access-date"],
    "ref_list_exempt_article_types": [
        "correction",
        "retraction",
        "partial-retraction",
        "addendum",
        "expression-of-concern",
        "reviewer-report",
    ],
    "publication_type_requires": {
        "book": ["year", "source", "person-group", "publisher-name"],
        "confproc": ["year", "source", "person-group"],
        "data": ["year", "source", "person-group"],
        "database": ["source"],
        "journal": ["year", "source", "person-group", "article-title"],
        "legal-doc": ["year", "source", "person-group"],
        "letter": ["year", "source", "person-group"],
        "newspaper": ["year", "source"],
        "patent": ["year", "source", "person-group"],
        "preprint": ["year", "source", "person-group"],
        "report": ["year", "source", "person-group"],
        "software": ["source"],
        "thesis": ["year", "source", "person-group"],
        "webpage": ["source"],
        "other": [],
    },
}

# elementos exigidos quando o tipo de publicação não é conhecido
DEFAULT_REQUIRES = ["source", "year"]

# elementos de texto exigidos conforme o tipo de publicação (vazios contam
# como ausentes) e o exemplo usado na orientação (só nomes próprios e
# números: o exemplo não é traduzido)
REQUIRED_PART_EXAMPLES = {
    "source": "<source>Cadernos de Saúde Pública</source>",
    "article-title": None,
    "year": "<year>2019</year>",
    "publisher-name": "<publisher-name>Editora Fiocruz</publisher-name>",
}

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
PAGE_RANGE_PATTERN = re.compile(r"(\w+)\s*(?:[-‐-—−]|\s)\s*(\w+)")
YEAR_PATTERN = re.compile(r"\d{4}")

PAGE_VALUE_ADVICE = {
    "article_number": N_('"{value}" looks like an article number: identify it with <elocation-id> instead of {tag}. Example: <elocation-id>{value}</elocation-id>'),
    "range": N_('"{value}" has more than one page: identify the first page with <fpage> and the last page with <lpage>'),
    "other": N_("Keep in {tag} only the page number, for example <fpage>15</fpage>, and remove the other characters"),
}

LPAGE_ADVICE = {
    "elocation-id": N_('If "{value}" is the article number, identify it with <elocation-id> instead of <fpage>: <elocation-id>{value}</elocation-id>. Otherwise, add <lpage> with the last page'),
    "size": N_('If "{value}" is the total number of pages, identify it with <size units="pages"> instead of <fpage>: <size units="pages">{value}</size>. Otherwise, add <lpage> with the last page'),
    None: N_("Add <lpage> with the last page after {element}. If the reference has only one page, repeat it: <lpage>{value}</lpage>"),
}


def is_page_value(value):
    return any(pattern.fullmatch(value) for pattern in PAGE_VALUE_PATTERNS)


def page_value_problem(value):
    """
    Retorna ``None`` se ``value`` é uma página; senão ``"article_number"``,
    ``"range"`` ou ``"other"``.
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


# ---------------------------------------------------------------------------
# documento
# ---------------------------------------------------------------------------


def _in_translation(document):
    node = document
    while node is not None:
        if node.tag == "sub-article" and node.get("article-type") == "translation":
            return True
        node = node.getparent()
    return False


def _pub_year(document):
    """Ano de publicação (fascículo ou, na falta, publicação) do documento."""
    meta = metadata(document)
    if meta is None:
        return None
    for xpath in (
        ".//pub-date[@date-type='collection' or @pub-type='epub-ppub' or @pub-type='collection']/year",
        ".//pub-date[@date-type='pub' or @pub-type='epub']/year",
    ):
        for node in meta.xpath(xpath):
            year = node_text(node)
            if year and year.isdigit():
                return int(year)
    return None


def citing_year(document):
    """
    Ano de publicação do documento que cita a referência; se o
    ``<sub-article>`` não tem data, o do artigo.
    """
    return _pub_year(document) or _pub_year(document.getroottree().getroot())


def dtd_version(xmltree, rules):
    """Versão da DTD: ``@dtd-version`` do artigo ou ``rules["dtd_version"]``."""
    value = root_of(xmltree).get("dtd-version") or rules.get("dtd_version")
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def validate_document_has_ref_list(document, rules):
    """O documento (não isento) deve ter ``<ref-list>`` em ``<back>``."""
    return checks.required_element(
        document,
        "./back/ref-list",
        rules["ref_list_presence_error_level"],
        title="ref-list presence",
        item="back",
        expected="<ref-list> in <back>",
        problem=N_("{element} does not have a list of references (<ref-list> in <back>)"),
        advice=N_('Add <ref-list> to <back> with the references cited in the document, each one in a <ref>. If the document has no references, check whether article-type="{article_type}" is correct'),
        params={"article_type": document.get("article-type")},
    )


def validate_ref_list_has_ref(ref_list, rules):
    """``<ref-list>`` deve ter pelo menos um ``<ref>``."""
    return checks.required_element(
        ref_list,
        ".//ref",
        rules["ref_presence_error_level"],
        title="ref presence in ref-list",
        expected="at least one <ref> in <ref-list>",
        problem=N_("{element} has no <ref>"),
        advice=N_("Add the references inside {element}, each one in a <ref>, or remove the empty {element}"),
    )


# ---------------------------------------------------------------------------
# <ref>
# ---------------------------------------------------------------------------


def _requires(rules, publication_type):
    return rules["publication_type_requires"].get(publication_type, DEFAULT_REQUIRES)


def validate_element_citation_publication_type_is_allowed(element_citation, rules):
    """``@publication-type`` está entre os tipos de ``publication_type_requires``."""
    return checks.allowed_value(
        element_citation,
        "publication-type",
        list(rules["publication_type_requires"]),
        rules["publication_type_error_level"],
    )


def validate_element_citation_has_required_parts(element_citation, rules):
    """
    ``<element-citation>`` tem os elementos exigidos para o tipo de
    publicação (``<source>``, ``<article-title>``, ``<year>``,
    ``<publisher-name>``, autores). ``<source/>``, ``<article-title/>``,
    ``<year/>`` e ``<publisher-name/>`` vazios não bastam.
    """
    requires = _requires(rules, element_citation.get("publication-type"))
    for name, example in REQUIRED_PART_EXAMPLES.items():
        if name in requires:
            yield checks.required_element(
                element_citation,
                name,
                rules[f"{name.replace('-', '_')}_error_level"],
                example=example,
                require_content=True,
                title=f"reference {name}",
            )
    if "person-group" in requires:
        authors = element_citation.xpath(".//person-group//name | .//person-group//collab")
        yield result(
            authors[0] if authors else element_citation,
            title="reference authors",
            item="element-citation",
            sub_item="person-group",
            validation_type="exist",
            is_valid=bool(authors),
            error_level=rules["authors_error_level"],
            expected="<name> or <collab> in <person-group>",
            obtained=start_tag(authors[0]) if authors else None,
            problem=N_("{element} has no authors"),
            advice=N_('Identify the authors inside <person-group person-group-type="author">: each person with <name> (<surname> and <given-names>) and each institution with <collab>'),
        )


def validate_element_citation_year_format(element_citation, rules):
    """``<year>`` com 4 dígitos."""
    year = element_citation.find("year")
    if year is None:
        return
    response = checks.valid_format(
        year,
        None,
        YEAR_PATTERN.fullmatch,
        rules["year_error_level"],
        expected_format="YYYY",
        example="2019",
        title="reference year",
    )
    if response:
        yield response


def validate_element_citation_year_is_within_limit(element_citation, rules, year_limit_base):
    """
    ``<year>`` (com formato válido) no máximo
    ``year_max_years_after_citing_year`` anos depois do ano de publicação do
    documento (``year_limit_base``).
    """
    year = element_citation.find("year")
    value = node_text(year)
    if not value or not YEAR_PATTERN.fullmatch(value) or not year_limit_base:
        return
    max_years = int(rules["year_max_years_after_citing_year"])
    limit = year_limit_base + max_years
    yield result(
        year,
        title="reference year",
        item="element-citation",
        sub_item="year",
        validation_type="value",
        is_valid=int(value) <= limit,
        error_level=rules["year_error_level"],
        expected=f"year until {limit}",
        obtained=value,
        problem=N_("The reference year {year} is later than {limit}: the document was published in {citing_year} and a reference can be at most {max_years} year(s) later"),
        advice=N_("Check the year of the reference. If {year} is correct, check the publication year of the document in <pub-date>"),
        params={
            "year": value,
            "limit": limit,
            "citing_year": year_limit_base,
            "max_years": max_years,
        },
    )


def validate_element_citation_pages_format(element_citation, rules):
    """``<fpage>`` e ``<lpage>`` com número de página."""
    for node in (element_citation.find("fpage"), element_citation.find("lpage")):
        value = node_text(node)
        if not value:
            continue
        problem = page_value_problem(value)
        if problem:
            yield result(
                node,
                title="page value",
                item="element-citation",
                sub_item=node.tag,
                validation_type="format",
                is_valid=False,
                error_level=rules["page_value_error_level"],
                expected=f"page number in {tag(node)}",
                obtained=value,
                problem=N_('The content "{value}" of {element} is not a page number'),
                advice=PAGE_VALUE_ADVICE[problem],
                params={"value": value, "tag": tag(node)},
            )


def validate_element_citation_has_lpage_with_fpage(element_citation, mixed_citation, rules):
    """``<element-citation>`` com ``<fpage>`` deve ter ``<lpage>``."""
    fpage = element_citation.find("fpage")
    lpage = element_citation.find("lpage")
    value = node_text(fpage)
    if value and not node_text(lpage):
        kind = _classify_fpage_without_lpage(value, node_text(mixed_citation))
        yield result(
            fpage,
            title="lpage when fpage",
            item="element-citation",
            sub_item="lpage",
            validation_type="exist",
            is_valid=False,
            error_level=rules["lpage_error_level"],
            expected="<lpage> when <fpage> is present",
            obtained=None,
            problem=N_("The reference has {element} but no <lpage>"),
            advice=LPAGE_ADVICE[kind],
            params={"value": value},
        )


def validate_element_citation_crossref_max_length(element_citation, rules):
    """
    ``<volume>``, ``<issue>`` e ``<fpage>`` com no máximo o tamanho aceito
    pelo Crossref. ``<lpage>`` não é verificado: a ``<citation>`` do Crossref
    não tem a última página.
    """
    for name in ("volume", "issue", "fpage"):
        node = element_citation.find(name)
        value = node_text(node)
        if not value or len(value) <= CROSSREF_MAX_LENGTH:
            continue
        yield result(
            node,
            title="max length",
            item="element-citation",
            sub_item=name,
            validation_type="format",
            is_valid=False,
            error_level=rules["crossref_max_length_error_level"],
            expected=f"<{name}> with at most {CROSSREF_MAX_LENGTH} characters",
            obtained=value,
            problem=N_("{element} has {length} characters, but Crossref accepts at most {max_length}"),
            advice=N_('Keep only the value of {tag} (at most {max_length} characters). If "{value}" has other information, identify it with the appropriate element or move it to <comment>'),
            params={
                "length": len(value),
                "max_length": CROSSREF_MAX_LENGTH,
                "value": value,
                "tag": tag(node),
            },
        )


def _ext_link_example(ext_link):
    return f"{start_tag(ext_link)}{node_text(ext_link) or ''}</ext-link>"


def _text_before(ext_link, comment):
    previous = ext_link.getprevious()
    if previous is not None:
        text = previous.tail
    elif comment is None:
        text = ext_link.getparent().text
    else:
        text = None
    return " ".join((text or "").split()) or None


def validate_element_citation_ext_link_is_inside_comment(element_citation, rules):
    """
    O texto que antecede o link (por exemplo, "Disponível em:") deve estar
    em ``<comment>``, junto com o ``<ext-link>``.
    """
    ext_link = element_citation.find(".//ext-link")
    if ext_link is None:
        return
    comment = element_citation.find(".//comment")
    text = _text_before(ext_link, comment)
    params = {"text": text, "ext_link": _ext_link_example(ext_link)}
    if comment is None:
        if not text:
            return
        node = ext_link
        problem = N_('The text "{text}" before {element} is not identified')
        advice = N_("Put the text and the link inside <comment>. Example: <comment>{text} {ext_link}</comment>")
    elif not node_text(comment):
        node = comment
        if text:
            problem = N_('{element} is empty and the text "{text}" before the link is outside it')
            advice = N_("Move the text and the link into <comment>. Example: <comment>{text} {ext_link}</comment>")
        else:
            problem = N_("{element} is empty")
            advice = N_("Remove the empty <comment> or put inside it the text that comes before the link, together with the link. Example: <comment>Available from: {ext_link}</comment>")
    elif not (comment.text or "").strip() and len(comment) and comment[0] is ext_link:
        node = comment
        problem = N_("{element} has the link but no text before it")
        advice = N_('If the reference has a text before the link (for example, "Available from:"), put it inside <comment> before the link. Otherwise, remove <comment> and keep only {ext_link}')
    else:
        return
    yield result(
        node,
        title="comment is required or not",
        item="element-citation",
        sub_item="comment",
        validation_type="exist",
        is_valid=False,
        error_level=rules["comment_error_level"],
        # sem texto antes do link, o esperado é só o <ext-link> (sem <comment>)
        expected=f"<comment>{text} {params['ext_link']}</comment>" if text else params["ext_link"],
        obtained=start_tag(node),
        problem=problem,
        advice=advice,
        params=params,
        related=[ext_link] if node is not ext_link else None,
    )


def validate_element_citation_has_no_chapter_title(element_citation, rules, version):
    """A partir da DTD 1.3, ``<part-title>`` no lugar de ``<chapter-title>``."""
    if version is None or version < 1.3:
        return
    for node in element_citation.findall("chapter-title"):
        yield result(
            node,
            title="part-title",
            item="element-citation",
            sub_item="part-title",
            validation_type="exist",
            is_valid=False,
            error_level=rules["title_tag_by_dtd_version_error_level"],
            expected="<part-title>",
            obtained="<chapter-title>",
            problem=N_("In documents with DTD version {dtd_version}, the title of a part of a book is identified with <part-title>, not with {element}"),
            advice=N_("Replace <chapter-title> with <part-title>"),
            params={"dtd_version": version},
        )


def validate_size_units_is_allowed(element_citation, rules):
    """``@units`` de ``<size>`` é ``pages``."""
    for size in element_citation.findall(".//size"):
        yield checks.allowed_value(
            size, "units", ["pages"], rules["size_units_error_level"], title="size units"
        )


def validate_date_in_citation_content_type_is_allowed(element_citation, rules):
    """``@content-type`` de ``<date-in-citation>`` está em ``allowed_date_in_citation_content_types``."""
    for date in element_citation.findall("date-in-citation"):
        yield checks.allowed_value(
            date,
            "content-type",
            rules["allowed_date_in_citation_content_types"],
            rules["date_in_citation_content_type_error_level"],
            title="date-in-citation content-type",
        )


def validate_person_group_name_has_surname(element_citation, rules):
    """Cada ``<name>`` de ``<person-group>`` tem ``<surname>``."""
    for name in element_citation.xpath(".//person-group//name"):
        if not node_text(name.find("surname")):
            yield result(
                name,
                title="surname in name",
                item="name",
                sub_item="surname",
                validation_type="exist",
                is_valid=False,
                error_level=rules["surname_error_level"],
                expected="<surname> in <name>",
                obtained=node_text(name),
                problem=N_("{element} does not have <surname>"),
                advice=N_("Identify the author's last name with <surname> inside <name>. Example: <name><surname>Silva</surname><given-names>J</given-names></name>"),
            )


def validate_citation_has_at_most_one_ext_link(container, error_level):
    """``<element-citation>`` ou ``<mixed-citation>`` tem no máximo um ``<ext-link>``."""
    yield from checks.at_most_one(
        container,
        ".//ext-link",
        error_level,
        title=f"{container.tag} ext-link count",
        advice=N_("Keep only one {child} in {container} (lines {lines}) and remove the others"),
    )


def validate_mixed_citation_sub_tags_are_allowed(mixed_citation, rules):
    """Os elementos filhos de ``<mixed-citation>`` estão em ``allowed_tags``."""
    allowed = rules["allowed_tags"]
    for child in mixed_citation:
        if not isinstance(child.tag, str) or child.tag in allowed:
            continue
        yield result(
            child,
            title="mixed-citation sub elements",
            item="mixed-citation",
            sub_item=child.tag,
            validation_type="value in list",
            is_valid=False,
            error_level=rules["mixed_citation_sub_tags_error_level"],
            expected=list(allowed),
            obtained=child.tag,
            problem=N_("{element} is not allowed in <mixed-citation>"),
            advice=N_("Remove the tag {tag} and keep its text. In <mixed-citation> only these elements are allowed: {allowed}"),
            params={"tag": tag(child), "allowed": ", ".join(f"<{name}>" for name in allowed)},
        )


def _not_marked(ref, element_citation, mixed_citation):
    """
    Trechos de ``<mixed-citation>`` que não correspondem a nenhum elemento de
    ``<element-citation>`` (números ou textos com mais de 20 caracteres).
    """
    text = node_text(mixed_citation) or ""
    label = node_text(ref.find("label"))
    if label and text.startswith(label):
        text = text[len(label):].strip()

    marked = []
    for node in element_citation.iter():
        if node is element_citation:
            continue
        for part in (node.text, node.tail):
            part = " ".join((part or "").split())
            if part:
                marked.append(part)
    for part in sorted(marked, key=len, reverse=True):
        if part in text:
            text = text.replace(part, "<tag/>", 1)

    for item in text.split("<tag/>"):
        item = item.strip()
        for c in ",.;":
            if not item:
                break
            if item[-1] == c:
                item = item[:-1].strip()
            if item and item[0] == c:
                item = item[1:].strip()
        if item and (item.isdigit() or len(item) > 20):
            yield item


def validate_mixed_citation_matches_element_citation(ref, element_citation, mixed_citation, rules):
    """
    Não há trechos de ``<mixed-citation>`` sem correspondência em
    ``<element-citation>``.

    Só é feita quando falta (ausente ou vazio) ``<year>`` ou ``<source>`` em
    ``<element-citation>``: nesse caso o trecho não marcado provavelmente
    contém o ano ou a fonte. Com os dois presentes, o trecho costuma ser
    pontuação, texto de ligação ou parte opcional e não é apontado.
    """
    if node_text(element_citation.find("year")) and node_text(element_citation.find("source")):
        return
    for text in _not_marked(ref, element_citation, mixed_citation):
        yield result(
            mixed_citation,
            title="element-citation versus mixed-citation",
            item="element-citation",
            validation_type="match",
            is_valid=False,
            error_level=rules["not_marked_data_error_level"],
            expected=None,
            obtained=text,
            problem=N_('The text "{text}" of {element} is not identified in <element-citation>'),
            advice=N_('Check whether "{text}" is part of the reference (for example, a page, a volume, a title or a DOI) and identify it with the corresponding element inside <element-citation>'),
            params={"text": text},
            related=[element_citation],
        )


def validate_ref_has_element_citation(ref, rules):
    """``<ref>`` tem ``<element-citation>``."""
    yield checks.required_element(
        ref,
        "element-citation",
        rules["element_citation_error_level"],
        title="element-citation",
        advice=N_("Add {child} inside {element}, with each part of the reference (authors, title, source, year...) identified by its own element"),
    )


def validate_ref_has_mixed_citation(ref, rules):
    """``<ref>`` tem ``<mixed-citation>``."""
    yield checks.required_element(
        ref,
        "mixed-citation",
        rules["mixed_citation_error_level"],
        title="mixed-citation",
        advice=N_("Add {child} inside {element} with the full text of the reference, as it appears in the document"),
    )


# identificação da referência no início das mensagens de validate_ref
REF_SUBJECT = {
    (True, True): N_("Reference {ref_id} ({label}):"),
    (True, False): N_("Reference {ref_id}:"),
    (False, True): N_("Reference {label}:"),
}


def ref_subject(ref):
    """
    Modelo e parâmetros que identificam ``ref`` pelo ``@id`` e pelo
    ``<label>``; ``(None, None)`` se ``ref`` não tem nenhum dos dois.
    """
    params = {"ref_id": ref.get("id"), "label": node_text(ref.find("label"))}
    template = REF_SUBJECT.get((bool(params["ref_id"]), bool(params["label"])))
    return template, params


def validate_ref(ref, rules, year_limit_base=None, version=None):
    """
    Valida um ``<ref>`` (ver ``_validate_ref``). Cada mensagem identifica a
    referência pelo ``@id`` e pelo ``<label>``, por exemplo
    ``Line 11: Reference B2 (2): <element-citation ...> does not have <year>``.
    """
    template, params = ref_subject(ref)
    for response in _validate_ref(ref, rules, year_limit_base, version):
        if response and template:
            add_subject(response, template, params)
        yield response


def _validate_ref(ref, rules, year_limit_base=None, version=None):
    """
    Valida um ``<ref>``: presença de ``<element-citation>`` e
    ``<mixed-citation>``; em ``<element-citation>``, tipo de publicação,
    elementos exigidos, ano, ``<comment>``, ``<chapter-title>``, quantidade de
    ``<ext-link>``, páginas, tamanho para o Crossref, ``<size>``,
    ``<date-in-citation>`` e ``<surname>``; em ``<mixed-citation>``, elementos
    permitidos, quantidade de ``<ext-link>`` e texto sem correspondência em
    ``<element-citation>``.

    ``year_limit_base`` é o ano de publicação do documento que cita a
    referência; ``version``, a versão da DTD.
    """
    rules = {**DEFAULT_RULES, **(rules or {})}
    yield from validate_ref_has_element_citation(ref, rules)
    yield from validate_ref_has_mixed_citation(ref, rules)
    element_citation = ref.find("element-citation")
    mixed_citation = ref.find("mixed-citation")

    if element_citation is not None:
        yield validate_element_citation_publication_type_is_allowed(element_citation, rules)
        yield from validate_element_citation_has_required_parts(element_citation, rules)
        yield from validate_element_citation_year_format(element_citation, rules)
        yield from validate_element_citation_year_is_within_limit(element_citation, rules, year_limit_base)
        yield from validate_element_citation_ext_link_is_inside_comment(element_citation, rules)
        yield from validate_element_citation_has_no_chapter_title(element_citation, rules, version)
        yield from validate_citation_has_at_most_one_ext_link(
            element_citation, rules["ext_link_count_element_citation_error_level"]
        )
        yield from validate_element_citation_pages_format(element_citation, rules)
        yield from validate_element_citation_has_lpage_with_fpage(element_citation, mixed_citation, rules)
        yield from validate_element_citation_crossref_max_length(element_citation, rules)
        yield from validate_size_units_is_allowed(element_citation, rules)
        yield from validate_date_in_citation_content_type_is_allowed(element_citation, rules)
        yield from validate_person_group_name_has_surname(element_citation, rules)

    if mixed_citation is not None:
        yield from validate_mixed_citation_sub_tags_are_allowed(mixed_citation, rules)
        yield from validate_citation_has_at_most_one_ext_link(
            mixed_citation, rules["ext_link_count_mixed_citation_error_level"]
        )
        if element_citation is not None:
            yield from validate_mixed_citation_matches_element_citation(ref, element_citation, mixed_citation, rules)


class ReferencesValidation:
    """Valida ``<ref-list>`` e ``<ref>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xml_tree, params=None):
        self.xml_tree = xml_tree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate_ref_list_presence(self):
        """
        ``<ref-list>`` em cada documento, exceto os de tipo isento, as
        traduções (que usam as referências do original) e ``<response>``.
        """
        exempt = self.params["ref_list_exempt_article_types"]
        for document in documents(self.xml_tree):
            if (
                document.tag == "response"
                or _in_translation(document)
                or document.get("article-type") in exempt
            ):
                continue
            yield validate_document_has_ref_list(document, self.params)

    def validate_ref_presence(self):
        for document in documents(self.xml_tree):
            for ref_list in own(document, "./back/ref-list/descendant-or-self::ref-list"):
                yield validate_ref_list_has_ref(ref_list, self.params)

    def validate(self):
        yield from self.validate_ref_list_presence()
        yield from self.validate_ref_presence()
        version = dtd_version(self.xml_tree, self.params)
        for document in documents(self.xml_tree):
            year = citing_year(document)
            for ref in own(document, "./back/ref-list/descendant-or-self::ref-list/ref"):
                yield from validate_ref(ref, self.params, year, version)
