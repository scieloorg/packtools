"""
Validação de ``<contrib>`` e ``<contrib-group>``.

Percorre os ``<contrib>`` de ``<article-meta>`` (artigo) e de ``<front-stub>``
(cada ``<sub-article>`` e ``<response>``) e valida, em cada um: o
``@contrib-type``, a identificação (``<name>``, ``<collab>`` ou
``<anonymous/>``), os ``<role>`` (``@specific-use`` e URI CRediT), o ORCID
(formato, registro) e a afiliação. Em cada documento, valida também o
``@content-type`` de ``<contrib-group>`` (``collab-list``), a presença de
autor e o uso consistente da taxonomia CRediT; entre o documento e cada
tradução dele, o uso da taxonomia CRediT e os termos CRediT de cada
contribuidor. No XML todo, valida o ORCID
atribuído a pessoas diferentes e o ``@id``/``@rid`` de ``<contrib>`` de
``<sub-article>`` repetido do artigo.
"""

import re

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    XML_LANG,
    article_type,
    document_of,
    documents,
    is_translation,
    metadata,
    node_text,
    root_of,
    start_tag,
    translations,
)

ORCID_BLOCKS = re.compile(r"^[0-9a-zA-Z]{4}-[0-9a-zA-Z]{4}-[0-9a-zA-Z]{4}-[0-9a-zA-Z]{4}$")
ORCID_CHARS = re.compile(r"^[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9Xx]$")

ORCID_EXEMPT_ARTICLE_TYPES = (
    "addendum",
    "correction",
    "expression-of-concern",
    "partial-retraction",
    "retraction",
)

CREDIT_TAXONOMY_TERMS_AND_URLS = [
    {"term": "Conceptualization", "uri": "https://credit.niso.org/contributor-roles/conceptualization/"},
    {"term": "Data curation", "uri": "https://credit.niso.org/contributor-roles/data-curation/"},
    {"term": "Formal analysis", "uri": "https://credit.niso.org/contributor-roles/formal-analysis/"},
    {"term": "Funding acquisition", "uri": "https://credit.niso.org/contributor-roles/funding-acquisition/"},
    {"term": "Investigation", "uri": "https://credit.niso.org/contributor-roles/investigation/"},
    {"term": "Methodology", "uri": "https://credit.niso.org/contributor-roles/methodology/"},
    {"term": "Project administration", "uri": "https://credit.niso.org/contributor-roles/project-administration/"},
    {"term": "Resources", "uri": "https://credit.niso.org/contributor-roles/resources/"},
    {"term": "Software", "uri": "https://credit.niso.org/contributor-roles/software/"},
    {"term": "Supervision", "uri": "https://credit.niso.org/contributor-roles/supervision/"},
    {"term": "Validation", "uri": "https://credit.niso.org/contributor-roles/validation/"},
    {"term": "Visualization", "uri": "https://credit.niso.org/contributor-roles/visualization/"},
    {"term": "Writing – original draft", "uri": "https://credit.niso.org/contributor-roles/writing-original-draft/"},
    {"term": "Writing – review & editing", "uri": "https://credit.niso.org/contributor-roles/writing-review-editing/"},
]

DEFAULT_RULES = {
    "contrib_type_error_level": "ERROR",
    "contrib_error_level": "ERROR",
    "contrib_role_error_level": "ERROR",
    "contrib_role_specific_use_error_level": "ERROR",
    "credit_taxonomy_uri_error_level": "ERROR",
    "credit_consistency_error_level": "ERROR",
    "orcid_format_error_level": "ERROR",
    "orcid_is_registered_error_level": "ERROR",
    "orcid_is_unique_error_level": "ERROR",
    "affiliations_error_level": "ERROR",
    "collab_list_error_level": "ERROR",
    "collab_member_name_error_level": "ERROR",
    "collab_member_aff_error_level": "ERROR",
    "collab_member_orcid_error_level": "ERROR",
    "subarticle_collab_id_error_level": "ERROR",
    "author_error_level": "ERROR",
    # função (orcid, nome) -> {"status": ...}; sem ela, o registro não é verificado
    "is_orcid_registered": None,
    "contrib_type_list": ["author", "compiler"],
    "contrib_role_specific_use_list": ["editor", "reviewer"],
    "orcid_exempt_article_types": list(ORCID_EXEMPT_ARTICLE_TYPES),
    "credit_taxonomy_terms_and_urls": CREDIT_TAXONOMY_TERMS_AND_URLS,
}

ROLE_EXAMPLE = (
    '<role content-type="https://credit.niso.org/contributor-roles/conceptualization/">'
    "Conceptualization</role>"
)
NAME_EXAMPLE = "<name><surname>Smith</surname><given-names>John</given-names></name>"


# ---------------------------------------------------------------------------
# ORCID
# ---------------------------------------------------------------------------


