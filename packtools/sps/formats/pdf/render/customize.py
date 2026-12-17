"""
Aplica aos estilos do documento a customização já validada
(``config.customization.load``): fontes, tamanhos, cor dos títulos e
espaço/recuo dos parágrafos do corpo. O que depende do bloco (espaços entre
blocos, tabelas, legendas, links) é lido de ``state.custom`` pelos handlers.

Sem customização, nada muda: os valores ``None`` mantêm o layout.docx.
"""

from docx.enum.style import WD_STYLE_TYPE
from docx.shared import Pt, RGBColor
from packtools.sps.formats.pdf.render import styles

# Tamanho do corpo quando o layout não define (SCL Paragraph do layout.docx).
DEFAULT_BODY_SIZE = 8.0
# Papéis dos títulos: recebem colors.primary.
HEADING_ROLES = ("heading2", "heading3", "article_title", "abstract_title", "article_category")
CAPTION_ROLES = ("table_caption", "figure_caption")
_TYPES = (WD_STYLE_TYPE.PARAGRAPH, WD_STYLE_TYPE.CHARACTER)


def body_size(doc, custom):
    """Tamanho (pt) do corpo: o customizado ou o do SCL Paragraph."""
    if custom["sizes"]["body_pt"] is not None:
        return custom["sizes"]["body_pt"]
    style = styles.get(doc, "body")
    if style is not None and style.font.size is not None:
        return style.font.size.pt
    return DEFAULT_BODY_SIZE


def scaled(size, ratio):
    """size × ratio arredondado a meio ponto (o OOXML guarda meios pontos)."""
    return round(size * ratio * 2) / 2


def apply_to_styles(doc, custom):
    """Fontes, tamanhos, cor dos títulos e parágrafo do corpo nos estilos de doc."""
    _fonts(doc, custom["fonts"])
    _sizes(doc, custom)
    primary = custom["colors"]["primary"]
    if primary:
        for role in HEADING_ROLES:
            style = styles.get(doc, role)
            if style is not None:
                style.font.color.rgb = RGBColor.from_string(primary)
    body = styles.get(doc, "body")
    if body is not None:
        spacing = custom["spacing"]
        body.paragraph_format.space_after = Pt(spacing["paragraph_pt"])
        if spacing["paragraph_indent_pt"] is not None:
            body.paragraph_format.first_line_indent = Pt(spacing["paragraph_indent_pt"])


def _fonts(doc, fonts):
    """
    O layout usa duas famílias: serifada no texto e sem serifa em títulos,
    afiliações, legendas, cabeçalho e rodapé. ``text`` troca a primeira e
    ``headings`` a segunda, em todo estilo que nomeia uma delas.
    """
    if not (fonts["text"] or fonts["headings"]):
        return
    for style in doc.styles:
        if style.type not in _TYPES or not style.font.name:
            continue
        if "Serif" in style.font.name and fonts["text"]:
            style.font.name = fonts["text"]
        elif "Sans" in style.font.name and fonts["headings"]:
            style.font.name = fonts["headings"]


def _sizes(doc, custom):
    """
    body_pt muda todos os tamanhos do layout na mesma proporção (o título
    do artigo continua maior que o de seção, que continua maior que o
    corpo); caption_ratio fixa o das legendas.
    """
    sizes = custom["sizes"]
    body = body_size(doc, custom)
    if sizes["body_pt"] is not None:
        current = styles.get(doc, "body")
        base = current.font.size.pt if current is not None and current.font.size else DEFAULT_BODY_SIZE
        factor = sizes["body_pt"] / base
        if factor != 1:
            for style in doc.styles:
                if style.type in _TYPES and style.font.size is not None:
                    style.font.size = Pt(scaled(style.font.size.pt, factor))
    if sizes["caption_ratio"] is not None:
        for role in CAPTION_ROLES:
            style = styles.get(doc, role)
            if style is not None:
                style.font.size = Pt(scaled(body, sizes["caption_ratio"]))

