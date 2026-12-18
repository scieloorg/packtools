"""
Bloco 'table' (um por <table>) -> legenda, tabela DOCX e notas de rodapé da tabela.

Não decide medidas: a largura da tabela e a de cada coluna chegam prontas
em ``block["width"]`` e ``block["column_widths"]`` (EMU), anotadas por
``layout.placement.place``. Aqui só se escreve o XML que as aplica.
"""

from docx.enum.table import (
    WD_CELL_VERTICAL_ALIGNMENT,
    WD_ROW_HEIGHT_RULE,
    WD_TABLE_ALIGNMENT,
)
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from packtools.sps.formats.pdf.config.page import SINGLE_COLUMN
from packtools.sps.formats.pdf.extract.runs import has_content
from packtools.sps.formats.pdf.extract.table import holes
from packtools.sps.formats.pdf.render import accessibility, customize
from packtools.sps.formats.pdf.render import styles
from packtools.sps.formats.pdf.render.inline import add_runs

# Herdado do old_pdf: tabelas em 7pt (células e notas), para caber na coluna.
# É o padrão: com a customização, vale sizes.table_cell_ratio × corpo (cell_size).
CELL_FONT_SIZE = 7
FOOT_FONT_SIZE = 7
FOOT_FIRST_SPACE = Pt(6)
# Entre a legenda e o objeto (tabela ou figura): mediana de 6pt medida em 748
# PDFs publicados de 315 periódicos SciELO; antes a legenda da tabela colava nela.
# Padrão de spacing.caption_gap_pt (ver caption_gap).
CAPTION_GAP = Pt(6)
FOOT_SPACE = Pt(2)
# Réguas: de cima e de baixo mais grossas que a do cabeçalho e as internas (1/8 pt)
OUTER_RULE = 8
INNER_RULE = 4


def caption_gap(state):
    """Espaço entre a legenda e a tabela ou figura (spacing.caption_gap_pt)."""
    return Pt(state.custom["spacing"]["caption_gap_pt"])


def cell_size(state):
    """Fonte (pt) das células e notas: sizes.table_cell_ratio × corpo (padrão 7pt)."""
    return customize.scaled(
        customize.body_size(state.doc, state.custom),
        state.custom["sizes"]["table_cell_ratio"],
    )


def add_caption(state, runs, role, below=False):
    """
    Legenda justificada (a de figura pode ser centralizada:
    figures.caption_align); a de tabela tem entrelinha simples e, acima
    dela, fica presa à tabela (below=True: legenda abaixo do objeto, que
    não se prende ao que vem depois).
    """
    paragraph = state.doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if role == "figure_caption" and state.custom["figures"]["caption_align"] == "center":
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if role == "table_caption":
        # Herdado do old_pdf: SCL Table Heading não define entrelinha; sem isso a
        # legenda longa fica espaçada como o texto do corpo.
        paragraph.paragraph_format.line_spacing = 1.0
    if styles.apply(paragraph, state.doc, role) is not None and role == "table_caption" and not below:
        # a legenda não fica sozinha no fim da página, separada da tabela
        paragraph.paragraph_format.keep_with_next = True
    if role == "table_caption" and not below:
        paragraph.paragraph_format.space_after = caption_gap(state)
    # só o rótulo (já marcado bold na extração) fica em negrito
    add_runs(
        paragraph,
        [dict(r, bold=r.get("bold", False)) if "text" in r else r for r in runs],
        state,
    )
    return paragraph


