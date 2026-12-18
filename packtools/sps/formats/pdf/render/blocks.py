"""Blocos -> DOCX: um handler por tipo e troca de colunas para elementos de largura total."""

import logging

from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt
from docx.text.paragraph import Paragraph
from packtools.sps.formats.pdf.config import customization
from packtools.sps.formats.pdf.config.page import SINGLE_COLUMN
from packtools.sps.formats.pdf.extract.runs import has_content
from packtools.sps.formats.pdf.render import accessibility, floats, styles
from packtools.sps.formats.pdf.render.inline import add_runs
from packtools.sps.formats.pdf.render.table import add_caption, add_table, caption_gap

logger = logging.getLogger(__name__)

LIST_INDENT = Cm(0.63)
# Nível de título (H1, H2...) dos parágrafos da capa que são títulos; os das
# seções vêm do nível do bloco heading (a seção de primeiro nível é 2).
HEADING_LEVELS = {"article_title": 1, "abstract_title": 2}
# Estilo usado quando o layout base não tem o do papel (ex. sem layout.docx).
ROLE_FALLBACKS = {"article_title": "Heading 1", "abstract_title": "Heading 2"}
# Herdado do old_pdf (#1322): SCL Paragraph Keywords não tem espaço depois, e
# o título de seção seguinte (sem espaço antes) ficava colado nas palavras-chave.
# 5.65pt = espaço depois do SCL Paragraph, mantendo o ritmo do texto.
KEYWORDS_SPACE_AFTER = Pt(5.65)
# Espaço mínimo entre dois blocos vizinhos (ver block_gap). Sem ele, os
# estilos SCL deixavam blocos colados: parágrafos do resumo (0pt), título de
# seção e o texto dele (0pt), legenda e o parágrafo de cima, texto e a borda
# inferior da tabela.
#
# Os ajustáveis (corpo, títulos de seção, tabelas e figuras) vêm de
# spacing na customização, cujos padrões e faixas estão em
# config.customization (padrões: estilos do layout.docx e medianas de 748
# PDFs publicados de 315 periódicos SciELO). Os demais são fixos, do layout.docx:
# 2.85pt = depois do SCL Paragraph Reference / SCL Author / SCL Affiliation;
COMPACT_GAP = Pt(2.85)
# 8.5pt = antes do SCL Abstract Title e do SCL Paragraph Keywords (aqui: antes
# do título de subseção).
BLOCK_GAP = Pt(8.5)
DEFAULT_SPACING = {
    key: rule.default for key, rule in customization.SPEC["spacing"].items()
}
# Padrões, como Length, para quem compara (testes)
BODY_GAP = Pt(DEFAULT_SPACING["paragraph_pt"])
SECTION_GAP = Pt(DEFAULT_SPACING["before_section_pt"])
FRAMED_BEFORE = Pt(DEFAULT_SPACING["before_table_pt"])
FRAMED_AFTER = {
    "table": Pt(DEFAULT_SPACING["after_table_pt"]),
    "figure": Pt(DEFAULT_SPACING["after_figure_pt"]),
}
FRAMED = set(FRAMED_AFTER)
# Papéis de texto denso (lista de referências, autores, afiliações, resumo,
# cabeçalho do artigo): COMPACT_GAP entre eles.
COMPACT_ROLES = {
    "reference",
    "author",
    "affiliation",
    "abstract",
    "article_category",
    "article_title",
}
# Categoria, título e autores: alinhados conforme first_page.title_align.
FRONT_TITLE_ROLES = {"article_category", "article_title", "author"}
# Títulos de resumo: ficam a COMPACT_GAP do resumo que introduzem.
TITLE_ROLES = {"abstract_title"}


def block_gap(previous, block, spacing=None):
    """
    Espaço mínimo entre o bloco anterior e ``block`` (None se não houver
    anterior): o título fica mais perto do texto que introduz do que do
    texto anterior, e tabelas e figuras ficam afastadas do texto.

    spacing: grupo "spacing" da customização validada (None = padrões).
    """
    if previous is None:
        return None
    spacing = spacing or DEFAULT_SPACING
    if block["type"] in FRAMED:
        return Pt(spacing[f"before_{block['type']}_pt"])
    # inclui título seguido de subtítulo
    if previous["type"] == "heading":
        return Pt(spacing["after_section_pt"])
    if previous.get("role") in TITLE_ROLES:
        return COMPACT_GAP
    if block["type"] == "heading":
        gap = Pt(spacing["before_section_pt"]) if block["level"] <= 2 else BLOCK_GAP
    elif block.get("role") in COMPACT_ROLES:
        gap = COMPACT_GAP
    else:
        gap = Pt(spacing["paragraph_pt"])
    if previous["type"] in FRAMED:
        gap = max(gap, Pt(spacing[f"after_{previous['type']}_pt"]))
    return gap


