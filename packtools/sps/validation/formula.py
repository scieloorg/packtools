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


def formula_nodes(xml_tree, tag):
    """Nós ``tag`` do artigo e de cada ``<sub-article>``, cada um uma só vez."""
    return [node for doc in documents(xml_tree) for node in own(doc, f".//{tag}")]


def validate_formula_has_id(formula, rules):
    """``<disp-formula>`` e ``<inline-formula>`` devem ter ``@id``."""
    example_id = "e1" if formula.tag == "disp-formula" else "if1"
    yield checks.required_attribute(
        formula, "id", rules["id_error_level"], example=f'<{formula.tag} id="{example_id}">'
    )


def validate_disp_formula_id_format(formula, rules):
    """O ``@id`` de ``<disp-formula>`` deve começar por "e"."""
    if formula.tag == "disp-formula":
        response = _id_with_prefix(formula, "e", rules["id_prefix_error_level"])
        if response:
            yield response


def validate_disp_formula_has_label(formula, rules):
    """``<disp-formula>`` deve ter ``<label>``."""
    if formula.tag == "disp-formula":
        yield checks.required_element(
            formula, "label", rules["label_error_level"], example="<label>(1)</label>"
        )


def validate_formula_has_mml_math_or_tex_math(formula, rules):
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


def validate_mml_math_has_id(math, rules):
    """``<mml:math>`` deve ter ``@id``."""
    yield checks.required_attribute(
        math, "id", rules["mml_math_id_error_level"], example='<mml:math id="m1">',
        title="mml:math @id",
    )


def validate_mml_math_id_format(math, rules):
    """O ``@id`` de ``<mml:math>`` deve começar por "m"."""
    response = _id_with_prefix(
        math, "m", rules["mml_math_id_prefix_error_level"], title="mml:math @id prefix"
    )
    if response:
        yield response


def validate_formula_has_mml_math_with_tex_math(formula, rules):
    """
    Fórmula em ``<tex-math>`` deve ter também ``<mml:math>``, legível por
    leitores de tela.
    """
    tex = formula.find(".//tex-math")
    if tex is None:
        return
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


def validate_formula_versions_are_inside_alternatives(formula, rules):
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


def validate_document_has_formula(xml_tree, formula_tag, rules):
    """
    Documentos dos tipos em ``rules["article_types_requires"]`` devem ter
    ``formula_tag`` (``disp-formula`` ou ``inline-formula``).
    """
    root = root_of(xml_tree)
    if article_type(root) in rules["article_types_requires"] and not formula_nodes(xml_tree, formula_tag):
        yield checks.required_element(
            root,
            f".//{formula_tag}",
            rules["absent_error_level"],
            title=formula_tag,
            item=formula_tag,
            problem=N_("{element} has no {child}, but documents of type {article_type} usually have formulas"),
            advice=N_("If the document has formulas, identify each one with {child}. If it has none, check whether article-type=\"{article_type}\" is correct"),
            params={"article_type": article_type(root)},
        )


class _ArticleFormulaValidation:
    tag = None

    def __init__(self, xml_tree, rules=None):
        self.xml_tree = xml_tree
        self.rules = {**DEFAULT_RULES, **(rules or {})}

    def validate(self):
        for formula in formula_nodes(self.xml_tree, self.tag):
            yield from validate_formula_has_id(formula, self.rules)
            yield from validate_disp_formula_id_format(formula, self.rules)
            yield from validate_disp_formula_has_label(formula, self.rules)
            yield from validate_formula_has_mml_math_or_tex_math(formula, self.rules)
            for math in formula.xpath(".//mml:math", namespaces=NAMESPACES):
                yield from validate_mml_math_has_id(math, self.rules)
                yield from validate_mml_math_id_format(math, self.rules)
            yield from validate_formula_has_mml_math_with_tex_math(formula, self.rules)
            yield from validate_formula_versions_are_inside_alternatives(formula, self.rules)
        yield from validate_document_has_formula(self.xml_tree, self.tag, self.rules)


class ArticleDispFormulaValidation(_ArticleFormulaValidation):
    """Valida os ``<disp-formula>`` do artigo e dos ``<sub-article>``."""

    tag = "disp-formula"


class ArticleInlineFormulaValidation(_ArticleFormulaValidation):
    """Valida os ``<inline-formula>`` do artigo e dos ``<sub-article>``."""

    tag = "inline-formula"
