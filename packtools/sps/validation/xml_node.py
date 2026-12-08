"""
Navegação, localização e contexto dos nós da árvore XML usados pelas
validações.

As validações percorrem a árvore diretamente e informam, em cada resultado,
o nó com problema: o caminho (``xpath``), a linha (``line``) e a marca de
abertura (``xml``) desse nó, além do contexto do documento a que ele pertence
(``<article>``, ``<sub-article>`` ou ``<response>``).
"""

import weakref
from xml.sax.saxutils import escape

from lxml import etree

XML_NS = "http://www.w3.org/XML/1998/namespace"
XLINK_NS = "http://www.w3.org/1999/xlink"
MML_NS = "http://www.w3.org/1998/Math/MathML"
XML_LANG = f"{{{XML_NS}}}lang"
XLINK_HREF = f"{{{XLINK_NS}}}href"

NAMESPACES = {"xml": XML_NS, "xlink": XLINK_NS, "mml": MML_NS}

DOCUMENT_TAGS = ("article", "sub-article", "response")


# ---------------------------------------------------------------------------
# documentos: <article>, <sub-article> e <response>
# ---------------------------------------------------------------------------


def root_of(xmltree):
    """Retorna o elemento raiz, seja ``xmltree`` uma árvore ou um elemento."""
    return xmltree.xpath(".")[0]


def documents(xmltree):
    """
    Retorna o ``<article>`` e, em ordem de documento, cada ``<sub-article>`` e
    ``<response>``, inclusive os aninhados.
    """
    root = root_of(xmltree)
    yield root
    yield from root.iter("sub-article", "response")


def document_of(node):
    """
    Retorna o ``<article>``, ``<sub-article>`` ou ``<response>`` a que o nó
    pertence (o mais próximo, incluindo o próprio nó).
    """
    while node is not None:
        if node.tag in DOCUMENT_TAGS:
            return node
        node = node.getparent()
    return None


def own(document, xpath):
    """
    Retorna os nós de ``xpath`` (relativo ao documento) que pertencem ao
    próprio documento, e não a um ``<sub-article>`` ou ``<response>``
    aninhado nele.
    """
    return [
        node
        for node in document.xpath(xpath, namespaces=NAMESPACES)
        if node is not document and document_of(node.getparent()) is document
    ]


def metadata(document):
    """Retorna ``<article-meta>`` (artigo) ou ``<front-stub>`` (sub-article)."""
    if document.tag == "article":
        return document.find("front/article-meta")
    return document.find("front-stub")


def is_translation(document):
    return document.tag == "sub-article" and document.get("article-type") == "translation"


def translations(document):
    """Retorna os ``<sub-article article-type="translation">`` do documento."""
    return [
        node
        for node in document.findall("sub-article")
        if is_translation(node)
    ]


def article_type(document):
    """
    Retorna o tipo do documento. Para uma tradução, o tipo do documento
    traduzido.

    Uma tradução dentro de outra tradução (ex.: a tradução de um parecer
    dentro da tradução do artigo) traduz um ``<sub-article>`` do documento
    original: a n-ésima tradução dentro da tradução corresponde ao n-ésimo
    ``<sub-article>`` do original que não é tradução. Sem esse correspondente,
    o tipo é desconhecido (``None``).
    """
    if not is_translation(document):
        return document.get("article-type")
    parent = document.getparent()
    if parent is None or parent.tag not in DOCUMENT_TAGS:
        return None
    if not is_translation(parent):
        return article_type(parent)
    original = parent.getparent()
    if original is None:
        return None
    position = translations(parent).index(document)
    candidates = [
        node for node in original.findall("sub-article") if not is_translation(node)
    ]
    if position < len(candidates):
        return article_type(candidates[position])
    return None


def context(node):
    """
    Retorna o contexto do documento a que o nó pertence, com as chaves usadas
    nos resultados de validação.
    """
    document = document_of(node)
    if document is None:
        return {
            "parent": None,
            "parent_id": None,
            "parent_article_type": None,
            "parent_lang": None,
        }
    return {
        "parent": document.tag,
        "parent_id": document.get("id"),
        "parent_article_type": document.get("article-type"),
        "parent_lang": document.get(XML_LANG),
    }