def render_blocks(state, blocks):
    """
    Escreve os blocos em ordem, abrindo/fechando seção de coluna única
    conforme block["layout"], e garante entre cada bloco e o anterior o
    espaço de block_gap. O anterior é guardado em state, para que o 1º
    bloco do corpo fique separado do último da capa.
    """
    body = state.doc.element.body
    for block in blocks:
        position = block.get("float")
        # no pé/topo, o quadro já tem a largura toda: não abre seção de 1 coluna
        state.set_full_width(block.get("layout") == SINGLE_COLUMN and not position)
        start = len(body)
        RENDERERS[block["type"]](state, block)
        if position:
            # o último filho de body é o w:sectPr; o bloco é o que veio antes dele
            elements = list(body[start - 1 : len(body) - 1])
            floats.frame(state, elements, position, block["type"])
            if not block.get("deferred"):
                # adiado (layout.placement.defer_float), já está na página certa
                floats.anchor_earlier(body, elements)
            # o texto seguinte continua o fluxo do bloco anterior ao quadro
            continue
        gap = block_gap(state.previous_block, block, state.custom["spacing"])
        if gap is not None:
            _ensure_space_before(state, body, start, gap)
        state.previous_block = block
    state.set_full_width(False)


def _ensure_space_before(state, body, start, space):
    """
    Garante ``space`` entre o 1º parágrafo escrito em body a partir da
    posição ``start`` e o parágrafo anterior a ele.

    O espaço entre dois parágrafos, no LibreOffice, é o maior entre o
    "depois" do de cima e o "antes" do de baixo (direto ou do estilo): só
    se aumenta o "antes", e só quando os dois somados assim não chegam a
    ``space``. Assim nada muda onde o estilo já dá espaço suficiente.

    Sem parágrafo no início do bloco (tabela sem legenda começa com w:tbl),
    não há onde pôr o espaço e nada muda. A posição é contada nos filhos de
    body (e não em doc.paragraphs) para não percorrer o documento a cada bloco.
    """
    # o último filho de body é o w:sectPr da seção final; os novos ficam antes dele
    first = max(start - 1, 0)
    for element in body[first:]:
        if element.tag == qn("w:tbl"):
            return
        if element.tag != qn("w:p") or _only_section_break(element):
            continue
        paragraph = Paragraph(element, state.doc._body)
        above = max(
            _effective(paragraph, "space_before"),
            _space_after_of_previous(state, body, first),
        )
        if above < space:
            paragraph.paragraph_format.space_before = space
        return


def _space_after_of_previous(state, body, index):
    """Espaço depois do último parágrafo antes de body[index] (0 se for tabela ou não houver)."""
    for element in reversed(body[:index]):
        if element.tag == qn("w:tbl"):
            return 0
        if element.tag == qn("w:p") and not _only_section_break(element):
            return _effective(Paragraph(element, state.doc._body), "space_after")
    return 0


def _effective(paragraph, attr):
    """space_before/space_after valendo no parágrafo: o direto ou o do estilo (e da base dele); 0 se nenhum."""
    value = getattr(paragraph.paragraph_format, attr)
    style = paragraph.style
    while value is None and style is not None:
        value = getattr(style.paragraph_format, attr)
        style = style.base_style
    return value or 0


def _only_section_break(element):
    """True para o parágrafo vazio que só carrega a quebra de seção (w:pPr/w:sectPr)."""
    return element.find(qn("w:r")) is None and element.find(f"{qn('w:pPr')}/{qn('w:sectPr')}") is not None


def _paragraph(state, role, fallback="body"):
    """Novo parágrafo com o estilo do papel (ou o de fallback, se o layout não tiver o primeiro)."""
    paragraph = state.doc.add_paragraph()
    styles.apply(paragraph, state.doc, role) or styles.apply(
        paragraph, state.doc, fallback
    )
    return paragraph


def heading(state, block):
    """Título de seção: nível 2 -> "SCL Section Title"; 3 ou mais -> "SCL Subsection Title"."""
    # Nível 4 ou mais também usa 'SCL Subsection Title' (o old_pdf usava
    # 'SCL Paragraph', e o título ficava igual a um parágrafo de texto).
    role = "heading2" if block["level"] <= 2 else "heading3"
    paragraph = _paragraph(state, role, f"Heading {min(block['level'], 9)}")
    accessibility.set_outline_level(paragraph, block["level"])
    # Os estilos SCL de título não definem "manter com o próximo": com o
    # espaço antes do título, ele podia ficar sozinho no fim da coluna.
    paragraph.paragraph_format.keep_with_next = True
    add_runs(paragraph, block["runs"], state)
    _set_language(paragraph, block)


def paragraph(state, block):
    """
    Parágrafo de texto (do corpo ou da capa): estilo do papel, estilo de
    caractere (block["char_role"], usado na capa), recuo de lista, entrelinha
    simples nas referências e espaço depois das palavras-chave.
    """
    role = block["role"]
    para = _paragraph(state, role, ROLE_FALLBACKS.get(role, "body"))
    if block.get("indent"):
        para.paragraph_format.left_indent = LIST_INDENT * block["indent"]
    if role == "reference":
        # SCL Paragraph Reference não define entrelinha: sem isso a referência longa fica espaçada como o corpo
        para.paragraph_format.line_spacing = 1.0
    elif role == "keywords":
        para.paragraph_format.space_after = KEYWORDS_SPACE_AFTER
    if role in FRONT_TITLE_ROLES and state.custom["first_page"]["title_align"] == "center":
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if role in HEADING_LEVELS:
        accessibility.set_outline_level(para, HEADING_LEVELS[role])
    if block.get("list_level"):
        accessibility.set_list_item(state.doc, para, block["list_level"])
    if role in TITLE_ROLES:
        # como em heading: o título não fica separado do texto que introduz
        para.paragraph_format.keep_with_next = True
    add_runs(para, block["runs"], state, char_role=block.get("char_role"))
    _set_language(para, block)


