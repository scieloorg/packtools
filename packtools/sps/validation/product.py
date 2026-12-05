"""
Validação de ``<product>`` (SPS 1.10).

``<product>`` identifica o livro resenhado em ``<article-meta>`` (artigo) ou
``<front-stub>`` (``<sub-article>``) e deve ter:

- ``@product-type`` com um dos valores permitidos (``product_type_list``);
- ``<source>`` com o título do livro;
- recomendados: ``<person-group person-group-type="author">``,
  ``<publisher-name>`` e ``<year>``.

O documento que tem ``<product>`` deve ser ``@article-type="book-review"``.

Referência: https://docs.google.com/document/d/1GTv4Inc2LS_AXY-ToHT3HmO66UT0VAHWJNOIqzBNSgA/edit?tab=t.0#heading=h.product
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    article_type,
    documents,
    is_translation,
    own,
    start_tag,
)

DEFAULT_RULES = {
    "product_type_presence_error_level": "CRITICAL",
    "product_type_value_error_level": "ERROR",
    "source_presence_error_level": "CRITICAL",
    "article_type_consistency_error_level": "ERROR",
    "author_presence_error_level": "WARNING",
    "publisher_name_presence_error_level": "WARNING",
    "year_presence_error_level": "WARNING",
    "product_type_list": ["book"],
}

AUTHOR = '<person-group person-group-type="author">'


def validate_product_type(product, rules):
    allowed = rules["product_type_list"]
    if not product.get("product-type"):
        return checks.required_attribute(
            product,
            "product-type",
            rules["product_type_presence_error_level"],
            example=f'<product product-type="{allowed[0]}">',
            title="@product-type attribute",
        )
    return checks.allowed_value(
        product,
        "product-type",
        allowed,
        rules["product_type_value_error_level"],
        title="@product-type value",
    )


def validate_children(product, rules):
    yield checks.required_element(
        product,
        "source[normalize-space()]",
        rules["source_presence_error_level"],
        example="<source>Book title</source>",
        title="source element",
    )
    yield checks.required_element(
        product,
        'person-group[@person-group-type="author"]',
        rules["author_presence_error_level"],
        example=(
            f"{AUTHOR}<name><surname>Silva</surname>"
            "<given-names>Maria</given-names></name></person-group>"
        ),
        title="author in product",
        expected=AUTHOR,
        params={"child": AUTHOR},
    )
    yield checks.required_element(
        product,
        "publisher-name[normalize-space()]",
        rules["publisher_name_presence_error_level"],
        example="<publisher-name>Publisher name</publisher-name>",
        title="publisher-name in product",
    )
    yield checks.required_element(
        product,
        "year[normalize-space()]",
        rules["year_presence_error_level"],
        example="<year>2024</year>",
        title="year in product",
    )


def validate_article_type(product, doc, rules):
    """O documento com ``<product>`` deve ser uma resenha (book-review)."""
    typed = doc.getparent() if is_translation(doc) else doc
    doc_type = article_type(doc)
    return result(
        product,
        title="article-type consistency",
        item="product",
        sub_item="@article-type",
        validation_type="value",
        is_valid=doc_type == "book-review",
        error_level=rules["article_type_consistency_error_level"],
        expected="book-review",
        obtained=doc_type,
        related=[typed],
        problem=N_("{element} identifies a reviewed book, but the document {document} is of type {article_type}, not book-review"),
        advice=N_('If the document is a book review, use article-type="book-review" in {document}. Otherwise, remove {element}'),
        params={"document": start_tag(typed), "article_type": doc_type},
    )


def validate_product(product, doc, rules):
    """Valida um ``<product>``."""
    yield validate_product_type(product, rules)
    yield from validate_children(product, rules)
    yield validate_article_type(product, doc, rules)


class ArticleProductValidation:
    """Valida os ``<product>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xmltree, rules=None):
        self.xmltree = xmltree
        self.rules = {**DEFAULT_RULES, **(rules or {})}

    def validate(self):
        for doc in documents(self.xmltree):
            for product in own(doc, "front/article-meta/product|front-stub/product"):
                yield from validate_product(product, doc, self.rules)
