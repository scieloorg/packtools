"""
Validação do DOI (``<article-id pub-id-type="doi">``) do artigo e de cada
``<sub-article>``/``<response>``.

- presença: obrigatório no artigo e nas suas traduções (``<sub-article
  article-type="translation">``); os demais ``<sub-article>`` (parecer,
  resposta etc.) e ``<response>`` ficam no PDF do artigo e não têm DOI
  próprio (SPS 1.10), por isso o DOI deles só é validado se existir;
- formato (``10.XXXX/sufixo``);
- unicidade: cada documento tem o seu DOI;
- registro no Crossref (opcional: ver ``skip_doi_check`` e ``doi_api_get``).
"""

import re

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.utils import check_doi_is_registered
from packtools.sps.validation_guide.rendering import guide
from packtools.sps.validation.xml_node import (
    documents,
    is_translation,
    metadata,
    node_text,
)

DEFAULT_RULES = {
    # falta DOI no <article>
    "error_level": "ERROR",
    # falta DOI em <sub-article article-type="translation"> do artigo
    "translation_doi_presence_error_level": "WARNING",
    "format_error_level": "ERROR",
    "unique_error_level": "ERROR",
    # DOI repetido em <sub-article article-type="translation">
    "translation_doi_error_level": "ERROR",
    "registered_doi_error_level": "ERROR",
    "unchecked_registered_doi_error_level": "WARNING",
    # função que recebe os dados do documento (value, article_title,
    # authors...) e retorna {"valid": bool, "registered": {...}}; None usa
    # a consulta ao Crossref
    "doi_api_get": None,
    # sem doi_api_get, não consulta o Crossref
    "skip_doi_check": True,
}

DOI_XPATH = 'article-id[@pub-id-type="doi"]'
DOI_FORMAT = re.compile(r"^10\.\d{4,5}/[a-zA-Z0-9._\-;:()/]+$")
DOI_EXAMPLE = '<article-id pub-id-type="doi">10.1590/0103-5053.20140192</article-id>'


def doi_nodes(meta):
    return meta.findall(DOI_XPATH)


def requires_doi(document):
    """
    O documento precisa de DOI próprio: o ``<article>`` e as suas traduções.
    Parecer, resposta e outros ``<sub-article>`` (e as traduções deles) ficam
    no PDF do artigo e não recebem DOI (SPS 1.10, ``<sub-article>``).
    """
    if document.tag == "article":
        return True
    if is_translation(document):
        return requires_doi(document.getparent())
    return False


def validate_document_has_doi(document, meta, rules):
    """
    O artigo e as suas traduções têm DOI (não vazio).

    Nível quando falta o DOI:

    - ``<article>``: ``error_level``;
    - ``<sub-article article-type="translation">`` do artigo:
      ``translation_doi_presence_error_level`` (padrão ``WARNING``,
      configurável: ``ERROR``, ``CRITICAL`` etc.).

    Não confundir com ``translation_doi_error_level``, que é o nível do DOI
    repetido (unicidade) numa tradução, e não da falta dele.
    """
    if not requires_doi(document):
        return None
    if is_translation(document):
        error_level = rules["translation_doi_presence_error_level"]
        rule = ("article_doi", "translation_doi_presence")
    else:
        error_level = rules["error_level"]
        rule = ("article_doi", "doi_presence")
    nodes = [node for node in doi_nodes(meta) if node_text(node)]
    return result(
        nodes[0] if nodes else meta,
        title="DOI",
        item="article-id",
        sub_item='@pub-id-type="doi"',
        validation_type="exist",
        is_valid=bool(nodes),
        error_level=error_level,
        rule=rule,
        expected='<article-id pub-id-type="doi">',
        obtained=node_text(nodes[0]) if nodes else None,
        problem=N_('{element} does not have the DOI (<article-id pub-id-type="doi">)'),
        advice=N_("Add {example} inside {element}, with the DOI of the document"),
        params={"example": DOI_EXAMPLE},
    )


def validate_doi_format(node, rules):
    return checks.valid_format(
        node,
        None,
        lambda value: DOI_FORMAT.match(value.strip()),
        rules["format_error_level"],
        expected_format="10.XXXX/suffix (suffix with only letters, digits and - . _ ; : ( ) /)",
        example="10.1590/0103-5053.20140192",
        title="DOI format",
        rule=("article_doi", "format"),
    )


