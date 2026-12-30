"""Monta o DOCX: seções (capa, corpo em colunas, anexos), estilos e numeração de páginas."""

import logging

from docx import Document
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from packtools.sps.formats.pdf.config import customization
from packtools.sps.formats.pdf.layout import page as page_layout
from packtools.sps.formats.pdf.render import accessibility, customize
from packtools.sps.formats.pdf.render import front as front_render
from packtools.sps.formats.pdf.render.blocks import render_blocks
from packtools.sps.formats.pdf.render.styles import copy_styles

logger = logging.getLogger(__name__)


class State:
    """Documento em construção e o que os handlers precisam saber sobre ele."""

    def __init__(self, doc, page, assets, custom=None):
        """
        doc: Document em construção; page: atributos de página; assets:
        resolvedor de imagens; custom: customização validada
        (config.customization.load; None = padrão).
        """
        self.doc = doc
        self.custom = custom or customization.load()
        self.page = page
        self.assets = assets
        self.multi_column = page["column_count"] > 1
        self.full_width = False
        # True na capa e nos anexos: seções já em coluna única, onde abrir
        # outra seção de coluna única para tabela/figura larga não faz sentido
        self.locked = False
        # nomes das marcas já inseridas (alvos de <xref>); a mesma marca não se repete
        self.bookmarks = set()
        # último bloco escrito por render_blocks (para o espaço até o seguinte)
        self.previous_block = None

    def body_section(self):
        """Segunda seção (corpo); criada com o tipo de início configurado."""
        # O tipo vem de default_layout.json (body_start_type) ou da
        # customização (page.body_start_type). Padrão "new_page": o corpo
        # começa na p. 2, como em 56% dos PDFs publicados do acervo (a 1ª
        # página fica só com cabeçalho, título, autores e resumos).
        # "continuous" (o padrão herdado do old_pdf, #1295/#1296) faz o corpo
        # começar na página 1, logo abaixo dos resumos.
        while len(self.doc.sections) < 2:
            self.doc.add_section(self.page["start_type"])
        return self.doc.sections[1]

    def set_full_width(self, full_width):
        """Abre/fecha uma seção de coluna única para tabela/figura largas (ver _full_width_break)."""
        # Herdado do old_pdf: no DOCX um elemento não pode ser mais largo que a
        # coluna; para uma tabela/figura ocupar a largura da página, abre-se uma
        # seção contínua de 1 coluna e, depois dela, volta-se às colunas do corpo.
        if self.locked or not self.multi_column or full_width == self.full_width:
            return
        section = self.doc.add_section(self._full_width_break())
        if full_width:
            set_columns(section, 1, 0)
        else:
            set_columns(section, self.page["column_count"], self.page["column_spacing"])
        self.full_width = full_width

    def _full_width_break(self):
        """
        Tipo da quebra das seções de 1 coluna (e da que volta às colunas).

        Contínua, se nenhuma tabela/figura vai para quadro no pé/topo da
        página (placement "inline" nas duas). Com quadros, página nova: um
        quadro (w:framePr) numa página que tem quebra de seção contínua faz
        o LibreOffice perder o quadro e o texto em volta, sem erro nem aviso
        (revisão do PR #1687: tabelas, figuras e parágrafos sumindo em 5 de
        312 artigos). Em página nova, quadros e quebras não dividem página.
        Custo: o espaço em branco antes e depois do elemento largo no fluxo
        (alto demais para o quadro ou forçado por table_layout_overrides).
        Não troque por CONTINUOUS sem refazer essa verificação.
        """
        if all(self.custom[group]["placement"] == "inline" for group in ("tables", "figures")):
            return WD_SECTION.CONTINUOUS
        return WD_SECTION.NEW_PAGE

    def add_inline_image(self, run, href, ceiling=None, alt=None):
        """
        Insere imagem inline no run (largura natural limitada à coluna); False
        se não houver arquivo ou se a inserção falhar (registrada em log).

        ``ceiling`` (EMU) troca o limite da coluna por outro, como a
        largura da célula de tabela; ``alt`` é o texto alternativo.

        Exceção à regra de que as medidas chegam prontas do layout: uma
        imagem inline é um run dentro de um parágrafo (ou de uma célula),
        não um bloco, e ``layout.placement.place`` só percorre blocos. A
        regra continua no layout (``layout.page.fit_width``); aqui ela só é
        chamada na hora de escrever.
        """
        path = self.assets.path(href)
        if not path:
            return False
        width = page_layout.fit_width(
            self.assets.natural_width(href),
            ceiling or page_layout.column_width(self.page),
        )
        try:
            accessibility.set_alt_text(run.add_picture(path, width=width), alt)
        except Exception as exc:
            logger.warning(
                "imagem %s não inserida no DOCX; renderiza o texto alternativo (%s: %s)",
                href,
                type(exc).__name__,
                exc,
            )
            return False
        return True