def add_table(state, block):
    """
    Tabela: legenda acima (só no 1º painel), a tabela DOCX (largura e
    colunas conforme anotadas por layout.placement.place) e as notas abaixo
    (só no último painel), em itálico 7pt. Um <table-wrap> com várias <table> chega como
    blocos consecutivos, um por painel (ver extract.table_wrap).
    """
    # alvo de <xref ref-type="table">: a marca vai na legenda ou, sem ela, na 1ª célula
    mark = [{"bookmark": block["anchor"]}] if block.get("anchor") else []
    above = state.custom["tables"]["caption_position"] == "above"
    caption = mark + block["caption"] if has_content(block["caption"]) else []
    if caption and above:
        add_caption(state, caption, "table_caption")
    elif mark and block["cells"] and not caption:
        first = block["cells"][0]
        first["runs"] = mark + first["runs"]
    single = block["layout"] == SINGLE_COLUMN
    if block["ncols"]:
        # Flutua só quando interrompe o corpo em colunas; em seção de coluna única
        # (anexos) fica no fluxo, podendo quebrar entre páginas. Fica no render
        # (e não no layout) porque depende do estado da seção em construção.
        # No pé/topo da página (block["float"]), quem posiciona é o quadro
        # (render.floats), e a tabela não flutua sozinha.
        _add_grid(
            state,
            block,
            single,
            floating=single and state.multi_column and not state.locked and not block.get("float"),
        )
    if caption and not above:
        # legenda abaixo: depois da tabela e antes das notas (num <table-wrap>
        # com várias <table>, depois do 1º painel, que é o que tem a legenda)
        paragraph = add_caption(state, caption, "table_caption", below=True)
        paragraph.paragraph_format.space_before = caption_gap(state)
    for i, runs in enumerate(block["foot"]):
        paragraph = state.doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        # Herdado do old_pdf: notas em itálico 7pt, separadas da tabela por 6pt.
        # Entre notas, 2pt; sem space_after e entrelinha explícitos, valiam os do
        # estilo Normal (10pt depois, 1,15), e as notas ficavam muito afastadas
        # entre si. O espaço depois da última é o de render.blocks (BLOCK_GAP).
        fmt = paragraph.paragraph_format
        fmt.space_before = FOOT_FIRST_SPACE if i == 0 else FOOT_SPACE
        fmt.space_after = Pt(0)
        fmt.line_spacing = 1.0
        add_runs(
            paragraph,
            [dict(r, italic=True) if "text" in r else r for r in runs],
            state,
            size=cell_size(state),
        )


def _add_grid(state, grid, single, floating):
    """
    Uma grade (bloco table: nrows, ncols, cells, width, column_widths) ->
    tabela DOCX: largura fixa, células mescladas pelos spans,
    conteúdo 7pt (cabeçalho em negrito), estilo 'Table Grid' com bordas
    superior/inferior; floating=True a torna flutuante na largura toda.
    """
    table = state.doc.add_table(rows=max(1, grid["nrows"]), cols=grid["ncols"])
    table.autofit = False
    tbl_pr = table._element.tblPr
    # w:tblW em twips (dxa): 635 EMU por twip
    _replace(tbl_pr, "w:tblW", **{"w:w": str(int(grid["width"] / 635)), "w:type": "dxa"})
    _replace(tbl_pr, "w:tblCellSpacing", **{"w:w": "0", "w:type": "dxa"})
    _set_cell_margins(tbl_pr, "w:tblCellMar")
    _replace(tbl_pr, "w:tblLayout", **{"w:type": "fixed"})
    _remove(tbl_pr, "w:tblInd")
    _remove(tbl_pr, "w:jc")
    if not single:
        _replace(tbl_pr, "w:jc", **{"w:val": "center"})

    widths = grid["column_widths"]
    for column, column_width_ in zip(table.columns, widths):
        column.width = column_width_
    # O LibreOffice usa a largura de cada célula (w:tcW), não só a da coluna.
    # Ajustada antes das mesclagens: o merge do python-docx soma as larguras.
    for row in table.rows:
        for docx_cell, column_width_ in zip(row.cells, widths):
            docx_cell.width = column_width_

    for cell in grid["cells"]:
        if cell["rowspan"] > 1 or cell["colspan"] > 1:
            last = table.cell(
                cell["row"] + cell["rowspan"] - 1,
                min(cell["col"] + cell["colspan"], grid["ncols"]) - 1,
            )
            table.cell(cell["row"], cell["col"]).merge(last)
    for cell in grid["cells"]:
        width = sum(widths[cell["col"] : cell["col"] + cell["colspan"]])
        _fill_cell(state, table.cell(cell["row"], cell["col"]), cell, width)
    # Posição sem célula no XML (#1380): fica vazia, mas com a formatação das
    # demais; com o estilo Normal (11pt, 10pt depois) triplicava a altura da linha.
    for row, col in holes(grid):
        docx_cell = table.cell(row, col)
        _format_cell(docx_cell, col)
        # sem runs, a altura da linha vem da marca de parágrafo: também em 7pt
        _set_mark_size(docx_cell.paragraphs[0], cell_size(state))

    _set_row_heights(table, grid)
    accessibility.mark_header_rows(table, accessibility.header_row_count(grid))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    if styles.get(state.doc, "Table Grid") is not None:
        table.style = "Table Grid"
    # Herdado do old_pdf: linhas horizontais em cima e embaixo da tabela.
    # Customização: cor das réguas, grade completa, sem régua no cabeçalho e
    # fundo das células do cabeçalho.
    tables = state.custom["tables"]
    color = state.custom["colors"]["rules"]
    _set_outer_borders(tbl_pr, color, grid_lines=tables["rules"] == "grid")
    if tables["header_rule"]:
        _set_header_rule(table, grid, color)
    fill = state.custom["colors"]["table_header_fill"]
    if fill:
        _fill_header(table, grid, fill)
    if floating:
        _float_full_width(table)


