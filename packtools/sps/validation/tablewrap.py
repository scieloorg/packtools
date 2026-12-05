"""
Validação de ``<table-wrap>`` (SPS 1.10).

- ``@id`` obrigatório;
- ``<label>`` ou ``<caption>`` com ``<title>``;
- ``<table>`` obrigatório;
- ``<table>`` e ``<graphic>`` da mesma tabela devem estar em ``<alternatives>``;
- estrutura de cada ``<table>``: ``<tr>`` dentro de ``<thead>``/``<tbody>``,
  ``<th>`` em ``<thead>``, ``<td>`` em ``<tbody>``, ``<tbody>`` presente.

O conteúdo de ``<alternatives>`` é validado em ``alternatives.py``, o de
``<graphic>`` em ``graphic.py`` e a acessibilidade em
``accessibility_data.py``.
"""

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import article_type, documents, own, root_of

DEFAULT_RULES = {
    "absent_error_level": "WARNING",
    "id_error_level": "CRITICAL",
    "label_or_caption_error_level": "CRITICAL",
    "table_error_level": "CRITICAL",
    "alternatives_error_level": "CRITICAL",
    "tr_in_table_error_level": "ERROR",
    "th_in_thead_error_level": "ERROR",
    "td_in_tbody_error_level": "ERROR",
    "tbody_error_level": "WARNING",
    "article_types_requires": [],
}

def _misplaced_cells(table, xpath, *, title, label, error_level, problem, advice):
    """
    Resultado sobre os nós de ``table`` encontrados por ``xpath`` (fora do
    lugar): aponta o primeiro; os demais vão em ``related``.
    """
    misplaced = table.xpath(xpath)
    return result(
        misplaced[0] if misplaced else table,
        title=title,
        item="table-wrap",
        sub_item=label,
        validation_type="exist",
        is_valid=not misplaced,
        error_level=error_level,
        expected=f"no {label}",
        obtained=f"{len(misplaced)} {label}",
        related=misplaced[1:],
        problem=problem,
        advice=advice,
    )


def table_wrap_nodes(xml_tree):
    """``<table-wrap>`` do artigo e de cada ``<sub-article>``, cada um uma só vez."""
    return [node for doc in documents(xml_tree) for node in own(doc, ".//table-wrap")]


def validate_table_wrap_has_id(table_wrap, rules):
    """``<table-wrap>`` deve ter ``@id``."""
    yield checks.required_attribute(
        table_wrap, "id", rules["id_error_level"], example='<table-wrap id="t1">'
    )


def validate_table_wrap_has_label_or_caption(table_wrap, rules):
    """``<table-wrap>`` deve ter ``<label>`` ou ``<caption>`` com ``<title>``."""
    yield checks.required_element(
        table_wrap,
        "label[normalize-space()]|caption/title",
        rules["label_or_caption_error_level"],
        title="label or caption",
        sub_item="label or caption",
        expected="<label> or <caption> with <title>",
        problem=N_("{element} does not have <label> nor <caption> with <title>"),
        advice=N_("Add the table number in <label> and/or the table title in <caption><title>, inside {element}. Example: <label>Table 1</label><caption><title>Title</title></caption>"),
    )


def validate_table_wrap_has_table(table_wrap, rules):
    """``<table-wrap>`` deve ter ``<table>``."""
    yield checks.required_element(
        table_wrap,
        ".//table",
        rules["table_error_level"],
        advice=N_("Add the table coded as <table> (with <thead> and <tbody>) inside {element}"),
    )


def validate_table_wrap_versions_are_inside_alternatives(table_wrap, rules):
    """``<table>`` e ``<graphic>`` da mesma tabela devem estar em ``<alternatives>``."""
    tables = table_wrap.findall("table")
    graphics = table_wrap.findall("graphic")
    if tables and graphics:
        yield result(
            graphics[0],
            title="alternatives",
            item="table-wrap",
            sub_item="alternatives",
            validation_type="exist",
            is_valid=False,
            error_level=rules["alternatives_error_level"],
            expected="<alternatives>",
            obtained=None,
            related=[table_wrap, *tables],
            problem=N_("{element} and <table> are both in {container}, but they are versions of the same table and must be inside <alternatives>"),
            advice=N_("Put <table> and {element} inside <alternatives>, in {container}"),
            params={"container": f"<{table_wrap.tag}>"},
        )