def orcid_check_digit(base_digits):
    """
    Calcula o dígito verificador do ORCID (ISO 7064 MOD 11-2) a partir dos
    15 primeiros dígitos.

    https://support.orcid.org/hc/en-us/articles/360006897674-Structure-of-the-ORCID-Identifier
    """
    total = 0
    for digit in base_digits:
        total = (total + int(digit)) * 2
    result = (12 - total % 11) % 11
    return "X" if result == 10 else str(result)


def orcid_format_problem(orcid):
    """
    Retorna ``None`` para um ORCID válido; senão, um de: ``"url"``,
    ``"blocks"``, ``"chars"``, ``"check_digit"``, ``"lowercase_x"``.
    """
    if "http://" in orcid or "https://" in orcid or "orcid.org" in orcid:
        return "url"
    if not ORCID_BLOCKS.match(orcid):
        return "blocks"
    if not ORCID_CHARS.match(orcid):
        return "chars"
    digits = orcid.replace("-", "")
    if orcid_check_digit(digits[:15]) != digits[-1].upper():
        return "check_digit"
    if digits[-1] == "x":
        return "lowercase_x"
    return None


ORCID_PROBLEMS = {
    "url": (
        N_('{contrib} has the ORCID "{orcid}" written as a link'),
        N_("Keep only the identifier, without https://orcid.org/. Example: {example}"),
    ),
    "blocks": (
        N_('{contrib} has the ORCID "{orcid}", which does not follow the format 0000-0000-0000-0000'),
        N_("Correct the ORCID: it has 16 characters in 4 groups of 4, separated by hyphens. Example: {example}"),
    ),
    "chars": (
        N_('{contrib} has the ORCID "{orcid}", which has characters other than digits'),
        N_("Correct the ORCID: use only digits, except the last character, which can be a digit or X. Example: {example}"),
    ),
    "check_digit": (
        N_('{contrib} has the ORCID "{orcid}", whose last character (check digit) is not correct'),
        N_("The ORCID was probably typed wrong. Confirm the correct ORCID with the author or at https://orcid.org"),
    ),
    "lowercase_x": (
        N_('{contrib} has the ORCID "{orcid}", which ends with a lowercase x'),
        N_('Replace the lowercase x with uppercase X: "{fixed}"'),
    ),
}

ORCID_EXAMPLE = '<contrib-id contrib-id-type="orcid">0000-0002-1825-0097</contrib-id>'


# ---------------------------------------------------------------------------
# navegação
# ---------------------------------------------------------------------------


def contrib_groups(document):
    """Retorna os ``<contrib-group>`` dos metadados do documento."""
    meta = metadata(document)
    if meta is None:
        return []
    return meta.xpath(".//contrib-group")


def contribs(document):
    """Retorna os ``<contrib>`` dos metadados do documento."""
    meta = metadata(document)
    if meta is None:
        return []
    return meta.xpath(".//contrib-group//contrib")


def full_name(contrib):
    """Retorna o nome completo da pessoa (``<name>``) ou ``None``."""
    name = contrib.find("name")
    if name is None:
        return None
    parts = [
        node_text(name.find(part))
        for part in ("prefix", "given-names", "surname", "suffix")
    ]
    return " ".join(part for part in parts if part) or None


def contrib_label(contrib):
    """
    Retorna a marca de abertura do ``<contrib>`` seguida do nome da pessoa ou
    da instituição, para as mensagens.
    """
    name = full_name(contrib) or node_text(contrib.find("collab"))
    if name:
        return f"{start_tag(contrib)} ({name})"
    return start_tag(contrib)


def get_orcid_node(contrib):
    found = contrib.xpath('contrib-id[@contrib-id-type="orcid"]')
    return found[0] if found else None


def is_collab_member(contrib):
    group = contrib.xpath("ancestor::contrib-group[1]")
    return bool(group) and group[0].get("content-type") == "collab-list"


def affs_by_id(document):
    """
    Retorna as ``<aff>`` que um ``<contrib>`` do documento pode referenciar:
    as do próprio documento e, se não houver com o mesmo ``@id``, as dos
    documentos que o contêm. Assim, ``@id`` repetido em outro
    ``<sub-article>`` não é confundido.
    """
    chain = []
    node = document
    while node is not None:
        chain.append(node)
        node = document_of(node.getparent()) if node.getparent() is not None else None
    found = {}
    for doc in reversed(chain):
        for aff in doc.xpath(".//aff[@id]"):
            if document_of(aff) is doc:
                found[aff.get("id")] = aff
    return found


def _credit_uri_key(uri):
    return re.sub(r"^https?://", "", uri.strip()).rstrip("/")


def _credit_uri_slug(uri):
    return _credit_uri_key(uri).lower().replace("–", "-")


def _find_credit_uri(uri, credit_uris):
    slug = _credit_uri_slug(uri)
    for credit_uri in credit_uris:
        if _credit_uri_slug(credit_uri) == slug:
            return credit_uri
    return None


