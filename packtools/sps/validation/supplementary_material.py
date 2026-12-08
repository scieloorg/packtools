"""
Validação de ``<supplementary-material>`` (SPS 1.10).

- ``@id`` e ``<label>`` obrigatórios;
- deve conter ``<media>`` ou ``<graphic>`` (o conteúdo deles é validado em
  ``media.py`` e ``graphic.py``);
- em ``<sec>``, a seção deve ter ``sec-type="supplementary-material"``;
- não pode estar em ``<app-group>`` nem ``<app>``;
- a seção de materiais suplementares deve ser a última de ``<body>`` ou
  estar em ``<back>``;
- ``<inline-supplementary-material>`` não é permitido.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import documents, own, root_of

DEFAULT_RULES = {
    "id_error_level": "CRITICAL",
    "visual_elem_error_level": "CRITICAL",
    "label_error_level": "CRITICAL",
    "sec_type_error_level": "CRITICAL",
    "app_group_error_level": "CRITICAL",
    "position_error_level": "CRITICAL",
    "inline_error_level": "CRITICAL",
    "parent_suppl_mat_expected": ["app-group", "app"],
}

SEC_TYPE = "supplementary-material"


def validate_supplementary_material_has_id(supp, rules):
    """``<supplementary-material>`` deve ter ``@id``."""
    yield checks.required_attribute(
        supp, "id", rules["id_error_level"], example='<supplementary-material id="suppl1">'
    )


def validate_supplementary_material_has_media_or_graphic(supp, rules):
    """``<supplementary-material>`` deve ter ``<media>`` ou ``<graphic>``."""
    yield checks.required_element(
        supp,
        "media|graphic",
        rules["visual_elem_error_level"],
        title="media or graphic",
        expected="<media> or <graphic>",
        problem=N_("{element} does not have <media> or <graphic> to indicate the file of the material"),
        advice=N_('Add <graphic xlink:href="image.jpg"/> (for images) or <media xlink:href="file.pdf"/> (for other files) inside {element}'),
    )


def validate_supplementary_material_has_label(supp, rules):
    """``<supplementary-material>`` deve ter ``<label>``."""
    yield checks.required_element(
        supp,
        "label",
        rules["label_error_level"],
        example="<label>Supplementary Material 1</label>",
        require_content=True,
    )


def validate_supplementary_material_sec_type_is_allowed(supp, rules):
    """
    A ``<sec>`` que contém ``<supplementary-material>`` deve ter
    ``sec-type="supplementary-material"``.
    """
    parent = supp.getparent()
    if parent.tag == "sec" and not parent.get("sec-type"):
        yield checks.required_attribute(
            parent,
            "sec-type",
            rules["sec_type_error_level"],
            example=f'<sec sec-type="{SEC_TYPE}">',
            related=[supp],
        )
    elif parent.tag == "sec":
        yield checks.allowed_value(
            parent,
            "sec-type",
            [SEC_TYPE],
            rules["sec_type_error_level"],
            related=[supp],
            problem=N_('{element} contains <supplementary-material>, but its sec-type is "{value}"'),
            advice=N_('Use sec-type="supplementary-material" in {element}'),
        )


def validate_supplementary_material_not_in_app_group(supp, rules):
    """``<supplementary-material>`` não pode estar em ``<app-group>`` nem ``<app>``."""
    for ancestor in supp.iterancestors(*rules["parent_suppl_mat_expected"]):
        yield result(
            supp,
            title="Prohibition of <supplementary-material> inside <app-group> and <app>",
            item="supplementary-material",
            sub_item=ancestor.tag,
            validation_type="forbidden",
            is_valid=False,
            error_level=rules["app_group_error_level"],
            expected=f"outside <{ancestor.tag}>",
            obtained=f"inside <{ancestor.tag}>",
            related=[ancestor],
            problem=N_("{element} is inside {container}, where it is not allowed"),
            advice=N_("Move {element} out of {container}, to a section with sec-type=\"supplementary-material\" at the end of <body> or in <back>"),
            params={"container": f"<{ancestor.tag}>"},
        )
        break


def _is_at_end_of_text(sec):
    """
    Retorna o pai de ``sec`` e se ``sec`` é a última seção de ``<body>`` ou
    está em ``<back>``.
    """
    parent = sec.getparent()
    in_back = any(ancestor.tag == "back" for ancestor in sec.iterancestors())
    last_in_body = parent.tag == "body" and parent.findall("sec")[-1] is sec
    return parent, in_back or last_in_body


class XmlSupplementaryMaterialValidation:
    """Valida os materiais suplementares do artigo e dos ``<sub-article>``."""

    def __init__(self, xml_tree, params=None):
        self.xml_tree = xml_tree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        for doc in documents(self.xml_tree):
            for supp in own(doc, ".//supplementary-material"):
                yield from validate_supplementary_material_has_id(supp, self.params)
                yield from validate_supplementary_material_has_media_or_graphic(supp, self.params)
                yield from validate_supplementary_material_has_label(supp, self.params)
                yield from validate_supplementary_material_sec_type_is_allowed(supp, self.params)
                yield from validate_supplementary_material_not_in_app_group(supp, self.params)
        yield from self.validate_position()
        yield from self.validate_prohibited_inline()

    def validate_prohibited_inline(self):
        """``<inline-supplementary-material>`` não é permitido."""
        for node in root_of(self.xml_tree).iter("inline-supplementary-material"):
            yield result(
                node,
                title="Prohibition of inline-supplementary-material",
                item="inline-supplementary-material",
                validation_type="forbidden",
                is_valid=False,
                error_level=self.params["inline_error_level"],
                expected="No <inline-supplementary-material>",
                obtained=node.tag,
                problem=N_("{element} is not allowed"),
                advice=N_('Remove {element}. Identify the material with <supplementary-material id="suppl1"> in a section with sec-type="supplementary-material" and cite it with <xref ref-type="supplementary-material" rid="suppl1">'),
            )

    def validate_position(self):
        """A seção de materiais suplementares deve ficar no fim do texto."""
        for doc in documents(self.xml_tree):
            for sec in own(doc, f'.//sec[@sec-type="{SEC_TYPE}"]'):
                parent, is_valid = _is_at_end_of_text(sec)
                yield result(
                    sec,
                    title="Position of supplementary materials",
                    item="supplementary-material",
                    validation_type="position",
                    is_valid=is_valid,
                    error_level=self.params["position_error_level"],
                    expected="last section of <body> or inside <back>",
                    obtained=f"<{parent.tag}>",
                    related=[parent],
                    problem=N_("{element} must be the last section of <body> or be inside <back>"),
                    advice=N_("Move {element} to the end of <body>, after the other sections, or into <back>"),
                )
