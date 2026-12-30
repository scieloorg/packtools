"""
Diagramação de tabelas, figuras e fórmulas em bloco: em que largura cada
uma entra e com que medidas finais.

Duas decisões, nesta ordem:

1. **Layout**: se o elemento cabe numa coluna do corpo (DOUBLE_COLUMN) ou
   se ocupa a largura toda da página (SINGLE_COLUMN). ``table_layout`` e
   ``figure_layout``.
2. **Medidas**, já sabendo o layout: largura da tabela e de cada coluna
   dela (``column_widths``); largura e altura da figura
   (``layout.page.fit_image``).

``place`` aplica as duas e **só anota** os resultados nos blocos (em EMU).
O render apenas os aplica: não decide largura nenhuma e não troca de
layout por conta própria. A troca de seção (abrir/fechar a seção de
coluna única) continua no render, porque depende do estado do documento
em construção (``render.document.State``), não do bloco.

Uma terceira decisão, só no corpo e só com a customização (``custom``):

3. **Posição**: no pé (``"bottom"``) ou no topo (``"top"``) da página em
   que o elemento é citado, na largura toda, ou no fluxo (``None``).
   ``tables.placement`` e ``figures.placement``; um elemento mais alto que
   ``float_max_height_ratio`` da altura útil fica no fluxo (``float_height``
   estima a altura).

Contrato com o render (chaves que ``place`` acrescenta):

    tabela  {"layout", "width", "column_widths", "float"}
    figura  {"layout", "width", "height", "float"}   (height None = imagem ilegível)
    fórmula {"layout", "width"}                      (largura onde o render a centraliza)

"float": "top", "bottom" ou None (no fluxo). Nos painéis de um mesmo
<table-wrap>, o mesmo valor em todos.

Nenhuma função aqui usa python-docx: são testáveis só com dicts.
"""

from packtools.sps.formats.pdf.config.page import DOUBLE_COLUMN, SINGLE_COLUMN
from packtools.sps.formats.pdf.extract.runs import runs_text
from packtools.sps.formats.pdf.extract.table import max_cell_length
from packtools.sps.formats.pdf.layout.page import (
    EMU_PER_POINT,
    block_width,
    column_width,
    content_height,
    content_width,
    fit_image,
)

# Herdado do old_pdf: acima disso a tabela não cabe numa coluna
MAX_COLUMNS_IN_ONE_COLUMN = 4
# Herdado do old_pdf: uma única célula tão longa estoura a coluna mesmo com
# poucas colunas (o número de colunas sozinho não detecta esse caso)
MAX_CELL_LENGTH_IN_ONE_COLUMN = 400
# Herdado do old_pdf: figura mais larga que coluna * fator vai para a largura
# toda; o fator > 1 tolera imagem um pouco maior que a coluna (ela é reduzida)
FIGURE_WIDTH_FACTOR = 1.1

# Herdado do old_pdf (_calculate_column_widths): peso de cada coluna = maior
# texto estimado x 6pt, limitado a [50, 200]pt, para uma coluna curta (números)
# não ficar estreita demais nem uma coluna de texto longo engolir a tabela.
POINTS_PER_CHARACTER = 6
MIN_COLUMN_WEIGHT = 50
MAX_COLUMN_WEIGHT = 200
# Herdado do old_pdf: coluna sem conteúdo fica com a largura mínima
# (0.381cm, em EMU).
EMPTY_COLUMN_WIDTH = 137160


# -----------------
# 1. Layout: coluna do corpo ou largura toda
# -----------------


def table_layout(panels):
    """
    Largura toda se tiver colunas demais ou uma célula longa demais para uma coluna do corpo.

    panels: os blocos de tabela de um mesmo <table-wrap> (um por <table>),
    decididos juntos para os painéis não ficarem em larguras diferentes.
    """
    ncols = max((p["ncols"] for p in panels), default=0)
    longest = max((max_cell_length(p) for p in panels), default=0)
    if ncols > MAX_COLUMNS_IN_ONE_COLUMN or longest > MAX_CELL_LENGTH_IN_ONE_COLUMN:
        return SINGLE_COLUMN
    return DOUBLE_COLUMN


def figure_layout(block, page, assets, factor=FIGURE_WIDTH_FACTOR):
    """Pela largura natural da imagem (DPI do arquivo); imagem ilegível vai para a largura toda."""
    # Herdado do old_pdf: sem conseguir ler a imagem, a largura toda é a
    # escolha segura (nunca estoura a coluna).
    width = assets.natural_width(block["href"])
    if width is None or width >= factor * column_width(page):
        return SINGLE_COLUMN
    return DOUBLE_COLUMN