def _params(rules):
    return {**DEFAULT_RULES, **(rules or {})}


# ---------------------------------------------------------------------------
# <contrib>
# ---------------------------------------------------------------------------


def validate_contrib_type_is_allowed(contrib, rules):
    """``@contrib-type`` é obrigatório e deve estar em ``contrib_type_list``."""
    return checks.allowed_value(
        contrib,
        "contrib-type",
        rules["contrib_type_list"],
        rules["contrib_type_error_level"],
    )


def validate_contrib_has_name_or_collab(contrib, rules):
    """
    O ``<contrib>`` deve ter ``<name>`` ou ``<collab>`` (no parecer,
    ``<name>`` ou ``<anonymous/>``). Membro de ``collab-list`` deve ter
    ``<name>``.
    """
    name = contrib.find("name")
    collab = contrib.find("collab")
    anonymous = contrib.find("anonymous")
    doc_type = article_type(document_of(contrib))

    if is_collab_member(contrib):
        found = name
        title = "collab member name"
        error_level = rules["collab_member_name_error_level"]
        expected = "<name>"
        problem = N_('{element} is a member of the group listed in <contrib-group content-type="collab-list"> and does not have <name>')
        advice = N_("Add the name of the member inside {element}. Example: {example}")
    elif doc_type == "reviewer-report":
        found = name if name is not None else anonymous
        title = "contributor"
        error_level = rules["contrib_error_level"]
        expected = "<name> or <anonymous/>"
        problem = N_("{element} does not have the name of the reviewer (<name>) or <anonymous/>")
        advice = N_("Add the name of the reviewer inside {element}. Example: {example}. If the review is anonymous, add <anonymous/>")
    else:
        found = name if name is not None else collab
        title = "contributor"
        error_level = rules["contrib_error_level"]
        expected = "<name> or <collab>"
        problem = N_("{element} does not have the name of the person (<name>) or of the institution (<collab>)")
        advice = N_("Add the name of the person inside {element}. Example: {example}. For an institution or group, use <collab>Name of the group</collab>")

    return result(
        found if found is not None else contrib,
        title=title,
        item="contrib",
        sub_item=expected,
        validation_type="exist",
        is_valid=found is not None,
        error_level=error_level,
        problem=problem,
        advice=advice,
        params={"example": NAME_EXAMPLE},
        expected=expected,
        obtained=start_tag(found) if found is not None else None,
        related=[contrib] if found is not None else None,
    )


def validate_contrib_has_role(contrib, rules):
    """
    O ``<contrib>`` deve ter ``<role>``. Só gera resultado quando falta.
    """
    if contrib.find("role") is not None:
        return
    yield checks.required_element(
        contrib,
        "role",
        rules["contrib_role_error_level"],
        title="contributor role",
        problem=N_("{contrib} does not have <role>, which describes the contribution of the contributor"),
        advice=N_("Add <role> inside {element}. Example: {example}"),
        params={"contrib": contrib_label(contrib), "example": ROLE_EXAMPLE},
    )


def validate_role_specific_use_is_allowed(role, contrib, rules):
    """
    ``@specific-use`` de ``<role>`` deve estar em
    ``contrib_role_specific_use_list``; é obrigatório no parecer.
    """
    is_reviewer_report = article_type(document_of(contrib)) == "reviewer-report"
    response = checks.allowed_value(
        role,
        "specific-use",
        rules["contrib_role_specific_use_list"],
        rules["contrib_role_specific_use_error_level"],
        required=is_reviewer_report,
        title="contributor role type",
    )
    if response:
        yield response


def validate_role_credit_uri_is_allowed(role, contrib, rules):
    """
    ``@content-type`` de ``<role>``, se presente, deve ser uma URI da
    taxonomia CRediT. http:// e https://, com ou sem a barra final, são
    aceitos. O texto de ``<role>`` não é comparado com os termos, pois pode
    estar traduzido.
    """
    uri = role.get("content-type")
    credit_uris = [item["uri"] for item in rules["credit_taxonomy_terms_and_urls"] or []]
    if not uri or not credit_uris:
        return
    expected_uri = _find_credit_uri(uri, credit_uris)
    is_valid = bool(expected_uri) and _credit_uri_key(uri) == _credit_uri_key(expected_uri)
    if expected_uri:
        problem = N_('{element} has the CRediT URI "{uri}" written differently from the official one')
        advice = N_('Replace "{uri}" with "{expected_uri}"')
    else:
        problem = N_('{element} has the value "{uri}" in @content-type, which is not a CRediT taxonomy URI')
        advice = N_("In @content-type, use the URI of the CRediT term that corresponds to the role. Example: {example}. The list of terms is at https://credit.niso.org/")
    yield result(
        role,
        title="CRediT taxonomy URI",
        item="role",
        sub_item="@content-type",
        validation_type="value in list",
        is_valid=is_valid,
        error_level=rules["credit_taxonomy_uri_error_level"],
        problem=problem,
        advice=advice,
        params={"uri": uri, "expected_uri": expected_uri, "example": ROLE_EXAMPLE},
        expected=expected_uri or "CRediT URI",
        obtained=uri,
        related=[contrib],
    )