def new_document(base_layout=None):
    """Document vazio com os estilos do layout base (.docx), quando informado."""
    doc = Document()
    if base_layout:
        copy_styles(Document(base_layout), doc)
    return doc


def render(article, page, assets, base_layout=None, logo_spec=None, custom=None):
    """
    Escreve o artigo extraído: capa (coluna única), cabeçalhos e rodapés,
    corpo em colunas, anexos em seção própria e, por fim, atributos de
    página e numeração inicial em todas as seções.
    """
    state = State(new_document(base_layout), page, assets, custom)
    customize.apply_to_styles(state.doc, state.custom)
    meta = article["meta"]
    accessibility.set_document_properties(state.doc, meta)

    state.locked = True  # capa em coluna única
    front_render.render_front(state, meta, article["front"], logo_spec)
    state.locked = False
    front_render.render_headers_footers(state, meta)

    body = state.body_section()
    set_columns(
        body, page["column_count"], page["column_spacing"] if state.multi_column else 0
    )
    render_blocks(state, article["main"])

    # Herdado do old_pdf (regra editorial): apêndices e material suplementar
    # começam em página nova (add_section sem tipo = nova página), em coluna
    # única e com rodapé próprio, sem número de página: o material
    # suplementar tem paginação independente da do artigo.
    if article["annex"]:
        annex = state.doc.add_section()
        front_render.annex_footer(state, annex, meta)
        set_columns(annex, 1, page["column_spacing"])
        state.locked = True
        render_blocks(state, article["annex"])

    _apply_page(state.doc, page)
    # Herdado do old_pdf (#1295, #1296, #1302): a numeração começa em fpage
    # (página editorial do artigo na revista). O LibreOffice só respeita o
    # reinício se ele estiver em TODAS as seções: só na do corpo é ignorado
    # (sai a contagem física), e só na primeira faz a quebra contínua virar
    # quebra de página. É fpage (e não fpage + 1) porque o campo PAGE já
    # incrementa sozinho. Sem fpage (publicação contínua, com elocation-id),
    # as folhas são numeradas na ordem natural: a primeira é 1, não 0.
    #
    # Com o corpo em página nova (body_start_type "new_page", o padrão), o
    # reinício fica só na 1ª seção: repetido na do corpo, a página 2 voltaria
    # a ser fpage. Sem ele, o LibreOffice continua a contagem da seção anterior.
    try:
        start = int(meta["fpage"])
    except ValueError:
        start = 1
    restart = state.doc.sections if page["start_type"] == WD_SECTION.CONTINUOUS else state.doc.sections[:1]
    for section in restart:
        _set_start_page(section, start)
    return state.doc


def set_columns(section, count, spacing_twips):
    """Define número de colunas e espaçamento (twips) da seção (w:cols)."""
    cols = section._sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        section._sectPr.append(cols)
    cols.set(qn("w:num"), str(count))
    cols.set(qn("w:space"), str(spacing_twips))


def _apply_page(doc, page):
    """Aplica margens, tamanho e orientação a todas as seções; 1ª página com cabeçalho/rodapé próprios."""
    doc.sections[0].different_first_page_header_footer = page[
        "different_first_page_header_footer"
    ]
    for section in doc.sections:
        for attr in (
            "top_margin",
            "left_margin",
            "right_margin",
            "bottom_margin",
            "header_distance",
            "footer_distance",
            "gutter",
            "orientation",
            "page_height",
            "page_width",
        ):
            setattr(section, attr, page[attr])


def _set_start_page(section, number):
    """Número inicial da paginação da seção (w:pgNumType/@w:start)."""
    pg_num_type = section._sectPr.find(qn("w:pgNumType"))
    if pg_num_type is None:
        pg_num_type = OxmlElement("w:pgNumType")
        section._sectPr.append(pg_num_type)
    pg_num_type.set(qn("w:start"), str(number))
