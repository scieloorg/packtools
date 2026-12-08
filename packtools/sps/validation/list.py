"""
Validação de ``<list>`` (SPS 1.10).

- ``@list-type`` obrigatório, com um dos valores aceitos;
- pelo menos ``min_list_items`` ``<list-item>``;
- ``<list-item>`` sem ``<label>``: o marcador (número, letra, símbolo) é
  gerado a partir de ``@list-type``;
- ``<list-item>`` com conteúdo.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import documents, node_text, own, start_tag

DEFAULT_RULES = {
    "list_type_presence_error_level": "CRITICAL",
    "list_type_value_error_level": "ERROR",
    "min_list_items_error_level": "ERROR",
    "label_in_list_item_error_level": "WARNING",
    "empty_list_item_error_level": "WARNING",
    "allowed_list_types": [
        "order",
        "bullet",
        "alpha-lower",
        "alpha-upper",
        "roman-lower",
        "roman-upper",
        "simple",
    ],
    "min_list_items": 2,
}


def validate_list_has_list_type(lst, rules):
    """``<list>`` tem ``@list-type``."""
    allowed = rules["allowed_list_types"]
    return checks.required_attribute(
        lst,
        "list-type",
        rules["list_type_presence_error_level"],
        example=f'<list list-type="{allowed[0]}">',
        title="@list-type presence",
        item="list",
        advice=N_("Add the attribute {attribute} to {element} with one of the values: {allowed}. Example: {example}"),
        params={"allowed": ", ".join(allowed)},
    )


def validate_list_type_is_allowed(lst, rules):
    """``@list-type`` tem um dos valores aceitos."""
    return checks.allowed_value(
        lst,
        "list-type",
        rules["allowed_list_types"],
        rules["list_type_value_error_level"],
        title="@list-type value",
        item="list",
    )


def validate_list_has_min_items(lst, items, rules):
    """``<list>`` tem pelo menos ``min_list_items`` ``<list-item>``."""
    min_items = rules["min_list_items"]
    return result(
        lst,
        title="minimum list items",
        item="list",
        sub_item="list-item",
        validation_type="exist",
        is_valid=len(items) >= min_items,
        error_level=rules["min_list_items_error_level"],
        expected=f"at least {min_items} <list-item>",
        obtained=f"{len(items)} <list-item>",
        related=items,
        problem=N_("{element} has {count} <list-item>, but a list must have at least {min_items}"),
        advice=N_("Put each item of the list in its own <list-item>, inside {element}. If the content is not a list, remove <list> and keep the content in a paragraph (<p>)"),
        params={"count": len(items), "min_items": min_items},
    )


def validate_list_item_has_no_label(lst, items, rules):
    """
    ``<list-item>`` sem ``<label>``. O resultado aponta o primeiro ``<label>``;
    os demais vão em ``related``.
    """
    labels = [label for item in items for label in item.findall("label")]
    return result(
        labels[0] if labels else lst,
        title="no label in list-item",
        item="list",
        sub_item="label",
        validation_type="exist",
        is_valid=not labels,
        error_level=rules["label_in_list_item_error_level"],
        expected="no <label> in <list-item>",
        obtained=f"{len(labels)} <label>",
        related=labels[1:],
        problem=N_("{element} is not used in <list-item>: the numbers, letters or bullets of the list are generated from @list-type"),
        advice=N_("Remove {element} from each <list-item> and indicate the type of marker in @list-type of {container} ({allowed})"),
        params={
            "container": start_tag(lst),
            "allowed": ", ".join(rules["allowed_list_types"]),
        },
    )


def validate_list_item_has_content(lst, items, rules):
    """
    ``<list-item>`` com conteúdo. O resultado aponta o primeiro
    ``<list-item>`` vazio; os demais vão em ``related``.
    """
    empty = [item for item in items if not node_text(item)]
    return result(
        empty[0] if empty else lst,
        title="list-item has content",
        item="list",
        sub_item="list-item",
        validation_type="exist",
        is_valid=not empty,
        error_level=rules["empty_list_item_error_level"],
        expected="<list-item> with content",
        obtained=f"{len(empty)} empty <list-item>",
        related=empty[1:],
        problem=N_("{element} is empty"),
        advice=N_("Write the content of the item in <p>, inside {element}, or remove the empty {element}"),
    )


def validate_list(lst, rules):
    """
    Valida um ``<list>``: ``@list-type`` presente e aceito, número mínimo de
    ``<list-item>``, ``<list-item>`` sem ``<label>`` e com conteúdo.
    """
    items = lst.findall("list-item")
    if lst.get("list-type"):
        yield validate_list_type_is_allowed(lst, rules)
    else:
        yield validate_list_has_list_type(lst, rules)
    yield validate_list_has_min_items(lst, items, rules)
    yield validate_list_item_has_no_label(lst, items, rules)
    yield validate_list_item_has_content(lst, items, rules)


class ArticleListValidation:
    """Valida os ``<list>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xml_tree, rules=None):
        self.xml_tree = xml_tree
        self.rules = {**DEFAULT_RULES, **(rules or {})}

    def validate(self):
        for doc in documents(self.xml_tree):
            for lst in own(doc, ".//list"):
                yield from validate_list(lst, self.rules)