def _is_person(contrib):
    return contrib.find("anonymous") is None and contrib.find("name") is not None


def validate_orcid_format(contrib, rules):
    """
    Pessoa (``<name>``) deve ter ORCID válido, exceto nos tipos de documento
    em ``orcid_exempt_article_types``.
    """
    if not _is_person(contrib):
        return
    member = is_collab_member(contrib)
    error_level = rules["collab_member_orcid_error_level" if member else "orcid_format_error_level"]
    label = contrib_label(contrib)
    orcid_node = get_orcid_node(contrib)
    orcid = node_text(orcid_node)

    if not orcid:
        doc_type = article_type(document_of(contrib))
        if doc_type in rules["orcid_exempt_article_types"]:
            return
        if member:
            problem = N_('{contrib} is a member of the group listed in <contrib-group content-type="collab-list"> and does not have ORCID')
            advice = N_("Add the ORCID of the member inside {element}. Example: {example}. Without ORCID, the members cannot have the article credited to them in their curricula")
        else:
            problem = N_("{contrib} does not have ORCID")
            advice = N_("Add the ORCID of the author inside {element}. Example: {example}")
        yield result(
            orcid_node if orcid_node is not None else contrib,
            title="ORCID format",
            item="contrib-id",
            sub_item='@contrib-id-type="orcid"',
            validation_type="exist",
            is_valid=False,
            error_level=error_level,
            problem=problem,
            advice=advice,
            params={"contrib": label, "example": ORCID_EXAMPLE},
            expected="valid ORCID",
            obtained=None,
            related=[contrib] if orcid_node is not None else None,
        )
        return

    problem = orcid_format_problem(orcid)
    problem_text, advice_text = ORCID_PROBLEMS[problem or "blocks"]
    yield result(
        orcid_node,
        title="ORCID format",
        item="contrib-id",
        sub_item='@contrib-id-type="orcid"',
        validation_type="format",
        is_valid=problem is None,
        error_level=error_level,
        problem=problem_text,
        advice=advice_text,
        params={
            "contrib": label,
            "orcid": orcid,
            "example": ORCID_EXAMPLE,
            "fixed": orcid[:-1] + "X",
        },
        expected="valid ORCID",
        obtained=orcid,
        related=[contrib],
    )


def validate_orcid_is_registered(contrib, rules):
    """
    O ORCID (com formato válido) da pessoa está registrado, segundo a função
    ``is_orcid_registered`` das regras; sem ela, não é verificado.
    """
    is_orcid_registered = rules["is_orcid_registered"]
    if not is_orcid_registered or not _is_person(contrib):
        return
    label = contrib_label(contrib)
    orcid_node = get_orcid_node(contrib)
    orcid = node_text(orcid_node)
    if orcid and orcid_format_problem(orcid) is None:
        response = is_orcid_registered(orcid, full_name(contrib))
        yield result(
            orcid_node,
            title="Registered ORCID",
            item="contrib-id",
            sub_item='@contrib-id-type="orcid"',
            validation_type="registered",
            is_valid=response["status"] == "registered",
            error_level=rules["orcid_is_registered_error_level"],
            problem=N_('It was not possible to confirm automatically that the ORCID "{orcid}" of {contrib} is registered'),
            advice=N_("Check at https://orcid.org/{orcid} that the ORCID exists and belongs to {name}"),
            params={"contrib": label, "orcid": orcid, "name": full_name(contrib)},
            expected="registered",
            obtained=response["status"],
            related=[contrib],
        )


def _aff_rules(contrib, rules):
    member = is_collab_member(contrib)
    error_level = rules["collab_member_aff_error_level" if member else "affiliations_error_level"]
    title = "collab member affiliation" if member else "affiliation"
    return error_level, title


