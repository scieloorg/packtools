"""
Tabela ou figura no pé ou no topo da página (``block["float"]``, decidido em
``layout.placement.float_position``).

Como: todos os parágrafos do elemento (legenda, imagem, os de cada célula
da tabela e as notas) recebem o mesmo ``w:framePr``, na largura útil da
página, ancorado na margem e alinhado embaixo ou em cima. O LibreOffice
junta parágrafos vizinhos com o mesmo ``w:framePr`` num só quadro, com a
tabela dentro, e o texto em colunas continua acima e abaixo dele. O
quadro fica na página do parágrafo que o precede no fluxo (o que cita o
elemento, em geral).

Escolhido depois de testar no LibreOffice 24.8 (DOCX -> PDF com tags):

- ``w:framePr`` (este módulo): o PDF tem ``Div`` com ``P``/``Table``/``P``,
  na ordem de leitura do texto. Legenda, tabela e notas ficam juntas.
- tabela flutuante (``w:tblpPr``) no pé: a tabela vai, a legenda fica no texto.
- caixa de texto (``wps:txbx``) no pé: leva tudo junto, mas o PDF ganha
  uma marca ``Figure`` vazia, sem texto alternativo, o que reprova o
  PDF/UA (o atributo decorativo do DOCX não é lido pelo LibreOffice).

ACESSIBILIDADE: não trocar por caixa de texto nem por desenho ancorado
sem conferir as marcas do PDF (``Figure`` sem ``Alt`` reprova o PDF/UA).
O Word também lê ``w:framePr``, mas não junta a tabela ao quadro: a saída
é feita para o LibreOffice (ver convert.py).
"""

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from packtools.sps.formats.pdf.layout import page as page_layout

# ordem do schema (CT_PPrBase): w:framePr vem antes destes
_AFTER_FRAME = (
    "w:widowControl", "w:numPr", "w:suppressLineNumbers", "w:pBdr", "w:shd",
    "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap",
    "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN",
    "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
    "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
    "w:textDirection", "w:textAlignment", "w:textboxTightWrap",
    "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange",
)
_ALIGN = {"top": "top", "bottom": "bottom"}


def frame(state, elements, position, block_type):
    """
    Põe os parágrafos de ``elements`` (filhos de w:body escritos para um
    bloco, tabelas incluídas) num mesmo quadro no pé ("bottom") ou no topo
    ("top") da página.

    O espaço entre o quadro e o texto é o maior entre o "antes" e o
    "depois" do tipo do bloco (spacing.before_/after_table_pt ou _figure_pt):
    o quadro tem um só espaço vertical, em cima e embaixo.
    """
    spacing = state.custom["spacing"]
    gap = max(spacing[f"before_{block_type}_pt"], spacing[f"after_{block_type}_pt"])
    attrs = {
        "w:w": str(int(page_layout.content_width(state.page) / page_layout.EMU_PER_TWIP)),
        "w:hSpace": "0",
        "w:vSpace": str(int(Pt(gap) / page_layout.EMU_PER_TWIP)),
        "w:wrap": "notBeside",
        "w:hAnchor": "margin",
        "w:vAnchor": "margin",
        "w:xAlign": "center",
        "w:yAlign": _ALIGN[position],
    }
    for element in elements:
        paragraphs = [element] if element.tag == qn("w:p") else element.iter(qn("w:p"))
        for p in paragraphs:
            p_pr = p.get_or_add_pPr()
            existing = p_pr.find(qn("w:framePr"))
            if existing is not None:
                p_pr.remove(existing)
            # Um w:pageBreakBefore, mesmo desligado (w:val="0", que as
            # células de tabela recebem em render.table._format_cell), faz o
            # LibreOffice abrir um quadro novo naquele parágrafo: cada célula
            # ia para um quadro (e uma página) própria. Sem efeito fora do
            # quadro, pode sair.
            page_break = p_pr.find(qn("w:pageBreakBefore"))
            if page_break is not None:
                p_pr.remove(page_break)
            frame_pr = OxmlElement("w:framePr")
            for key, value in attrs.items():
                frame_pr.set(qn(key), value)
            p_pr.insert_element_before(frame_pr, *_AFTER_FRAME)


def anchor_earlier(body, elements):
    """
    Move o quadro (elements, já com w:framePr) para antes do parágrafo de
    texto que o precede (em geral, o que cita a tabela ou figura).

    O LibreOffice prende o quadro ao parágrafo que vem logo depois dele e
    o põe na página desse parágrafo. Depois do parágrafo que o cita, a
    âncora fica muitas vezes no fim da coluna; sem espaço ali para o quadro
    no pé da página, ela vai para a página seguinte, e o resto da página
    fica vazio (a 2ª coluna inteira). Antes desse parágrafo, a âncora está
    mais acima e o quadro cabe na mesma página. A ordem de leitura do PDF
    passa a ter a tabela/figura antes do parágrafo que a cita, como num
    PDF publicado em que ela está no topo da página.

    Não passa de um título de seção (o quadro não vai para outra seção do
    texto) nem de uma quebra de seção.
    """
    first = elements[0]
    previous = first.getprevious()
    while previous is not None and previous.tag == qn("w:p"):
        if _is_section_break(previous) or _is_heading(previous):
            return
        if _has_text(previous):
            for element in elements:
                previous.addprevious(element)
            return
        previous = previous.getprevious()


def _is_section_break(p):
    return p.find(f"{qn('w:pPr')}/{qn('w:sectPr')}") is not None


def _is_heading(p):
    return p.find(f"{qn('w:pPr')}/{qn('w:outlineLvl')}") is not None


def _has_text(p):
    return any((t.text or "").strip() for t in p.iter(qn("w:t")))