# -----------------
# 2. Medidas das tabelas
# -----------------


def _text_width(text):
    """
    Estima a largura de um texto em "caracteres médios".

    Parâmetros
    ----------
    text : str
        Texto de uma linha da célula.

    Retorna
    -------
    float
        Soma das larguras relativas: maiúscula 1.2, "i j l" 0.5, "m w M W"
        1.5, demais 1.0 (herdado do old_pdf, _estimate_text_width).
    """
    width = 0.0
    for char in " ".join(text.split()):
        if char in "mwMW":
            width += 1.5
        elif char in "ijl":
            width += 0.5
        elif char.isupper():
            width += 1.2
        else:
            width += 1.0
    return width


def _cell_measures(runs, image_width=None):
    """
    Mede o conteúdo de uma célula em "caracteres médios" (ver ``_text_width``).

    Parâmetros
    ----------
    runs : list of dict
        Runs da célula (ver extract.runs).
    image_width : callable, opcional
        href -> largura natural da imagem em EMU, ou None se ilegível
        (ver ``Assets.natural_width``).

    Retorna
    -------
    tuple of (float, float)
        ``(linha, palavra)``: a linha mais longa e a maior palavra. Fórmula
        e imagem contam como uma palavra que não quebra: a fórmula pelo
        texto do OMML, a imagem pela largura natural. Imagem sem largura
        conta pelo texto que o render escreve no lugar dela (alt ou href).
    """
    lines = [["", 0.0]]  # [texto, largura das fórmulas] de cada linha
    word = 0.0
    for run in runs:
        if run.get("break"):
            lines.append(["", 0.0])
        elif "omml" in run or "image" in run:
            width = _atom_width(run, image_width)
            lines[-1][1] += width
            word = max(word, width)
        elif "text" in run:
            lines[-1][0] += run["text"]
    line = max(_text_width(text) + atoms for text, atoms in lines)
    words = [_text_width(w) for text, _ in lines for w in text.split()]
    return line, max(words + [word])


def _atom_width(run, image_width):
    """Largura (caracteres médios) de uma fórmula ou imagem, que não quebra (ver ``_cell_measures``)."""
    if "omml" in run:
        return _text_width("".join(t.strip() for t in run["omml"].itertext()))
    natural = image_width(run["image"]) if image_width else None
    if natural is None:
        return _text_width(run.get("alt") or run["image"])
    return natural / EMU_PER_POINT / POINTS_PER_CHARACTER


def column_weights(grid, image_width=None):
    """
    Calcula o peso relativo de cada coluna pelo conteúdo que ela tem.

    Parâmetros
    ----------
    grid : dict
        Bloco de tabela (ver extract.table.grid e extract.table_wrap).
    image_width : callable, opcional
        href -> largura natural da imagem em EMU (ver ``_cell_measures``).

    Retorna
    -------
    tuple of (list, list)
        ``(weights, word_widths)``, um valor por coluna, em pt.
        weights: maior linha x 6pt, limitado a [MIN, MAX]_COLUMN_WEIGHT
        (cálculo herdado do old_pdf). word_widths: maior palavra x 6pt, o
        mínimo para a coluna não quebrar palavras, usado por
        ``column_widths`` quando a tabela não cabe com os pesos. None nas
        duas listas = coluna sem conteúdo, que fica com a largura mínima.

    Notas
    -----
    O texto de uma célula mesclada (ex. um cabeçalho "Brasil" sobre as
    colunas "n" e "%") é dividido entre as colunas que ela ocupa; no old_pdf
    ele alargava só a primeira. Para célula com quebra de linha, vale a
    linha mais longa. Fórmula e imagem contam (ver ``_cell_measures``): uma
    coluna só com fórmulas ou imagens não é vazia.
    """
    longest = [None] * grid["ncols"]
    longest_word = [None] * grid["ncols"]
    for cell in grid["cells"]:
        size, word = _cell_measures(cell["runs"], image_width)
        if not size:
            continue
        cols = range(cell["col"], min(cell["col"] + cell["colspan"], grid["ncols"]))
        # célula mesclada divide sua largura entre as colunas que ocupa
        for col in cols:
            longest[col] = max(longest[col] or 0, size / len(cols))
            longest_word[col] = max(longest_word[col] or 0, word / len(cols))
    weights = [
        (
            None
            if size is None
            else min(
                MAX_COLUMN_WEIGHT, max(MIN_COLUMN_WEIGHT, size * POINTS_PER_CHARACTER)
            )
        )
        for size in longest
    ]
    word_widths = [
        None if size is None else max(1, size) * POINTS_PER_CHARACTER
        for size in longest_word
    ]
    return weights, word_widths