def validate_contrib_has_aff(contrib, rules):
    """
    O ``<contrib>`` (exceto ``<anonymous/>``) deve ter afiliação:
    ``<aff>`` dentro de ``<contrib>`` ou ``<xref ref-type="aff">`` (o destino
    do ``<xref>`` é validado por ``validate_contrib_xref_rid_matches_aff``).
    """
    if contrib.find("anonymous") is not None:
        return
    error_level, title = _aff_rules(contrib, rules)
    own_affs = contrib.findall("aff")
    if own_affs:
        yield result(
            own_affs[0],
            title=title,
            item="contrib",
            sub_item="aff",
            validation_type="exist",
            is_valid=True,
            error_level=error_level,
            problem="",
            advice="",
            expected="affiliation",
            obtained=own_affs[0].get("id") or start_tag(own_affs[0]),
            related=[contrib],
        )
    elif not contrib.xpath('xref[@ref-type="aff"]'):
        yield result(
            contrib,
            title=title,
            item="contrib",
            sub_item="xref",
            validation_type="exist",
            is_valid=False,
            error_level=error_level,
            problem=N_("{contrib} does not have affiliation"),
            advice=N_('Add <xref ref-type="aff" rid="aff1"/> inside {element}, where "aff1" is the id of the <aff> of this contributor'),
            params={"contrib": contrib_label(contrib)},
            expected="affiliation",
            obtained=None,
        )


def validate_contrib_xref_rid_matches_aff(contrib, rules, affs):
    """
    O ``@rid`` de cada ``<xref ref-type="aff">`` do ``<contrib>`` é o ``@id``
    de uma ``<aff>`` do documento (``affs``). Não se aplica quando o
    ``<contrib>`` tem ``<aff>`` própria.
    """
    if contrib.find("anonymous") is not None or contrib.find("aff") is not None:
        return
    error_level, title = _aff_rules(contrib, rules)
    label = contrib_label(contrib)
    for xref in contrib.xpath('xref[@ref-type="aff"]'):
        rid = xref.get("rid")
        aff = affs.get(rid) if rid else None
        yield result(
            xref,
            title=title,
            item="contrib",
            sub_item="xref",
            validation_type="match",
            is_valid=aff is not None,
            error_level=error_level,
            problem=N_('{element} of {contrib} refers to the affiliation "{rid}", but there is no <aff id="{rid}"> in this document'),
            advice=N_('Correct the rid of {element} with the id of the <aff> of this contributor, or add the missing <aff id="{rid}">'),
            params={"contrib": label, "rid": rid or ""},
            expected="affiliation",
            obtained=rid,
            related=[contrib, aff],
        )


def validate_contrib(contrib, rules=None, affs=None):
    """
    Valida um ``<contrib>``: ``@contrib-type``, identificação (``<name>``,
    ``<collab>`` ou ``<anonymous/>``), ``<role>`` (presença,
    ``@specific-use`` e URI CRediT), ORCID (formato e registro) e afiliação
    (presença e destino do ``<xref>``).
    """
    rules = _params(rules)
    if affs is None:
        affs = affs_by_id(document_of(contrib))
    yield validate_contrib_type_is_allowed(contrib, rules)
    yield validate_contrib_has_name_or_collab(contrib, rules)
    yield from validate_contrib_has_role(contrib, rules)
    for role in contrib.findall("role"):
        yield from validate_role_specific_use_is_allowed(role, contrib, rules)
        yield from validate_role_credit_uri_is_allowed(role, contrib, rules)
    yield from validate_orcid_format(contrib, rules)
    yield from validate_orcid_is_registered(contrib, rules)
    yield from validate_contrib_has_aff(contrib, rules)
    yield from validate_contrib_xref_rid_matches_aff(contrib, rules, affs)


# ---------------------------------------------------------------------------
# documento
# ---------------------------------------------------------------------------


def validate_contrib_group_content_type_is_allowed(group, rules, document_has_collab):
    """
    ``<contrib-group content-type="collab-list">`` lista os membros de um
    ``<collab>``: é esperado no grupo de pessoas de um documento que tem
    ``<collab>``. Nos demais grupos, ``@content-type`` não é esperado.
    """
    value = group.get("content-type")
    has_collab = bool(group.xpath(".//collab"))
    has_name = bool(group.xpath(".//name"))
    if has_collab:
        kind = "institutional"
        expected = None
    elif has_name or value == "collab-list":
        kind = "person"
        expected = "collab-list" if document_has_collab else None
    else:
        kind = "anonymous"
        expected = None

    if expected and not value:
        problem = N_("{element} lists people, and the document has <collab>, but the group is not identified as the list of members of <collab>")
        advice = N_('If these people are members of the group in <collab>, use <contrib-group content-type="collab-list">. Example: <contrib-group content-type="collab-list"><contrib contrib-type="author"><name>...</name></contrib></contrib-group>')
    elif expected:
        problem = N_('{element} has content-type="{value}", but a group of members of <collab> is identified with content-type="collab-list"')
        advice = N_('Replace content-type="{value}" with content-type="collab-list"')
    elif value == "collab-list" and kind == "person":
        problem = N_('{element} has content-type="collab-list", which identifies the members of a <collab>, but the document has no <collab>')
        advice = N_('Remove content-type="collab-list" from {element} or add the <contrib> with the <collab> of which these people are members')
    else:
        problem = N_('{element} has content-type="{value}", which is not expected in a group of authors')
        advice = N_('Remove content-type="{value}" from {element}')

    return result(
        group,
        title=f"{kind} contributor group type",
        item="contrib-group",
        sub_item="@content-type",
        validation_type="value",
        is_valid=value == expected,
        error_level=rules["collab_list_error_level"],
        problem=problem,
        advice=advice,
        params={"value": value},
        expected=expected,
        obtained=value,
    )