def _fill_cell(state, docx_cell, cell, width):
    """Escreve o conteúdo da célula em 7pt (cabeçalho em negrito), com a formatação de _format_cell; imagem limitada à largura (EMU) da célula."""
    paragraph = docx_cell.paragraphs[0]
    add_runs(
        paragraph,
        cell["runs"],
        state,
        size=cell_size(state),
        bold=True if cell["header"] else None,
        image_width=width,
    )
    _format_cell(docx_cell, cell["col"])


def _format_cell(docx_cell, col):
    """Formata o parágrafo e a célula: 1ª coluna à esquerda e demais centradas, sem espaçamento nem margens."""
    paragraph = docx_cell.paragraphs[0]
    paragraph.alignment = (
        WD_ALIGN_PARAGRAPH.CENTER if col >= 1 else WD_ALIGN_PARAGRAPH.LEFT
    )
    fmt = paragraph.paragraph_format
    fmt.space_before = fmt.space_after = Pt(0)
    fmt.line_spacing = 1.0
    fmt.keep_together = True
    fmt.keep_with_next = fmt.page_break_before = fmt.widow_control = False
    _set_cell_margins(docx_cell._element.get_or_add_tcPr(), "w:tcMar")


def _set_mark_size(paragraph, size):
    """Tamanho (pt) da marca de parágrafo (w:pPr/w:rPr/w:sz)."""
    p_pr = paragraph._p.get_or_add_pPr()
    r_pr = p_pr.find(qn("w:rPr"))
    if r_pr is None:
        r_pr = OxmlElement("w:rPr")
        p_pr.append(r_pr)
    _replace(r_pr, "w:sz", **{"w:val": str(round(size * 2))})


def _set_row_heights(table, grid):
    """
    Altura mínima livre; linha só coberta por mesclagem vertical, sem conteúdo
    próprio, fica com 1pt. Linha só com "-"/"—" é dado e continua visível
    (o old_pdf também a reduzia a 1pt).
    """
    starts = {c["row"] for c in grid["cells"] if has_content(c["runs"])}
    covered = {c["row"] + i for c in grid["cells"] for i in range(1, c["rowspan"])}
    for index, row in enumerate(table.rows):
        row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        row.height = Pt(0)
        for docx_cell in row.cells:
            docx_cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
        if index in covered and index not in starts:
            row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
            row.height = Pt(1)


def _float_full_width(table):
    """Tabela flutuante (sem sobreposição), centrada entre as margens, linhas sem quebra entre páginas."""
    tbl_pr = table._element.tblPr
    _replace(tbl_pr, "w:tblOverlap", **{"w:val": "never"})
    _replace(
        tbl_pr,
        "w:tblpPr",
        **{
            "w:horzAnchor": "margin",
            "w:vertAnchor": "paragraph",
            "w:tblpXSpec": "center",
            "w:leftFromText": "0",
            "w:rightFromText": "0",
            "w:topFromText": "0",
            "w:bottomFromText": "0",
        },
    )
    for row in table.rows:
        tr_pr = row._tr.get_or_add_trPr()
        if tr_pr.find(qn("w:cantSplit")) is None:
            tr_pr.append(OxmlElement("w:cantSplit"))