def _set_language(paragraph, block):
    """Idioma do bloco (ex. resumo em outro idioma), quando a extração o indica."""
    if block.get("lang"):
        accessibility.set_language(paragraph._p, block["lang"])


def formula(state, block):
    """
    Fórmula em bloco: parágrafo "SCL Formula" com o OMML numa tabulação
    centralizada no meio de block["width"] (anotada por
    layout.placement.place) e o rótulo, se houver, numa tabulação à
    direita na borda.
    """
    # Tabulações e não parágrafo centralizado com espaços antes do número
    # (#1392): com espaços, a posição do número depende da largura da
    # fórmula, e os números ficam desalinhados entre equações.
    paragraph = _paragraph(state, "formula")
    tab_stops = paragraph.paragraph_format.tab_stops
    tab_stops.add_tab_stop(Emu(block["width"] // 2), WD_TAB_ALIGNMENT.CENTER)
    runs = [{"text": "\t"}] + [run for run in block["runs"] if not run.get("label")]
    label = [run for run in block["runs"] if run.get("label")]
    if label:
        tab_stops.add_tab_stop(Emu(block["width"]), WD_TAB_ALIGNMENT.RIGHT)
        # o espaço antes do rótulo é o do texto corrido; aqui a tabulação o substitui
        runs += [{"text": "\t"}] + [run | {"text": run["text"].lstrip()} for run in label]
    add_runs(paragraph, runs, state)


def figure(state, block):
    """
    Figura: imagem no tamanho anotado por layout.placement.place
    (block["width"] e block["height"], em EMU) e legenda depois (ou antes,
    para tabela publicada como imagem). Sem imagem legível, imprime o texto
    alternativo.
    """
    # alvo de <xref ref-type="fig">: a marca vai no parágrafo da imagem
    mark = [{"bookmark": block["anchor"]}] if block.get("anchor") else []
    caption_first = caption_above(state, block)
    if caption_first and has_content(block["caption"]):
        caption = add_caption(state, mark + block["caption"], block["caption_role"])
        caption.paragraph_format.space_after = caption_gap(state)
        mark = []
    picture = _picture(
        state, block["href"], block["width"], block["height"], block.get("description") or block["alt"]
    )
    if picture is not None:
        add_runs(picture, mark, state)
        # sem isso valia o "depois" do Normal (10pt): legenda longe da imagem
        picture.paragraph_format.space_after = caption_gap(state)
    else:
        add_runs(
            _paragraph(state, "body"),
            mark + [{"text": block["alt"] or block["href"] or "[Figure]"}],
            state,
        )
    if not caption_first and has_content(block["caption"]):
        add_caption(state, block["caption"], block["caption_role"])


def caption_above(state, block):
    """
    Legenda acima da imagem? Tabela publicada como imagem (caption_role
    table_caption) segue tables.caption_position; figura, figures.caption_position.
    """
    group = "tables" if block["caption_role"] == "table_caption" else "figures"
    return state.custom[group]["caption_position"] == "above"


def _picture(state, href, width, height, alt=None):
    """
    Imagem centrada no tamanho dado (EMU), com o texto alternativo ``alt``;
    devolve o parágrafo, ou None sem imagem.

    O tamanho já vem decidido pelo layout (ver layout.page.fit_image):
    aqui não se reduz nem se amplia nada. height None (o layout não
    conseguiu ler a imagem) deixa o python-docx calcular a altura pela
    proporção que ele lê do arquivo.
    """
    path = state.assets.path(href)
    if not path:
        return None
    para = state.doc.add_paragraph()
    try:
        # Herdado do old_pdf: largura sempre explícita. Sem ela, o python-docx lê o
        # DPI por conta própria (72 quando falta o metadado) e a imagem sai em
        # tamanho diferente do calculado no layout.
        picture = para.add_run().add_picture(
            path, width=int(width), height=None if height is None else int(height)
        )
    except Exception as exc:
        logger.warning(
            "imagem %s não inserida no DOCX; renderiza o texto alternativo (%s: %s)",
            href,
            type(exc).__name__,
            exc,
        )
        para._p.getparent().remove(para._p)
        return None
    accessibility.set_alt_text(picture, alt)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # sem dist*, o LibreOffice aplica 0,32 cm à esquerda e descentraliza a figura
    for side in ("distT", "distB", "distL", "distR"):
        picture._inline.set(side, "0")
    return para


RENDERERS = {
    "heading": heading,
    "paragraph": paragraph,
    "formula": formula,
    "figure": figure,
    "table": add_table,
}