def validate_document_has_author(document, rules):
    """
    O documento com ``<contrib>`` deve ter um ``<contrib contrib-type="author">``,
    exceto o parecer (reviewer-report) e a tradução.
    """
    nodes = contribs(document)
    if not nodes or is_translation(document) or article_type(document) == "reviewer-report":
        return None
    authors = [node for node in nodes if node.get("contrib-type") == "author"]
    group = nodes[0].xpath("ancestor::contrib-group[last()]")[0]
    return result(
        authors[0] if authors else group,
        title="author",
        item="contrib-group",
        sub_item="@contrib-type",
        validation_type="exist",
        is_valid=bool(authors),
        error_level=rules["author_error_level"],
        problem=N_('{element} has no <contrib contrib-type="author">'),
        advice=N_('Identify the authors of the document with <contrib contrib-type="author">'),
        expected='<contrib contrib-type="author">',
        obtained=start_tag(authors[0]) if authors else None,
    )


def validate_document_credit_taxonomy_is_consistent(document, rules):
    """
    A taxonomia CRediT (``<role content-type="URI CRediT">``) deve ser usada
    por todos os contribuidores do documento ou por nenhum ("tudo ou nada").
    """
    with_credit = []
    without_credit = []
    for contrib in contribs(document):
        roles = contrib.findall("role")
        if contrib.find("anonymous") is not None or not roles:
            continue
        credit = [role for role in roles if role.get("content-type")]
        other = [role for role in roles if not role.get("content-type")]
        if credit and other:
            yield result(
                other[0],
                title="CRediT taxonomy consistency - mixed roles",
                item="role",
                sub_item="@content-type",
                validation_type="consistency",
                is_valid=False,
                error_level=rules["credit_consistency_error_level"],
                problem=N_("{contrib} has roles with the CRediT taxonomy (@content-type) and {element} without it"),
                advice=N_('Use the CRediT taxonomy in all <role> of the contributor: add to {element} the @content-type with the URI of the corresponding CRediT term. Example: {example}'),
                params={"contrib": contrib_label(contrib), "example": ROLE_EXAMPLE},
                expected="all roles with CRediT",
                obtained=start_tag(other[0]),
                related=[contrib, *credit, *other[1:]],
            )
        if credit:
            with_credit.append(contrib)
        else:
            without_credit.append(contrib)
    if not with_credit:
        return
    for contrib in without_credit:
        yield result(
            contrib,
            title="CRediT taxonomy consistency - document level",
            item="role",
            sub_item="@content-type",
            validation_type="consistency",
            is_valid=False,
            error_level=rules["credit_consistency_error_level"],
            problem=N_("{contrib} does not use the CRediT taxonomy in <role>, but other contributors of the document use it (line {lines})"),
            advice=N_("Use the CRediT taxonomy for all contributors or for none: add to each <role> of {element} the @content-type with the URI of the corresponding CRediT term. Example: {example}"),
            params={
                "contrib": contrib_label(contrib),
                "lines": with_credit[0].sourceline,
                "example": ROLE_EXAMPLE,
            },
            expected="all contributors with CRediT",
            obtained=None,
            related=with_credit[:1],
        )


# ---------------------------------------------------------------------------
# original x tradução
# ---------------------------------------------------------------------------

# Problema e orientação quando só uma das versões (original ou tradução) usa a
# taxonomia CRediT; a chave é a versão em que falta a marcação.
CREDIT_MISSING_IN_VERSION = {
    "original": (
        N_("The contributors of the original ({lang}) do not use the CRediT taxonomy in <role>, but those of the translation ({other_lang}) use it (line {lines})"),
        N_("Use the CRediT taxonomy in the original ({lang}) as in the translation ({other_lang}): add to each <role> of the original the @content-type with the URI of the corresponding CRediT term. Example: {example}"),
    ),
    "translation": (
        N_("The contributors of the translation ({lang}) do not use the CRediT taxonomy in <role>, but those of the original ({other_lang}) use it (line {lines})"),
        N_("Use the CRediT taxonomy in the translation ({lang}) as in the original ({other_lang}): add to each <role> of the translation the @content-type with the URI of the corresponding CRediT term. Example: {example}"),
    ),
}


def _roles(document):
    """``<role>`` dos contribuidores identificados (sem ``<anonymous/>``)."""
    return [
        role
        for contrib in contribs(document)
        if contrib.find("anonymous") is None
        for role in contrib.findall("role")
    ]