def column_widths(weights, word_widths, width):
    """
    Converte os pesos das colunas em larguras (EMU) que somam a largura da tabela.

    Parâmetros
    ----------
    weights, word_widths : list
        Saída de ``column_weights`` (pt; None = coluna vazia).
    width : int
        Largura da tabela, em EMU (ver ``layout.page.block_width``).

    Retorna
    -------
    list of int
        Uma largura por coluna: coluna vazia com EMPTY_COLUMN_WIDTH e as
        demais proporcionais ao peso, repartindo o que sobra. Se todas as
        colunas forem vazias, ou as colunas vazias sozinhas já ocuparem a
        tabela, larguras iguais.

    Notas
    -----
    Quando os pesos (que têm mínimo de 50pt por coluna) somam mais que a
    largura disponível, eles igualariam colunas curtas e longas, e a coluna
    de rótulos quebraria palavras ("Tot/al"). Nesse caso a proporção passa
    a ser a da maior palavra de cada coluna (``word_widths``).
    """
    ncols = len(weights)
    if not ncols:
        return []
    filled = [w for w in weights if w is not None]
    remaining = int(width) - EMPTY_COLUMN_WIDTH * (ncols - len(filled))
    if not filled or remaining <= 0:
        return [int(width) // ncols] * ncols
    if word_widths and sum(filled) * EMU_PER_POINT > remaining:
        weights = word_widths
        filled = [w for w in weights if w is not None]
    total = sum(filled)
    return [
        EMPTY_COLUMN_WIDTH if w is None else int(remaining * w / total)
        for w in weights
    ]


# -----------------
# Aplicação nos blocos
# -----------------


def place(blocks, page, assets, overrides=None, force=None, custom=None):
    """
    Decide o layout e as medidas finais de tabelas, figuras e fórmulas em
    bloco e os anota nos blocos.

    Parâmetros
    ----------
    blocks : list of dict
        Blocos de uma parte do artigo (ver extract.flow); alterados no lugar.
    page : dict
        Atributos de página (ver config.page.load_page).
    assets : assets.Assets
        Para ler o tamanho natural das imagens.
    overrides : dict, opcional
        ``{id do table-wrap/fig: SINGLE_COLUMN | DOUBLE_COLUMN}``: força o
        layout de um elemento; valor inválido é ignorado (vale o calculado).
    force : str, opcional
        Um layout para todos os elementos (capa e anexos, que já são de
        coluna única).
    custom : dict, opcional
        Customização validada (config.customization.load). Só no corpo:
        ``tables``/``figures`` dão a largura (``width`` "full" = largura
        toda) e a posição (``placement``). Sem ela (capa, anexos), tudo
        fica no fluxo, na largura calculada.

    Retorna
    -------
    list of dict
        Os próprios ``blocks``, com as chaves do contrato descrito no
        docstring do módulo.

    Notas
    -----
    Os painéis de um mesmo <table-wrap> (bloco com panel 0 e os seguintes
    com panel > 0) recebem o mesmo layout, decidido com o painel 0; as
    larguras das colunas, porém, são de cada painel, pois cada <table> tem
    a sua grade.
    """
    overrides = overrides or {}
    measured = set()  # id() dos painéis já medidos junto com o seu painel 0
    for index, block in enumerate(blocks):
        if block["type"] == "formula":
            _measure_formula(block, force or DOUBLE_COLUMN, page)
            continue
        if block["type"] not in ("table", "figure") or id(block) in measured:
            continue
        group = _options(custom, block)
        layout = force or overrides.get(block.get("id"))
        chosen = layout in (SINGLE_COLUMN, DOUBLE_COLUMN)
        if not chosen:
            if group and group["width"] == "full":
                layout = SINGLE_COLUMN
            elif block["type"] == "table":
                layout = table_layout(_panels(blocks, index))
            else:
                layout = figure_layout(block, page, assets)
        if block["type"] == "table":
            panels = _panels(blocks, index)
            for panel in panels:
                _measure_table(panel, layout, page, assets)
                measured.add(id(panel))
            position = None if force else float_position(panels, page, custom)
            for panel in panels:
                panel["float"] = position
        else:
            _measure_figure(block, layout, page, assets)
            if block["height"] is None and layout == SINGLE_COLUMN and not chosen:
                # Imagem ilegível: no PDF sai só o nome do arquivo, que cabe
                # na coluna. Na largura toda, abriria à toa uma seção de 1
                # coluna (em página nova: render.document.State.set_full_width).
                _measure_figure(block, DOUBLE_COLUMN, page, assets)
            block["float"] = None if force else float_position([block], page, custom)
    if custom and not force:
        avoid_float_collisions(blocks, page, custom)
    return blocks


def _options(custom, block):
    """Grupo da customização do elemento (tables/figures), ou None sem customização."""
    if not custom:
        return None
    return custom["tables" if block["type"] == "table" else "figures"]


# -----------------
# 3. Posição: pé ou topo da página, ou no fluxo
# -----------------

# Estimativas de altura (pt), sem medir a fonte: largura média de um
# caractere em em e entrelinha em múltiplos da fonte. Erram para mais, de
# propósito: na dúvida, o elemento fica no fluxo.
CHAR_WIDTH_EM = 0.5
LINE_HEIGHT = 1.25
# Corpo quando a customização não diz (SCL Paragraph do layout.docx).
FALLBACK_BODY_PT = 8
CELL_PADDING_PT = 2


def float_position(blocks, page, custom):
    """
    Posição de uma tabela (todos os painéis) ou figura: o ``placement`` da
    customização ("top"/"bottom"), ou None (no fluxo) se for "inline", se
    não houver customização, se a altura não puder ser estimada ou se ela
    passar de ``float_max_height_ratio`` da altura útil.

    No pé ou no topo, o elemento ocupa um quadro na largura toda (o
    render centraliza nele a tabela ou a imagem): o texto em colunas
    continua acima ou abaixo dele.
    """
    group = _options(custom, blocks[0])
    if not group or group["placement"] == "inline":
        return None
    height = float_height(blocks, page, custom)
    limit = content_height(page) / EMU_PER_POINT * group["float_max_height_ratio"]
    if height is None or height > limit:
        return None
    return group["placement"]


OTHER_POSITION = {"bottom": "top", "top": "bottom"}
# Fração da capacidade de texto de uma página (colunas × altura útil) usada
# para dizer que dois elementos estão "na mesma página": menos que 1, porque
# os próprios quadros tomam espaço.
PAGE_TEXT_FACTOR = 0.8
# Fração da altura útil que os quadros de uma página podem ocupar juntos.
FLOATS_PAGE_SHARE = 0.75


def avoid_float_collisions(blocks, page, custom):
    """
    Evita quadros que não cabem juntos na mesma página.

    Sem saber a paginação (é o LibreOffice quem pagina), estima-se a altura
    do texto entre um elemento e o seguinte: se ela não enche uma página,
    os dois podem cair na mesma. Então:

    - dois quadros na mesma posição (dois no pé) se sobrepõem: o segundo
      vai para a outra posição (pé -> topo);
    - se as duas posições já estão tomadas, ou se as alturas somadas
      passam de FLOATS_PAGE_SHARE da altura útil, o LibreOffice leva o
      parágrafo âncora para a página seguinte e deixa o resto da página em
      branco. O segundo é adiado (``defer_float``): vai para depois do
      texto que, estimado, enche a página, e fica na página seguinte.

    O adiamento não passa de um título de seção, para não mudar a seção em
    que a tabela/figura está na árvore de tags (acessibilidade: a
    ordem de leitura e a estrutura acompanham a ordem do documento).
    """
    body = custom["sizes"]["body_pt"] or FALLBACK_BODY_PT
    column = column_width(page) / EMU_PER_POINT
    capacity = content_height(page) / EMU_PER_POINT * page["column_count"] * PAGE_TEXT_FACTOR
    share = content_height(page) / EMU_PER_POINT * FLOATS_PAGE_SHARE
    used, heights = set(), 0.0
    text = capacity  # antes do 1º elemento, nada ocupa a página
    index = 0
    while index < len(blocks):
        block = blocks[index]
        index += 1
        if block["type"] in ("paragraph", "heading"):
            text += _block_text_height(block, column, body)
            continue
        if block["type"] not in ("table", "figure") or block.get("panel"):
            continue
        if text >= capacity:
            used, heights, text = set(), 0.0, 0.0
        position = block.get("float")
        if position is None:
            continue
        group = _panels(blocks, index - 1) if block["type"] == "table" else [block]
        height = float_height(group, page, custom) or 0.0
        if position in used:
            position = OTHER_POSITION[position]
        if position in used or (used and heights + height > share):
            if defer_float(blocks, index - 1, len(group), capacity - text, column, body):
                # reprocessado na nova posição, já na página seguinte
                index -= 1
                continue
            position = None
        if position:
            used.add(position)
            heights += height
        for panel in group:
            panel["float"] = position


def defer_float(blocks, index, count, remaining, column, body):
    """
    Move os ``count`` blocos a partir de ``index`` (o quadro e seus
    painéis) para depois dos parágrafos que somam ``remaining`` de altura
    de texto (o resto estimado da página). Retorna False, sem mover nada,
    se antes disso houver um título, outro quadro ou o fim do texto.
    """
    group = blocks[index : index + count]
    position = index + count
    filled = 0.0
    while filled < remaining:
        if position >= len(blocks) or blocks[position]["type"] != "paragraph":
            return False
        filled += _block_text_height(blocks[position], column, body)
        position += 1
    del blocks[index : index + count]
    position -= count
    blocks[position:position] = group
    for panel in group:
        panel["deferred"] = True
    return True


def _block_text_height(block, column, body):
    """Altura estimada (pt) de um parágrafo ou título no corpo em colunas."""
    return _text_height(runs_text(block["runs"]), column, body)


def float_height(blocks, page, custom):
    """
    Altura estimada (pt) do elemento no quadro: legenda, objeto e notas.

    Tabela: cada linha tem a altura da célula com mais linhas de texto
    (texto ÷ largura da coluna). Figura: a altura anotada (None se a
    imagem não pôde ser lida, e então não há estimativa).
    """
    body = custom["sizes"]["body_pt"] or FALLBACK_BODY_PT
    small = body * custom["sizes"]["table_cell_ratio"]
    frame = content_width(page) / EMU_PER_POINT
    total = 0.0
    for block in blocks:
        total += _text_height(runs_text(block["caption"]), frame, body)
        if block["type"] == "figure":
            if block.get("height") is None:
                return None
            total += block["height"] / EMU_PER_POINT
            continue
        total += _rows_height(block, small)
        total += sum(_text_height(runs_text(runs), frame, small) for runs in block["foot"])
    return total


def _text_height(text, width_pt, size):
    """Altura (pt) de um texto corrido em width_pt, na fonte size (0 sem texto)."""
    if not text.strip():
        return 0.0
    per_line = max(1, int(width_pt / (size * CHAR_WIDTH_EM)))
    lines = -(-len(text) // per_line)
    return lines * size * LINE_HEIGHT


def _rows_height(block, size):
    """Soma das alturas estimadas das linhas da tabela (pt)."""
    widths = [w / EMU_PER_POINT for w in block["column_widths"]]
    rows = [size * LINE_HEIGHT + CELL_PADDING_PT] * max(1, block["nrows"])
    for cell in block["cells"]:
        if cell["rowspan"] > 1:
            continue
        width = sum(widths[cell["col"] : cell["col"] + cell["colspan"]]) or 1
        height = _text_height(runs_text(cell["runs"]), width, size) + CELL_PADDING_PT
        rows[cell["row"]] = max(rows[cell["row"]], height)
    return sum(rows)


def _measure_formula(block, layout, page):
    """
    Anota layout e largura (EMU) da fórmula em bloco: uma coluna do corpo,
    ou a largura útil na capa e nos anexos (``force``).
    """
    block["layout"] = layout
    block["width"] = block_width(page, layout)


def _measure_table(block, layout, page, assets):
    """Anota layout, largura da tabela e larguras das colunas (EMU) num painel."""
    block["layout"] = layout
    block["width"] = block_width(page, layout)
    image_width = assets.natural_width if assets else None
    block["column_widths"] = column_widths(
        *column_weights(block, image_width), block["width"]
    )


def _measure_figure(block, layout, page, assets):
    """
    Anota layout, largura e altura (EMU) da figura: o tamanho natural,
    reduzido para caber na largura do layout e na altura útil da página
    (ver layout.page.fit_image; height None = imagem ilegível).
    """
    block["layout"] = layout
    block["width"], block["height"] = fit_image(
        assets.natural_size(block["href"]),
        block_width(page, layout),
        content_height(page),
    )


def _panels(blocks, index):
    """O bloco de tabela em ``index`` (painel 0) e os painéis seguintes do mesmo <table-wrap>."""
    panels = [blocks[index]]
    for block in blocks[index + 1:]:
        if block["type"] != "table" or not block["panel"]:
            break
        panels.append(block)
    return panels
