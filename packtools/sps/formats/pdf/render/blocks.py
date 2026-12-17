"""Blocos -> DOCX: um handler por tipo e troca de colunas para elementos de largura total."""

import logging

from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt
from docx.text.paragraph import Paragraph
from packtools.sps.formats.pdf.config.page import SINGLE_COLUMN
from packtools.sps.formats.pdf.extract.runs import has_content
from packtools.sps.formats.pdf.render import accessibility, styles
from packtools.sps.formats.pdf.render.inline import add_runs
from packtools.sps.formats.pdf.render.table import add_caption, add_table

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
# Respiro entre o texto e uma tabela ou figura, antes e depois dela: sem ele,
# a legenda colava no parágrafo de cima e o texto seguinte na borda inferior
# da tabela (ou na última nota). 8.5pt = espaço antes do SCL Abstract Title e
# do SCL Paragraph Keywords, já usado no layout para separar blocos.
BLOCK_GAP = Pt(8.5)
# Tipos de bloco que recebem BLOCK_GAP antes e depois.
FRAMED = {"table", "figure"}


def render_blocks(state, blocks):
    """
    Escreve os blocos em ordem, abrindo/fechando seção de coluna única
    conforme block["layout"], e separa tabelas e figuras do que vem antes e
    depois (BLOCK_GAP).
    """
    body = state.doc.element.body
    previous = None
    for block in blocks:
        state.set_full_width(block.get("layout") == SINGLE_COLUMN)
        start = len(body)
        RENDERERS[block["type"]](state, block)
        if block["type"] in FRAMED or previous in FRAMED:
            _ensure_space_before(state, body, start, BLOCK_GAP)
        previous = block["type"]
    state.set_full_width(False)


def _ensure_space_before(state, body, start, space):
    """
    Garante ``space`` antes do 1º parágrafo escrito em body a partir da
    posição ``start``; mantém o espaço do estilo, se for maior.

    Sem parágrafo antes de uma tabela (tabela sem legenda é w:tbl), não há
    onde pôr o espaço e nada muda. A posição é contada nos filhos de body
    (e não em doc.paragraphs) para não percorrer o documento a cada bloco.
    """
    # o último filho de body é o w:sectPr da seção final; os novos ficam antes dele
    for element in body[max(start - 1, 0) :]:
        if element.tag == qn("w:tbl"):
            return
        if element.tag != qn("w:p") or _only_section_break(element):
            continue
        paragraph = Paragraph(element, state.doc._body)
        current = paragraph.paragraph_format.space_before
        if current is None and paragraph.style is not None:
            current = paragraph.style.paragraph_format.space_before
        if current is None or current < space:
            paragraph.paragraph_format.space_before = space
        return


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
    if role in HEADING_LEVELS:
        accessibility.set_outline_level(para, HEADING_LEVELS[role])
    if block.get("list_level"):
        accessibility.set_list_item(state.doc, para, block["list_level"])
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
    if block["caption_first"] and has_content(block["caption"]):
        add_caption(state, mark + block["caption"], block["caption_role"])
        mark = []
    picture = _picture(
        state, block["href"], block["width"], block["height"], block.get("description") or block["alt"]
    )
    if picture is not None:
        add_runs(picture, mark, state)
    else:
        add_runs(
            _paragraph(state, "body"),
            mark + [{"text": block["alt"] or block["href"] or "[Figure]"}],
            state,
        )
    if not block["caption_first"] and has_content(block["caption"]):
        add_caption(state, block["caption"], block["caption_role"])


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