def _credit_codes(contrib, rules):
    """Termos CRediT (``@content-type`` de ``<role>``) do contribuidor."""
    terms = {
        _credit_uri_slug(item["uri"]): item["term"]
        for item in rules["credit_taxonomy_terms_and_urls"] or []
    }
    codes = {}
    for role in contrib.findall("role"):
        uri = role.get("content-type")
        if uri:
            slug = _credit_uri_slug(uri)
            codes[slug] = terms.get(slug, uri.strip())
    return codes


def _same_person(contrib, other):
    """
    Mesmo contribuidor no original e na tradução: mesmo ORCID (quando os dois
    têm) ou, sem ORCID, mesmo nome.
    """
    orcid = node_text(get_orcid_node(contrib))
    other_orcid = node_text(get_orcid_node(other))
    if orcid and other_orcid:
        return orcid == other_orcid
    name = full_name(contrib) or node_text(contrib.find("collab"))
    return bool(name) and name == (full_name(other) or node_text(other.find("collab")))


def validate_translation_credit_is_consistent(original, translation, rules):
    """
    O original e a tradução usam (ou não) a taxonomia CRediT do mesmo jeito.
    Só compara quando os contribuidores das duas versões têm ``<role>``. O
    resultado aponta a versão em que falta a marcação.
    """
    original_roles = _roles(original)
    translation_roles = _roles(translation)
    if not original_roles or not translation_roles:
        return None
    original_credit = [role for role in original_roles if role.get("content-type")]
    translation_credit = [role for role in translation_roles if role.get("content-type")]
    langs = {"original": original.get(XML_LANG), "translation": translation.get(XML_LANG)}
    missing = None
    if original_credit and not translation_credit:
        missing, node, other = "translation", translation_roles[0], original_credit[0]
    elif translation_credit and not original_credit:
        missing, node, other = "original", original_roles[0], translation_credit[0]
    else:
        node, other = translation_roles[0], original_roles[0]
    other_version = "original" if missing == "translation" else "translation"
    problem, advice = CREDIT_MISSING_IN_VERSION[missing or "translation"]
    return result(
        node,
        title="CRediT taxonomy consistency - translation",
        item="role",
        sub_item="@content-type",
        validation_type="consistency",
        is_valid=missing is None,
        error_level=rules["credit_consistency_error_level"],
        problem=problem,
        advice=advice,
        params={
            "lang": langs[missing] if missing else langs["translation"],
            "other_lang": langs[other_version] if missing else langs["original"],
            "lines": other.sourceline,
            "example": ROLE_EXAMPLE,
        },
        expected="CRediT in the original and in the translation, or in neither",
        obtained=f"CRediT missing in the {missing}" if missing else None,
        related=[other],
    )


def validate_translation_credit_roles_match(original, translation, rules):
    """
    Cada contribuidor tem os mesmos termos CRediT no original e na tradução.
    Os contribuidores são casados pela posição e confirmados pelo ORCID (ou,
    sem ORCID, pelo nome); os que não se casam não são comparados.
    """
    langs = {"original": original.get(XML_LANG), "translation": translation.get(XML_LANG)}
    for contrib, other in zip(contribs(original), contribs(translation)):
        if not _same_person(contrib, other):
            continue
        codes = _credit_codes(contrib, rules)
        other_codes = _credit_codes(other, rules)
        if not codes or not other_codes:
            continue
        only_original = [codes[code] for code in codes if code not in other_codes]
        only_translation = [other_codes[code] for code in other_codes if code not in codes]
        yield result(
            other,
            title="CRediT roles - translation",
            item="role",
            sub_item="@content-type",
            validation_type="match",
            is_valid=not (only_original or only_translation),
            error_level=rules["credit_consistency_error_level"],
            problem=N_("{contrib} has different CRediT terms in the original ({original_lang}, line {lines}) and in the translation ({lang}). Only in the original: {only_original}. Only in the translation: {only_translation}"),
            advice=N_("Check the roles of {contrib} and use the same CRediT terms (@content-type of <role>) in the original and in the translation"),
            params={
                "contrib": contrib_label(other),
                "original_lang": langs["original"],
                "lang": langs["translation"],
                "lines": contrib.sourceline,
                "only_original": ", ".join(only_original) or "-",
                "only_translation": ", ".join(only_translation) or "-",
            },
            expected=", ".join(codes.values()),
            obtained=", ".join(other_codes.values()),
            related=[contrib],
        )


def validate_translations_credit(document, rules):
    """
    Compara o uso da taxonomia CRediT entre o documento e cada tradução dele.
    Pareceres (e outros ``<sub-article>``) são comparados com as suas
    próprias traduções, não com o artigo.
    """
    for translation in translations(document):
        response = validate_translation_credit_is_consistent(document, translation, rules)
        if response:
            yield response
        yield from validate_translation_credit_roles_match(document, translation, rules)


# ---------------------------------------------------------------------------
# XML
# ---------------------------------------------------------------------------


