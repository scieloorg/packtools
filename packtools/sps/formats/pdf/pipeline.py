"""XML SPS -> DOCX: extração (extract), decisões de página (layout) e escrita (render)."""

import logging

from packtools.sps.formats.pdf.config import customization
from packtools.sps.formats.pdf.config import page as page_config
from packtools.sps.formats.pdf.assets import Assets
from packtools.sps.formats.pdf.extract.article import extract_article
from packtools.sps.formats.pdf.extract.languages import XML_LANG, document_for, languages, root_of
from packtools.sps.formats.pdf.layout import logo as logo_layout
from packtools.sps.formats.pdf.layout.placement import place
from packtools.sps.formats.pdf.render.document import render

logger = logging.getLogger(__name__)


def pipeline_docx(xml_tree, data, lang=None):
    """
    Gera o python-docx Document do artigo no idioma ``lang``.

    lang: idioma do texto (ver extract.languages); None = idioma principal.
    Uma tradução usa o front do artigo com o front-stub da tradução, o body
    da tradução e o back do artigo com o back da tradução.

    data (todas as chaves opcionais):
        base_layout: .docx com os estilos SCL
        assets_dir: pasta das imagens referenciadas no XML
        page_layout: JSON de página (padrão: default_layout.json)
        journal_logo: caminho do PNG/SVG ou dict (ver layout.logo.normalize_logo_spec)
        table_layout_overrides: {id do table-wrap/fig: 'single-column-layout' | 'double-column-layout'}
        citation_style: estilo da citação do rodapé (padrão: 'vancouver')
        customization: dict ou caminho de JSON com ajustes limitados a
            faixas (ver config.customization; esquema em
            config/customization.schema.json). journal_logo, se informado,
            prevalece sobre o "logo" da customização.
        compact_spacing: True troca os espaços de tabela e figura pelos de
            customization.COMPACT_SPACING (usado por pdf.generate na
            segunda tentativa, quando a conversão estoura o tempo)
    """
    custom = customization.load(data.get("customization"))
    if data.get("compact_spacing"):
        custom["spacing"].update(customization.COMPACT_SPACING)
    page = page_config.load_page(
        data.get("page_layout"), customization.page_overrides(custom)
    )
    assets = Assets(data.get("assets_dir"))

    article = extract_article(
        document_for(xml_tree, lang),
        citation_style=data.get("citation_style", "vancouver"),
    )
    place(
        article["main"], page, assets, overrides=data.get("table_layout_overrides"), custom=custom
    )
    place(article["annex"], page, assets, force=page_config.SINGLE_COLUMN)
    place(article["front"], page, assets, force=page_config.SINGLE_COLUMN)

    return render(
        article,
        page,
        assets,
        base_layout=data.get("base_layout"),
        logo_spec=_logo_spec(data.get("journal_logo"), custom["logo"]),
        custom=custom,
    )


def _logo_spec(journal_logo, custom_logo):
    """
    Logo normalizado: journal_logo (opção direta) prevalece e, se
    inválido, é erro, como antes. O "logo" da customização segue a regra
    dela: inválido gera aviso e o PDF sai sem logo, sem parar a geração.
    """
    if journal_logo:
        return logo_layout.normalize_logo_spec(journal_logo)
    try:
        return logo_layout.normalize_logo_spec(custom_logo)
    except ValueError as exc:
        logger.warning("customização logo ignorada, PDF sem logo: %s", exc)
        return None


def pipeline_docx_by_language(xml_tree, data):
    """
    Gera um Document por idioma do texto, como o htmlgenerator.

    Parâmetros
    ----------
    xml_tree : lxml.etree._ElementTree or lxml.etree._Element
        Artigo SPS.
    data : dict
        Mesmas opções de ``pipeline_docx``.

    Retorna
    -------
    generator of (str, docx.document.Document)
        ``(idioma, documento)``, o documento principal primeiro, depois
        cada tradução. Sem ``@xml:lang`` no ``<article>``, o idioma do
        principal é None, e ele continua sendo gerado.
    """
    main = root_of(xml_tree).get(XML_LANG)
    yield main, pipeline_docx(xml_tree, data)
    for lang in languages(xml_tree):
        if lang != main:
            yield lang, pipeline_docx(xml_tree, data, lang)
