"""
Validação de ``<disp-formula>`` e ``<inline-formula>`` (SPS 1.10).

As duas seguem as mesmas regras, exceto onde indicado:

- ``@id`` obrigatório; em ``<disp-formula>``, começando por "e";
- ``<label>`` em ``<disp-formula>``;
- codificação em ``<mml:math>`` ou ``<tex-math>``; ``<mml:math>`` é
  recomendado para acessibilidade quando há só ``<tex-math>``;
- ``@id`` de ``<mml:math>`` obrigatório, começando por "m";
- duas ou mais representações da fórmula (``<mml:math>``, ``<tex-math>``,
  ``<graphic>``) devem estar em ``<alternatives>``.

O conteúdo de ``<alternatives>`` é validado em ``alternatives.py`` e o de
``<graphic>`` em ``graphic.py``.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    NAMESPACES,
    article_type,
    documents,
    own,
    root_of,
    start_tag,
    tag,
)

DEFAULT_RULES = {
    "absent_error_level": "WARNING",
    "id_error_level": "CRITICAL",
    "id_prefix_error_level": "ERROR",
    "label_error_level": "WARNING",
    "codification_error_level": "CRITICAL",
    "mml_math_id_error_level": "CRITICAL",
    "mml_math_id_prefix_error_level": "ERROR",
    "mathml_error_level": "WARNING",
    "alternatives_error_level": "CRITICAL",
    "article_types_requires": [],
}

REPRESENTATIONS = "mml:math|tex-math|graphic"


def _id_with_prefix(node, prefix, error_level, title="@id prefix"):
    return checks.valid_format(
        node,
        "id",
        lambda value: value.startswith(prefix),
        error_level,
        expected_format=f'"{prefix}" + number',
        title=title,
        problem=N_('In {element}, the id "{value}" does not start with "{prefix}"'),
        advice=N_('Change the id to start with "{prefix}", for example "{prefix}1". If an <xref> refers to this id, update its rid too'),
        params={"prefix": prefix},
    )


def validate_codification(formula, rules):
    """A fórmula deve estar codificada em ``<mml:math>`` ou ``<tex-math>``."""
    yield checks.required_element(
        formula,
        ".//mml:math|.//tex-math",
        rules["codification_error_level"],
        title="mml:math or tex-math",
        sub_item="mml:math or tex-math",
        expected="<mml:math> or <tex-math>",
        problem=N_("{element} does not have the formula coded in <mml:math> or <tex-math>"),
        advice=N_("Code the formula in MathML (<mml:math>) or LaTeX (<tex-math>) inside {element}. If there is also an image of the formula (<graphic>), put all of them inside <alternatives>"),
    )

    for math in formula.xpath(".//mml:math", namespaces=NAMESPACES):
        yield checks.required_attribute(
            math, "id", rules["mml_math_id_error_level"], example='<mml:math id="m1">',
            title="mml:math @id",
        )
        response = _id_with_prefix(
            math, "m", rules["mml_math_id_prefix_error_level"], title="mml:math @id prefix"
        )
        if response:
            yield response

    tex = formula.find(".//tex-math")
    if tex is not None:
        maths = formula.xpath(".//mml:math", namespaces=NAMESPACES)
        yield result(
            tex,
            title="MathML recommendation",
            item=formula.tag,
            sub_item="mml:math",
            validation_type="exist",
            is_valid=bool(maths),
            error_level=rules["mathml_error_level"],
            expected="<mml:math>",
            obtained=start_tag(maths[0]) if maths else None,
            related=[formula],
            problem=N_("{container} has the formula only in LaTeX ({element}), which screen readers cannot read"),
            advice=N_("For accessibility, add the formula also in MathML (<mml:math>), putting <tex-math> and <mml:math> inside <alternatives> in {container}"),
            params={"container": start_tag(formula)},
        )


def validate_alternatives(formula, rules):
    """Duas ou mais representações da fórmula devem estar em ``<alternatives>``."""
    loose = formula.xpath(REPRESENTATIONS, namespaces=NAMESPACES)
    if len(loose) > 1:
        yield result(
            loose[1],
            title="alternatives",
            item=formula.tag,
            sub_item="alternatives",
            validation_type="exist",
            is_valid=False,
            error_level=rules["alternatives_error_level"],
            expected="<alternatives>",
            obtained=", ".join(start_tag(node) for node in loose),
            related=[formula, *[node for node in loose if node is not loose[1]]],
            problem=N_("{container} has {count} versions of the same formula ({versions}) outside <alternatives>"),
            advice=N_("Put {versions} inside <alternatives>, in {container}"),
            params={
                "container": start_tag(formula),
                "count": len(loose),
                "versions": ", ".join(tag(node) for node in loose),
            },
        )


def validate_formula(formula, rules):
    """Valida um ``<disp-formula>`` ou ``<inline-formula>``."""
    example_id = "e1" if formula.tag == "disp-formula" else "if1"
    yield checks.required_attribute(
        formula, "id", rules["id_error_level"], example=f'<{formula.tag} id="{example_id}">'
    )
    if formula.tag == "disp-formula":
        response = _id_with_prefix(formula, "e", rules["id_prefix_error_level"])
        if response:
            yield response
        yield checks.required_element(
            formula, "label", rules["label_error_level"], example="<label>(1)</label>"
        )
    yield from validate_codification(formula, rules)
    yield from validate_alternatives(formula, rules)


class _ArticleFormulaValidation:
    tag = None

    def __init__(self, xml_tree, rules=None):
        self.xml_tree = xml_tree
        self.rules = {**DEFAULT_RULES, **(rules or {})}

    def validate(self):
        formulas = [
            node for doc in documents(self.xml_tree) for node in own(doc, f".//{self.tag}")
        ]
        for formula in formulas:
            yield from validate_formula(formula, self.rules)

        root = root_of(self.xml_tree)
        if not formulas and article_type(root) in self.rules["article_types_requires"]:
            yield checks.required_element(
                root,
                f".//{self.tag}",
                self.rules["absent_error_level"],
                title=self.tag,
                item=self.tag,
                problem=N_("{element} has no {child}, but documents of type {article_type} usually have formulas"),
                advice=N_("If the document has formulas, identify each one with {child}. If it has none, check whether article-type=\"{article_type}\" is correct"),
                params={"article_type": article_type(root)},
            )


class ArticleDispFormulaValidation(_ArticleFormulaValidation):
    """Valida os ``<disp-formula>`` do artigo e dos ``<sub-article>``."""

    tag = "disp-formula"


class ArticleInlineFormulaValidation(_ArticleFormulaValidation):
    """Valida os ``<inline-formula>`` do artigo e dos ``<sub-article>``."""

    tag = "inline-formula"