def _set_outer_borders(tbl_pr, color="000000", size=OUTER_RULE, grid_lines=False):
    """
    Bordas superior e inferior da tabela (w:tblBorders); grid_lines=True
    acrescenta as laterais e as internas (grade completa), mais finas.
    """
    borders = _replace(tbl_pr, "w:tblBorders")
    sides = [("top", size), ("bottom", size)]
    if grid_lines:
        # ordem do schema (CT_TblBorders): top, left, bottom, right, insideH, insideV
        sides = [("top", size), ("left", INNER_RULE), ("bottom", size),
                 ("right", INNER_RULE), ("insideH", INNER_RULE), ("insideV", INNER_RULE)]
    for side, width in sides:
        borders.append(_border(f"w:{side}", color, width))


def _border(tag, color, size):
    border = OxmlElement(tag)
    for key, value in (
        ("w:val", "single"),
        ("w:sz", str(size)),
        ("w:color", color),
        ("w:space", "0"),
    ):
        border.set(qn(key), value)
    return border


def _header_rows(grid):
    """
    Índices das linhas de cabeçalho: as linhas iniciais formadas só por
    células de cabeçalho, como as marcadas para repetir (accessibility).
    Um <th> no corpo (cabeçalho de linha, linha de grupo) não estende o
    cabeçalho; uma tabela só de cabeçalhos fica sem cabeçalho.
    """
    return range(accessibility.header_row_count(grid))


def _fill_header(table, grid, color):
    """Fundo (w:shd) das células das linhas de cabeçalho."""
    for index in _header_rows(grid):
        for docx_cell in table.rows[index].cells:
            tc_pr = docx_cell._element.get_or_add_tcPr()
            _remove(tc_pr, "w:shd")
            shd = OxmlElement("w:shd")
            for key, value in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", color)):
                shd.set(qn(key), value)
            # ordem do schema (CT_TcPr): shd vem depois de tcBorders e antes destes
            tc_pr.insert_element_before(
                shd,
                "w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText", "w:vAlign",
                "w:hideMark", "w:headers", "w:cellIns", "w:cellDel", "w:cellMerge",
                "w:tcPrChange",
            )


def _set_header_rule(table, grid, color="000000", size=INNER_RULE):
    """
    Régua sob o cabeçalho (a última das linhas de cabeçalho), quando há
    linhas depois dele. Nos PDFs publicados, 86% das tabelas só com réguas
    horizontais têm, além das de cima e de baixo, a que separa o cabeçalho.
    """
    header = _header_rows(grid)
    if not header or header[-1] >= grid["nrows"] - 1:
        return
    for docx_cell in table.rows[header[-1]].cells:
        tc_pr = docx_cell._element.get_or_add_tcPr()
        borders = tc_pr.find(qn("w:tcBorders"))
        if borders is None:
            # ordem do schema (CT_TcPr): tcBorders vem antes destes
            borders = OxmlElement("w:tcBorders")
            tc_pr.insert_element_before(
                borders,
                "w:shd", "w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText",
                "w:vAlign", "w:hideMark", "w:headers", "w:cellIns", "w:cellDel",
                "w:cellMerge", "w:tcPrChange",
            )
        _remove(borders, "w:bottom")
        borders.append(_border("w:bottom", color, size))


def _set_cell_margins(parent, tag):
    """Margens zeradas em todos os lados (w:tblCellMar da tabela ou w:tcMar da célula)."""
    margins = _replace(parent, tag)
    for side in ("top", "left", "bottom", "right"):
        margin = OxmlElement(f"w:{side}")
        margin.set(qn("w:w"), "0")
        margin.set(qn("w:type"), "dxa")
        margins.append(margin)


def _remove(parent, tag):
    """Remove o filho tag de parent, se existir."""
    existing = parent.find(qn(tag))
    if existing is not None:
        parent.remove(existing)


def _replace(parent, tag, **attrs):
    """Substitui o filho tag de parent por um novo com os atributos dados; devolve o novo elemento."""
    _remove(parent, tag)
    element = OxmlElement(tag)
    for key, value in attrs.items():
        element.set(qn(key), value)
    parent.append(element)
    return element