# ---------------------------------------------------------------------------
# localização e representação
# ---------------------------------------------------------------------------

# XMLWithPre cujas linhas já foram ajustadas por with_file_lines
_WITH_FILE_LINES = weakref.WeakSet()

# maior número de linha que o lxml aceita gravar em um nó
_MAX_SOURCELINE = 65535


def with_file_lines(xml_with_pre):
    """
    Retorna ``xml_with_pre.xmltree`` com a linha de cada nó (``sourceline``)
    igual à linha do arquivo XML original.

    ``XMLWithPre`` lê o XML a partir de ``<article>``, separando a declaração
    ``<?xml ...?>`` e o ``<!DOCTYPE ...>`` (``xml_with_pre.xmlpre``). Por isso,
    na árvore lida, as linhas são contadas a partir de ``<article>``, e não
    do início do arquivo. Esta função soma às linhas de todos os nós as
    linhas ocupadas por ``xmlpre``. Só altera os números de linha; o conteúdo
    da árvore não muda. Pode ser chamada mais de uma vez com o mesmo
    ``xml_with_pre``: o ajuste é feito uma vez só.

    Use-a para obter a árvore a ser validada::

        xmltree = with_file_lines(xml_with_pre)
        results = xml_validator.get_validation_results(xmltree, params)

    Limitações: linhas em branco antes da declaração não são guardadas por
    ``XMLWithPre`` e não são contadas; nós após a linha 65535 ficam com a
    linha contada a partir de ``<article>`` (limite do lxml).
    """
    xmltree = xml_with_pre.xmltree
    if xml_with_pre in _WITH_FILE_LINES:
        return xmltree
    lines_before = (xml_with_pre.xmlpre or "").count("\n")
    if lines_before:
        for node in root_of(xmltree).iter():
            line = node.sourceline
            if line is not None and line + lines_before <= _MAX_SOURCELINE:
                node.sourceline = line + lines_before
    _WITH_FILE_LINES.add(xml_with_pre)
    return xmltree


def location(node):
    """
    Retorna o caminho, a linha e a marca de abertura do nó.

    >>> location(fig)
    {"xpath": "/article/body/sec[2]/fig", "line": 57, "xml": '<fig id="f3">'}
    """
    if node is None:
        return {"xpath": None, "line": None, "xml": None}
    return {
        "xpath": node.getroottree().getpath(node),
        "line": node.sourceline,
        "xml": start_tag(node),
    }


def qualified_name(node, name):
    """Retorna ``name`` (``tag`` ou ``{uri}local``) com o prefixo do XML."""
    if not isinstance(name, str) or not name.startswith("{"):
        return name
    uri, local = name[1:].split("}", 1)
    if uri == XML_NS:
        return f"xml:{local}"
    for prefix, ns in (node.nsmap or {}).items():
        if ns == uri and prefix:
            return f"{prefix}:{local}"
    return local


def attribute_name(name):
    """Converte ``xlink:href``/``xml:lang`` para a notação ``{uri}local``."""
    if ":" in name and not name.startswith("{"):
        prefix, local = name.split(":", 1)
        if prefix in NAMESPACES:
            return f"{{{NAMESPACES[prefix]}}}{local}"
    return name


def get_attribute(node, name):
    """Retorna o valor do atributo; aceita ``xlink:href`` e ``xml:lang``."""
    return node.get(attribute_name(name))


def start_tag(node):
    """Retorna a marca de abertura do nó, por exemplo ``<fig id="f1">``."""
    if node is None:
        return None
    attribs = "".join(
        f' {qualified_name(node, name)}="{escape(value, {chr(34): "&quot;"})}"'
        for name, value in node.attrib.items()
    )
    return f"<{qualified_name(node, node.tag)}{attribs}>"


def tag(node):
    """Retorna o nome do elemento entre ``<>``, por exemplo ``<fig>``."""
    return f"<{qualified_name(node, node.tag)}>"


def node_xml(node):
    """Retorna o XML do nó, sem o texto que o segue."""
    if node is None:
        return None
    return etree.tostring(node, encoding="utf-8", with_tail=False).decode("utf-8")


def node_text(node):
    """Retorna o texto do nó (inclusive dos filhos), sem espaços extras."""
    if node is None:
        return None
    return " ".join("".join(node.itertext()).split()) or None
