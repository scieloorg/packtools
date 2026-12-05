"""
Validação de ``<alternatives>`` (SPS 1.10).

``<alternatives>`` reúne versões equivalentes do mesmo conteúdo. Para cada
``<alternatives>``, conforme o elemento que o contém
(``rules["parent_to_children"]``):

- só os filhos aceitos para aquele elemento;
- pelo menos dois filhos (com um só, ``<alternatives>`` não é necessário);
- em tabelas e fórmulas (``rules["coded_versions"]``):
  - a versão codificada (``<table>``, ``<mml:math>``, ``<tex-math>``) e a
    imagem (``<graphic>``);
  - ``<graphic>`` em formato SVG;
  - sem ``<alt-text>`` e ``<long-desc>`` no ``<graphic>``, pois a versão
    codificada já é acessível.

O conteúdo de cada filho é validado no módulo do elemento (``graphic.py``,
``tablewrap.py``, ``formula.py``...).
"""

import os

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    NAMESPACES,
    get_attribute,
    root_of,
    start_tag,
)

DEFAULT_RULES = {
    "children_error_level": "CRITICAL",
    "single_child_error_level": "ERROR",
    "both_versions_error_level": "ERROR",
    "svg_error_level": "CRITICAL",
    "graphic_accessibility_error_level": "CRITICAL",
    "parent_to_children": {
        "table-wrap": ["graphic", "table"],
        "disp-formula": ["graphic", "mml:math", "tex-math"],
        "inline-formula": ["graphic", "mml:math", "tex-math"],
        "fig": ["graphic", "media"],
    },
    "coded_versions": {
        "table-wrap": ["table"],
        "disp-formula": ["mml:math", "tex-math"],
        "inline-formula": ["mml:math", "tex-math"],
    },
}

_PREFIXES = {uri: prefix for prefix, uri in NAMESPACES.items()}


def name(node):
    """Nome do elemento com o prefixo padrão (``mml:math``, ``table``)."""
    if not node.tag.startswith("{"):
        return node.tag
    uri, local = node.tag[1:].split("}", 1)
    prefix = _PREFIXES.get(uri)
    return f"{prefix}:{local}" if prefix else local


def _tags(names):
    return ", ".join(f"<{item}>" for item in names)


def validate_children(alternatives, parent, allowed, rules):
    """Os filhos de ``<alternatives>`` devem ser os aceitos em ``parent``."""
    children = [child for child in alternatives if isinstance(child.tag, str)]
    not_allowed = [child for child in children if name(child) not in allowed]
    for child in not_allowed:
        yield result(
            child,
            title="Alternatives validation",
            item=parent.tag,
            sub_item="alternatives",
            validation_type="value in list",
            is_valid=False,
            error_level=rules["children_error_level"],
            expected=_tags(allowed),
            obtained=name(child),
            related=[alternatives],
            problem=N_("{element} is not allowed in <alternatives> of {container}"),
            advice=N_("In <alternatives> of {container}, use only {allowed}. Remove {element} or move it out of <alternatives>"),
            params={"container": f"<{parent.tag}>", "allowed": _tags(allowed)},
        )
    if not not_allowed:
        yield result(
            alternatives,
            title="Alternatives validation",
            item=parent.tag,
            sub_item="alternatives",
            validation_type="value in list",
            is_valid=True,
            error_level=rules["children_error_level"],
            expected=_tags(allowed),
            obtained=_tags(name(child) for child in children),
            problem="",
            advice="",
        )
    if len(children) == 1:
        yield result(
            alternatives,
            title="alternatives with one child",
            item=parent.tag,
            sub_item="alternatives",
            validation_type="exist",
            is_valid=False,
            error_level=rules["single_child_error_level"],
            expected="two or more versions",
            obtained=name(children[0]),
            related=children,
            problem=N_("{element} has only one version ({child}); <alternatives> is used only for two or more versions of the same content"),
            advice=N_("Remove <alternatives> and keep {child} directly in {container}, or add the other version of the content inside <alternatives>"),
            params={"child": f"<{name(children[0])}>", "container": f"<{parent.tag}>"},
        )


def validate_coded_and_image(alternatives, parent, coded, rules):
    """Tabelas e fórmulas: versão codificada e imagem SVG sem descrição."""
    names = [name(child) for child in alternatives if isinstance(child.tag, str)]
    missing = [
        label
        for label, present in (
            (_tags(coded), any(item in names for item in coded)),
            ("<graphic>", "graphic" in names),
        )
        if not present
    ]
    yield result(
        alternatives,
        title="Both versions in alternatives",
        item=parent.tag,
        sub_item="alternatives",
        validation_type="exist",
        is_valid=not missing,
        error_level=rules["both_versions_error_level"],
        expected=f"{_tags(coded)} and <graphic>",
        obtained=_tags(names),
        related=[parent],
        problem=N_("{element} of {container} does not have {missing}"),
        advice=N_("In <alternatives> of {container}, put the coded version ({coded}) and its image (<graphic>)"),
        params={
            "container": f"<{parent.tag}>",
            "missing": " / ".join(missing),
            "coded": " or ".join(_tags([item]) for item in coded),
        },
    )

    for graphic in alternatives.findall("graphic"):
        href = get_attribute(graphic, "xlink:href")
        if href:
            yield result(
                graphic,
                title="SVG format in alternatives",
                item=parent.tag,
                sub_item="alternatives/graphic",
                validation_type="format",
                is_valid=os.path.splitext(href)[1].lower() == ".svg",
                error_level=rules["svg_error_level"],
                expected=".svg",
                obtained=href,
                related=[alternatives],
                problem=N_('In <alternatives> of {container}, the image "{value}" of {element} is not in SVG format'),
                advice=N_("Convert the image to SVG and update the file name in {element}"),
                params={"container": f"<{parent.tag}>", "value": href},
            )
        for description in ("alt-text", "long-desc"):
            yield from checks.forbidden(
                graphic,
                description,
                rules["graphic_accessibility_error_level"],
                title=f"No {description} in alternatives",
                item=parent.tag,
                problem=N_("{element} is not needed in the image of <alternatives>, because the coded version is already accessible"),
                advice=N_("Remove {element} from {container}"),
            )


def validate_alternatives(alternatives, rules):
    """Valida um ``<alternatives>``."""
    parent = alternatives.getparent()
    allowed = rules["parent_to_children"].get(parent.tag)
    if allowed is None:
        return
    yield from validate_children(alternatives, parent, allowed, rules)
    coded = rules["coded_versions"].get(parent.tag)
    # com um só filho, a orientação é remover <alternatives>
    if coded and len([child for child in alternatives if isinstance(child.tag, str)]) > 1:
        yield from validate_coded_and_image(alternatives, parent, coded, rules)


class XMLAlternativesValidation:
    """Valida todos os ``<alternatives>`` do documento."""

    def __init__(self, xmltree, rules=None):
        self.xmltree = xmltree
        self.rules = {**DEFAULT_RULES, **(rules or {})}

    def validate(self):
        for alternatives in root_of(self.xmltree).iter("alternatives"):
            yield from validate_alternatives(alternatives, self.rules)