def validate_table_tr_is_inside_thead_or_tbody(table, rules):
    """``<tr>`` não pode estar diretamente em ``<table>``."""
    yield _misplaced_cells(
        table,
        "tr",
        title="table structure",
        label="<tr> directly in <table>",
        error_level=rules["tr_in_table_error_level"],
        problem=N_("{element} is directly inside <table>, outside <thead> and <tbody>"),
        advice=N_("Put the header rows (<tr> with <th>) inside <thead> and the other rows (<tr> with <td>) inside <tbody>"),
    )


def validate_table_th_is_inside_thead(table, rules):
    """``<th>`` só em ``<thead>``."""
    yield _misplaced_cells(
        table,
        ".//th[not(ancestor::thead)]",
        title="th in thead",
        label="<th> outside <thead>",
        error_level=rules["th_in_thead_error_level"],
        problem=N_("{element} is outside <thead>"),
        advice=N_("Use <th> only in the header rows, inside <thead>. In the other rows, replace <th> with <td>"),
    )


def validate_table_td_is_inside_tbody(table, rules):
    """``<td>`` só em ``<tbody>``."""
    yield _misplaced_cells(
        table,
        ".//td[not(ancestor::tbody)]",
        title="td in tbody",
        label="<td> outside <tbody>",
        error_level=rules["td_in_tbody_error_level"],
        problem=N_("{element} is outside <tbody>"),
        advice=N_("Use <td> only in the body rows, inside <tbody>. In the header rows, inside <thead>, replace <td> with <th>"),
    )


def validate_table_has_tbody(table, rules):
    """``<table>`` deve ter ``<tbody>``."""
    yield checks.required_element(
        table,
        "tbody",
        rules["tbody_error_level"],
        item="table-wrap",
        advice=N_("Put the body rows of the table (<tr> with <td>) inside <tbody>, in {element}"),
    )


def validate_document_has_table_wrap(xml_tree, rules):
    """
    Documentos dos tipos em ``rules["article_types_requires"]`` devem ter
    ``<table-wrap>``.
    """
    root = root_of(xml_tree)
    if article_type(root) in rules["article_types_requires"] and not table_wrap_nodes(xml_tree):
        yield checks.required_element(
            root,
            ".//table-wrap",
            rules["absent_error_level"],
            title="table-wrap presence",
            item="table-wrap",
            problem=N_("{element} has no <table-wrap>, but documents of type {article_type} usually have tables"),
            advice=N_("If the document has tables, identify each one with <table-wrap>. If it has none, check whether article-type=\"{article_type}\" is correct"),
            params={"article_type": article_type(root)},
        )


class ArticleTableWrapValidation:
    """Valida os ``<table-wrap>`` do artigo e dos ``<sub-article>``."""

    def __init__(self, xml_tree, rules=None):
        self.xml_tree = xml_tree
        self.rules = {**DEFAULT_RULES, **(rules or {})}

    def validate(self):
        for table_wrap in table_wrap_nodes(self.xml_tree):
            yield from validate_table_wrap_has_id(table_wrap, self.rules)
            yield from validate_table_wrap_has_label_or_caption(table_wrap, self.rules)
            yield from validate_table_wrap_has_table(table_wrap, self.rules)
            yield from validate_table_wrap_versions_are_inside_alternatives(table_wrap, self.rules)
            for table in table_wrap.iter("table"):
                yield from validate_table_tr_is_inside_thead_or_tbody(table, self.rules)
                yield from validate_table_th_is_inside_thead(table, self.rules)
                yield from validate_table_td_is_inside_tbody(table, self.rules)
                yield from validate_table_has_tbody(table, self.rules)
        yield from validate_document_has_table_wrap(self.xml_tree, self.rules)