def validate_doi_is_unique(nodes, rules):
    """
    Cada documento tem o seu DOI. DOI repetido: ``unique_error_level``, ou
    ``translation_doi_error_level`` quando o nó está numa tradução.
    """
    for response in checks.unique(
        nodes,
        node_text,
        rules["unique_error_level"],
        label="DOI",
        title="unique DOI",
        rule=("article_doi", "unique"),
    ):
        if response["parent_article_type"] == "translation":
            response["response"] = rules["translation_doi_error_level"]
            if response["guide"]:
                response["guide"] = guide("article_doi", "translation_doi")
        yield response


# ---------------------------------------------------------------------------
# registro
# ---------------------------------------------------------------------------


def _authors(meta):
    names = []
    for name in meta.xpath('contrib-group/contrib[@contrib-type="author"]/name'):
        surname = node_text(name.find("surname"))
        given = node_text(name.find("given-names"))
        if surname and given:
            names.append(f"{surname}, {given}")
    return names


def document_data(document, meta, node, main_authors):
    """Dados do documento passados para a função que consulta o registro."""
    return {
        "value": node_text(node),
        "lang": document.get("{http://www.w3.org/XML/1998/namespace}lang"),
        "parent": document.tag,
        "parent_id": document.get("id"),
        "parent_article_type": document.get("article-type"),
        "article_title": node_text(meta.find("title-group/article-title")),
        "authors": _authors(meta) or main_authors,
    }


def validate_doi_is_registered(node, data, get_data, rules):
    """O DOI está registrado para este documento (título e autores)."""
    response = get_data(data) or {}
    registered = response.get("registered")
    params = {
        "doi": data["value"],
        "title": data["article_title"],
        "authors": "; ".join(data["authors"]),
    }
    if response.get("valid") or registered:
        registered = registered or {}
        params.update(
            registered_title=" / ".join(registered.get("all_titles") or []),
            registered_authors="; ".join(registered.get("authors") or []),
        )
        return result(
            node,
            title="registered DOI",
            item="article-id",
            sub_item='@pub-id-type="doi"',
            validation_type="registered",
            is_valid=bool(response.get("valid")),
            error_level=rules["registered_doi_error_level"],
            rule=("article_doi", "registered_doi"),
            expected=f"DOI registered for {data['article_title']}",
            obtained=data["value"],
            problem=N_('The DOI "{doi}" of {element} is registered for another document: "{registered_title}" ({registered_authors})'),
            advice=(
                N_('Check that "{doi}" is the DOI of "{title}" ({authors}). If it is, the DOI registration must be updated with the title and authors of the document')
                if data["article_title"]
                else N_('Check that "{doi}" is the DOI of this document. If it is, the DOI registration must be updated with the title and authors of the document')
            ),
            params=params,
        )
    return result(
        node,
        title="registered DOI",
        item="article-id",
        sub_item='@pub-id-type="doi"',
        validation_type="registered",
        is_valid=False,
        error_level=rules["unchecked_registered_doi_error_level"],
        rule=("article_doi", "unchecked_registered_doi"),
        expected=f"DOI registered for {data['article_title']}",
        obtained=data["value"],
        problem=N_('It was not possible to check whether the DOI "{doi}" of {element} is already registered for another document'),
        advice=(
            N_('Check at https://doi.org/{doi} that the DOI is not used by another work. The DOI of a new article may not be registered yet; if it is, it must belong to "{title}"')
            if data["article_title"]
            else N_("Check at https://doi.org/{doi} that the DOI is not used by another work. The DOI of a new article may not be registered yet; if it is, it must belong to this document")
        ),
        params=params,
    )


class ArticleDoiValidation:
    """
    Valida o DOI do artigo e de cada ``<sub-article>``/``<response>``.

    ``params``: regras (ver ``DEFAULT_RULES``). O registro só é consultado se
    houver ``doi_api_get`` ou se ``skip_doi_check`` for falso (consulta ao
    Crossref).
    """

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def _get_data(self):
        if self.params["doi_api_get"]:
            return self.params["doi_api_get"]
        if self.params["skip_doi_check"]:
            return None
        return check_doi_is_registered

    def validate(self):
        get_data = self._get_data()
        all_nodes = []
        main_authors = None
        for document in documents(self.xmltree):
            meta = metadata(document)
            if meta is None:
                continue
            if main_authors is None:
                main_authors = _authors(meta)
            response = validate_document_has_doi(document, meta, self.params)
            if response:
                yield response
            for node in doi_nodes(meta):
                if not node_text(node):
                    continue
                all_nodes.append(node)
                response = validate_doi_format(node, self.params)
                if response:
                    yield response
                if get_data:
                    data = document_data(document, meta, node, main_authors)
                    yield validate_doi_is_registered(node, data, get_data, self.params)
        yield from validate_doi_is_unique(all_nodes, self.params)
