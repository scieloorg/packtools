"""
Validação dos idiomas dos metadados: título, resumo e palavras-chave.

Os idiomas considerados são os dos metadados do artigo e das traduções
(``<sub-article article-type="translation">``): o ``@xml:lang`` de
``<article>``, de cada tradução, de ``<trans-title-group>``,
``<trans-abstract>``, ``<abstract>`` e ``<kwd-group>``. Atributos
``@xml:lang`` de outros elementos (licença, referências...) não contam.

Para cada idioma:

- o idioma de ``<article>`` e de cada tradução deve ter título
  (``<article-title>``). Não há correlação entre os idiomas dos títulos e
  os dos resumos: título em um idioma com resumos em outros, ou títulos em
  vários idiomas com resumo em um só, são válidos (#1670);
- resumo e palavras-chave andam juntos: resumo sem ``<kwd-group>`` ou
  ``<kwd-group>`` sem resumo no mesmo idioma é erro.
  ``<kwd-group>`` sem ``<kwd>`` (vazio ou só com ``<title>``) não conta como
  palavras-chave do idioma.
"""

from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    NAMESPACES,
    XML_LANG,
    documents,
    is_translation,
    metadata,
    root_of,
)

TITLE_XPATH = "title-group/article-title"
TRANS_TITLE_XPATH = "title-group/trans-title-group[@xml:lang]"
ABSTRACT_XPATH = "abstract[not(@abstract-type)]"
TRANS_ABSTRACT_XPATH = "trans-abstract[not(@abstract-type)][@xml:lang]"
# <kwd-group> sem <kwd> com texto (vazio ou só com <title>) não conta
KWD_GROUP_XPATH = "kwd-group[kwd[normalize-space()]]"


def _lang(node, default):
    return node.get(XML_LANG) or default


def metadata_by_lang(xmltree):
    """
    Retorna ``{idioma: {"document": [...], "title": [...], "abstract": [...],
    "kwd-group": [...]}}`` com os nós de cada idioma do artigo e das
    traduções.
    """
    root = root_of(xmltree)
    found = {}

    def add(lang, key, node):
        if lang:
            item = found.setdefault(
                lang, {"document": [], "title": [], "abstract": [], "kwd-group": []}
            )
            item[key].append(node)

    for doc in documents(xmltree):
        if doc is not root and not is_translation(doc):
            continue
        meta = metadata(doc)
        doc_lang = doc.get(XML_LANG)
        add(doc_lang, "document", doc)
        if meta is None:
            continue
        for node in meta.xpath(TITLE_XPATH):
            add(doc_lang, "title", node)
        for node in meta.xpath(TRANS_TITLE_XPATH, namespaces=NAMESPACES):
            add(node.get(XML_LANG), "title", node)
        for node in meta.xpath(ABSTRACT_XPATH):
            add(_lang(node, doc_lang), "abstract", node)
        for node in meta.xpath(TRANS_ABSTRACT_XPATH, namespaces=NAMESPACES):
            add(node.get(XML_LANG), "abstract", node)
        for node in meta.xpath(KWD_GROUP_XPATH):
            add(_lang(node, doc_lang), "kwd-group", node)
    return found


def validate_metadata_lang_has_title(lang, nodes, error_level="ERROR"):
    """
    O idioma de ``<article>``/``<sub-article>`` tem título.

    Idiomas que só aparecem em resumos ou palavras-chave não exigem título:
    não há correlação entre os idiomas dos títulos e os dos resumos.
    """
    if not nodes["document"] or nodes["title"]:
        return None
    others = nodes["abstract"] + nodes["kwd-group"]
    return result(
        nodes["document"][0],
        title="title in the language of the metadata",
        item="article-title",
        sub_item=lang,
        validation_type="match",
        is_valid=False,
        error_level=error_level,
        problem=N_('{element} is in the language "{lang}", but there is no title in "{lang}"'),
        advice=N_('Add the title in "{lang}". In <article> and in <sub-article> use <article-title>; for other languages, use <trans-title-group xml:lang="{lang}"><trans-title>...</trans-title></trans-title-group> in <title-group>'),
        params={"lang": lang},
        expected=f"title in {lang}",
        obtained=None,
        related=others,
    )


def validate_abstract_has_kwd_group_in_same_lang(lang, nodes, error_level="ERROR"):
    """Resumo tem ``<kwd-group>`` no mesmo idioma."""
    abstracts = nodes["abstract"]
    kwd_groups = nodes["kwd-group"]
    if not abstracts or kwd_groups:
        return None
    return result(
        abstracts[0],
        title="keywords in the language of the abstract",
        item="kwd-group",
        sub_item=lang,
        validation_type="match",
        is_valid=False,
        error_level=error_level,
        problem=N_('{element} is the abstract in "{lang}", but there are no keywords in "{lang}"'),
        advice=N_('Add the keywords in "{lang}" after the abstract. Example: <kwd-group xml:lang="{lang}"><title>Keywords</title><kwd>...</kwd></kwd-group>'),
        params={"lang": lang},
        expected=f"kwd-group in {lang}",
        obtained=None,
        related=abstracts[1:],
    )


def validate_kwd_group_has_abstract_in_same_lang(lang, nodes, error_level="ERROR"):
    """``<kwd-group>`` tem resumo no mesmo idioma."""
    abstracts = nodes["abstract"]
    kwd_groups = nodes["kwd-group"]
    if not kwd_groups or abstracts:
        return None
    return result(
        kwd_groups[0],
        title="abstract in the language of the keywords",
        item="abstract",
        sub_item=lang,
        validation_type="match",
        is_valid=False,
        error_level=error_level,
        problem=N_('{element} has keywords in "{lang}", but there is no abstract in "{lang}"'),
        advice=N_('Add the abstract in "{lang}" (<abstract> or <trans-abstract xml:lang="{lang}">) or, if the document has no abstract in "{lang}", remove these keywords'),
        params={"lang": lang},
        expected=f"abstract in {lang}",
        obtained=None,
        related=kwd_groups[1:],
    )


class MetadataLanguagesValidation:
    """Valida o título do idioma do documento e a correspondência de idiomas entre resumo e palavras-chave."""

    def __init__(self, xml_tree):
        self.xml_tree = xml_tree

    def validate(self, error_level="ERROR"):
        for lang, nodes in metadata_by_lang(self.xml_tree).items():
            for response in (
                validate_metadata_lang_has_title(lang, nodes, error_level),
                validate_abstract_has_kwd_group_in_same_lang(lang, nodes, error_level),
                validate_kwd_group_has_abstract_in_same_lang(lang, nodes, error_level),
            ):
                if response:
                    yield response
