"""
Validação de ``<xref>`` (SPS 1.10).

Para cada ``<xref>``: presença de ``@rid`` e ``@ref-type``, valor de
``@ref-type`` e existência do elemento referido. Para cada documento
(``<article>`` e ``<sub-article>`` que não é tradução): ao menos uma citação
bibliográfica (``<xref ref-type="bibr">``); um ``<sub-article>`` dentro de
uma tradução não é validado à parte. Para cada elemento que deve ser
citado no texto (``elements_requires_xref_rid`` e
``attrib_name_and_value_requires_xref``): ao menos um ``<xref>`` que aponte
para ele.

Escopo dos ``@id``: um ``<xref>`` pode apontar para um elemento de outro
documento do mesmo XML (por exemplo, a tradução cita as referências do
artigo), mas um elemento que deve ser citado tem de ser citado no próprio
documento (cada tradução tem as suas figuras e tabelas). A exceção é
``<ref>``: a lista de referências é a do documento traduzido, e a citação
feita numa tradução conta. Um ``@rid`` é procurado primeiro no documento do
``<xref>`` e, depois, no XML todo.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    article_type,
    documents,
    is_translation,
    node_text,
    own,
    root_of,
    translations,
)

# Allowed values for @ref-type per SPS 1.10
REF_TYPES = [
    "aff",
    "app",
    "author-notes",
    "bibr",
    "bio",
    "boxed-text",
    "contrib",
    "corresp",
    "disp-formula",
    "fig",
    "fn",
    "list",
    "sec",
    "supplementary-material",
    "table",
    "table-fn",
]

BIBR_PRESENCE_EXEMPT_ARTICLE_TYPES = (
    "addendum",
    "correction",
    "expression-of-concern",
    "partial-retraction",
    "retraction",
    "reviewer-report",
)

DEFAULT_RULES = {
    "elements_requires_xref_rid": ["fig", "disp-formula", "table-wrap", "ref", "aff"],
    "attrib_name_and_value_requires_xref": [{"name": "sec-type", "value": "transcript"}],
    "xref_rid_error_level": "ERROR",
    "element_id_error_level": "ERROR",
    "attrib_name_and_value_requires_xref_error_level": "CRITICAL",
    "rid_presence_error_level": "CRITICAL",
    "ref_type_presence_error_level": "CRITICAL",
    "ref_type_value_error_level": "ERROR",
    "bibr_presence_error_level": "ERROR",
    "bibr_presence_exempt_article_types": BIBR_PRESENCE_EXEMPT_ARTICLE_TYPES,
    "ref_type_list": REF_TYPES,
}

# @ref-type de cada elemento, quando diferente do nome do elemento
REF_TYPE = {"table-wrap": "table", "ref": "bibr"}

# elementos que valem também para as traduções do documento: a citação feita
# numa tradução conta (a lista de referências é a do documento traduzido)
CITED_IN_TRANSLATIONS = ("ref",)

# traços que indicam um intervalo de citações: <xref>1</xref>-<xref>5</xref>
RANGE_SEPARATORS = ("-", "‐", "‑", "‒", "–", "—")


def rids(xref):
    """Retorna os ``@id`` referidos por ``xref`` (``@rid`` aceita vários)."""
    return (xref.get("rid") or "").split()


def ids(nodes):
    """Retorna ``{id: nó}``; para ``@id`` repetido, o primeiro."""
    found = {}
    for node in nodes:
        found.setdefault(node.get("id"), node)
    return found


def citing_xrefs(document, with_translations=False):
    """
    Retorna os ``<xref>`` com ``@rid`` do documento e, se
    ``with_translations``, também os de suas traduções.
    """
    docs = [document, *(translations(document) if with_translations else [])]
    return [xref for doc in docs for xref in own(doc, ".//xref[@rid]")]


def cited_ids(xrefs):
    """
    Retorna os ``@id`` citados pelos ``xrefs``, inclusive os que estão dentro
    de um intervalo (``<xref rid="B1">1</xref>-<xref rid="B5">5</xref>`` cita
    também B2, B3 e B4).
    """
    cited = {rid: xref for xref in xrefs for rid in rids(xref)}
    for xref in xrefs:
        following = xref.getnext()
        if (
            following is None
            or following.tag != "xref"
            or (xref.tail or "").strip() not in RANGE_SEPARATORS
            or xref.get("ref-type") != following.get("ref-type")
        ):
            continue
        start, end = cited_range_ends(xref, following)
        if start is None:
            continue
        siblings = list(start.itersiblings())
        if end not in siblings:
            continue
        for node in siblings[: siblings.index(end)]:
            if node.get("id"):
                cited.setdefault(node.get("id"), xref)
    return cited


def cited_range_ends(first, last):
    """Retorna os elementos referidos pelo início e pelo fim do intervalo."""
    root = root_of(first.getroottree())
    first_rids, last_rids = rids(first), rids(last)
    if not first_rids or not last_rids:
        return None, None
    start = root.xpath(".//*[@id=$id]", id=first_rids[-1])
    end = root.xpath(".//*[@id=$id]", id=last_rids[0])
    if not start or not end:
        return None, None
    return start[0], end[0]


def validate_xref_has_rid(xref, rules):
    """``<xref>`` deve ter ``@rid``."""
    return checks.required_attribute(
        xref,
        "rid",
        rules["rid_presence_error_level"],
        example='<xref ref-type="bibr" rid="B1">',
        title="xref @rid",
    )


def validate_xref_has_ref_type(xref, rules):
    """``<xref>`` deve ter ``@ref-type``."""
    return checks.required_attribute(
        xref,
        "ref-type",
        rules["ref_type_presence_error_level"],
        example='<xref ref-type="bibr" rid="B1">',
        title="xref @ref-type",
    )


def validate_xref_ref_type_is_allowed(xref, rules):
    """``@ref-type`` (se houver) deve estar em ``ref_type_list``."""
    return checks.allowed_value(
        xref,
        "ref-type",
        rules["ref_type_list"],
        rules["ref_type_value_error_level"],
        required=False,
        title="xref @ref-type value",
    )


def validate_xref_rid_matches_element_id(xref, targets_by_id, rules):
    """Cada valor de ``@rid`` deve ser o ``@id`` de um elemento."""
    for rid in rids(xref):
        yield checks.reference_exists(
            xref,
            rid,
            targets_by_id,
            rules["xref_rid_error_level"],
            title="xref @rid id correspondence",
        )


def validate_xref(xref, targets_by_id, rules):
    """
    Valida um ``<xref>``: presença de ``@rid`` e ``@ref-type``, valor de
    ``@ref-type`` e correspondência de ``@rid`` com um ``@id``.
    """
    yield validate_xref_has_rid(xref, rules)
    yield validate_xref_has_ref_type(xref, rules)
    response = validate_xref_ref_type_is_allowed(xref, rules)
    if response:
        yield response
    yield from validate_xref_rid_matches_element_id(xref, targets_by_id, rules)


def validate_element_is_cited_by_xref(node, cited, error_level):
    """O elemento ``node`` deve ser citado por algum ``<xref>`` do documento."""
    node_id = node.get("id")
    ref_type = REF_TYPE.get(node.tag, node.tag)
    xref = cited.get(node_id)
    label = node.find("label")
    return result(
        node,
        title=f"<{node.tag}> is linked to <xref>",
        item=node.tag,
        sub_item="@id",
        validation_type="match",
        is_valid=xref is not None,
        error_level=error_level,
        expected=f'<xref ref-type="{ref_type}" rid="{node_id}">',
        obtained=node_id if xref is not None else None,
        related=[xref],
        problem=N_('{element} is not cited in the text: no <xref> has rid="{id}"'),
        advice=N_('Mark the mentions of {element} in the text with <xref ref-type="{ref_type}" rid="{id}">. Example: <xref ref-type="{ref_type}" rid="{id}">{label}</xref>'),
        params={
            "id": node_id,
            "ref_type": ref_type,
            "label": node_text(label) or "1",
        },
    )


class ArticleXrefValidation:
    """Valida os ``<xref>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xml_tree, params=None):
        self.xml_tree = xml_tree
        self.params = {**DEFAULT_RULES, **(params or {})}

    @staticmethod
    def get_default_params():
        return dict(DEFAULT_RULES)

    def validate(self):
        # cada <xref>: @rid, @ref-type e destino
        all_ids = ids(root_of(self.xml_tree).xpath(".//*[@id]"))
        for doc in documents(self.xml_tree):
            targets_by_id = {**all_ids, **ids(own(doc, ".//*[@id]"))}
            for xref in own(doc, ".//xref"):
                yield from validate_xref(xref, targets_by_id, self.params)
        yield from self.validate_bibr_presence()
        yield from self.validate_elements_are_cited_by_xref()

    def validate_bibr_presence(self):
        """
        Cada ``<article>`` e ``<sub-article>`` que não é tradução deve ter ao
        menos um ``<xref ref-type="bibr">``, contando os de suas traduções
        (critério SciELO Brasil). Os tipos de
        ``bibr_presence_exempt_article_types`` são dispensados. Um
        ``<sub-article>`` dentro de uma tradução traduz um ``<sub-article>``
        do original, que já é validado: não é validado à parte.
        """
        exempt_types = self.params["bibr_presence_exempt_article_types"]
        for doc in documents(self.xml_tree):
            if doc.tag == "response" or is_translation(doc) or in_translation(doc):
                continue
            if article_type(doc) in exempt_types:
                continue
            bibrs = [
                xref
                for xref in doc.xpath('.//xref[@ref-type="bibr"]')
                if bibr_owner(xref) is doc
            ]
            yield result(
                doc,
                title="xref @ref-type bibr",
                item="xref",
                sub_item='@ref-type="bibr"',
                validation_type="exist",
                is_valid=bool(bibrs),
                error_level=self.params["bibr_presence_error_level"],
                expected='at least one <xref ref-type="bibr">',
                obtained=f"{len(bibrs)} found",
                problem=N_('{element} has no <xref ref-type="bibr">: no bibliographic reference is cited in the text'),
                advice=N_('Mark each citation of a bibliographic reference in the text with <xref ref-type="bibr">. Example: (<xref ref-type="bibr" rid="B1">Silva, 2020</xref>). Documents of type {article_type} must cite at least one reference (SciELO Brasil criterion)'),
                params={"article_type": article_type(doc)},
            )

    def validate_elements_are_cited_by_xref(self):
        """
        Os elementos de ``elements_requires_xref_rid`` e os que têm os
        atributos de ``attrib_name_and_value_requires_xref`` devem ser
        citados por algum ``<xref>`` do próprio documento; para os de
        ``CITED_IN_TRANSLATIONS`` (``<ref>``), conta também a citação feita
        numa tradução do documento.
        """
        names = self.params["elements_requires_xref_rid"] or []
        attribs = self.params["attrib_name_and_value_requires_xref"] or []
        for doc in documents(self.xml_tree):
            cited = {}
            checked = set()
            for xpath, error_level in [
                *((f".//{name}[@id]", self.params["element_id_error_level"]) for name in names),
                *(
                    (
                        f'.//*[@{item["name"]}="{item["value"]}"][@id]',
                        self.params["attrib_name_and_value_requires_xref_error_level"],
                    )
                    for item in attribs
                ),
            ]:
                for node in own(doc, xpath):
                    if node in checked:
                        continue
                    checked.add(node)
                    shared = node.tag in CITED_IN_TRANSLATIONS
                    if shared not in cited:
                        cited[shared] = cited_ids(citing_xrefs(doc, shared))
                    yield validate_element_is_cited_by_xref(node, cited[shared], error_level)


def bibr_owner(xref):
    """
    Retorna o ``<article>`` ou ``<sub-article>`` (não tradução) a que a
    citação é contada: a de uma tradução conta para o documento traduzido.
    """
    for node in xref.iterancestors("article", "sub-article"):
        if not is_translation(node):
            return node
    return None


def in_translation(document):
    """Indica se o documento está dentro de uma tradução."""
    return any(is_translation(node) for node in document.iterancestors("sub-article"))