def validate_orcid_is_unique(xmltree, rules):
    """
    O mesmo ORCID não pode ser atribuído a pessoas diferentes. A mesma
    pessoa pode aparecer com o mesmo ORCID no artigo e nos ``<sub-article>``.
    """
    by_orcid = {}
    for doc in documents(xmltree):
        for contrib in contribs(doc):
            orcid_node = get_orcid_node(contrib)
            orcid = node_text(orcid_node)
            if orcid:
                by_orcid.setdefault(orcid, []).append((orcid_node, contrib))
    for orcid, items in by_orcid.items():
        names = {full_name(contrib) for _, contrib in items}
        if len(names) < 2:
            continue
        for orcid_node, contrib in items:
            others = [
                (node, other)
                for node, other in items
                if full_name(other) != full_name(contrib)
            ]
            yield result(
                orcid_node,
                title="Unique ORCID",
                item="contrib-id",
                sub_item='@contrib-id-type="orcid"',
                validation_type="uniqueness",
                is_valid=False,
                error_level=rules["orcid_is_unique_error_level"],
                problem=N_('The ORCID "{orcid}" of {contrib} is also assigned to {others} (line {lines})'),
                advice=N_("Each person has their own ORCID. Confirm the correct ORCID of each contributor with the authors"),
                params={
                    "orcid": orcid,
                    "contrib": contrib_label(contrib),
                    "others": ", ".join(full_name(other) for _, other in others),
                    "lines": ", ".join(str(other.sourceline) for _, other in others),
                },
                expected="unique ORCID",
                obtained=orcid,
                related=[contrib] + [other for _, other in others],
            )


# Problema e orientação para @id/@rid de <contrib> do subartigo que repete
# um valor do artigo principal. A unicidade é regra do @id, não do @rid.
REPEATED_IN_SUB_ARTICLE = {
    "id": (
        N_("The @id of {element} in {document} repeats a value already used in the main article (line {lines}): {value}"),
        N_('Each @id must be unique in the XML. Use another value, for example "{example}"'),
    ),
    "rid": (
        N_("The @rid of {element} in {document} repeats a value already used in the main article (line {lines}): {value}"),
        N_('Use another value, for example "{example}"'),
    ),
}


def validate_sub_article_contrib_ids_are_unique(xmltree, rules):
    """
    ``@id`` e ``@rid`` de ``<contrib>`` de ``<sub-article>``/``<response>``
    não podem repetir os de ``<contrib>`` do artigo principal.

    Vale para todo ``<contrib>`` (pessoa ou ``<collab>``) e todo tipo de
    subartigo, não só para ``<collab>`` em tradução.
    """
    root = root_of(xmltree)
    in_article = {}
    for contrib in contribs(root):
        for attribute in ("id", "rid"):
            if value := contrib.get(attribute):
                in_article.setdefault((attribute, value), contrib)
    for doc in documents(xmltree):
        if doc is root:
            continue
        for contrib in contribs(doc):
            for attribute in ("id", "rid"):
                value = contrib.get(attribute)
                original = in_article.get((attribute, value)) if value else None
                if original is None:
                    continue
                yield result(
                    contrib,
                    title=f"contrib @{attribute} uniqueness in sub-article",
                    item="contrib",
                    sub_item=f"@{attribute}",
                    validation_type="uniqueness",
                    is_valid=False,
                    error_level=rules["subarticle_collab_id_error_level"],
                    problem=REPEATED_IN_SUB_ARTICLE[attribute][0],
                    advice=REPEATED_IN_SUB_ARTICLE[attribute][1],
                    params={
                        "value": value,
                        "lines": original.sourceline,
                        "document": start_tag(doc),
                        "example": f"{value}-{doc.get('id') or 's1'}",
                    },
                    expected=f"{attribute} different from the main article",
                    obtained=value,
                    related=[original],
                )


class XMLContribsValidation:
    """Valida os ``<contrib>`` do artigo, dos ``<sub-article>`` e ``<response>``."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = _params(params)

    def validate(self):
        for doc in documents(self.xmltree):
            affs = affs_by_id(doc)
            doc_contribs = contribs(doc)
            for contrib in doc_contribs:
                yield from validate_contrib(contrib, self.params, affs)
            has_collab = any(contrib.find("collab") is not None for contrib in doc_contribs)
            for group in contrib_groups(doc):
                yield validate_contrib_group_content_type_is_allowed(group, self.params, has_collab)
            response = validate_document_has_author(doc, self.params)
            if response:
                yield response
            yield from validate_document_credit_taxonomy_is_consistent(doc, self.params)
            if not is_translation(doc):
                yield from validate_translations_credit(doc, self.params)
        yield from validate_sub_article_contrib_ids_are_unique(self.xmltree, self.params)
        yield from validate_orcid_is_unique(self.xmltree, self.params)
