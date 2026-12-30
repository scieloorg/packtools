"""
Render (blocos -> DOCX): figuras, seções, tabelas, texto/fórmulas e a página renderizada.

Migra os testes do old_pdf:
- tests/sps/formats/old_pdf/renderer/docx/test_figure.py
- tests/sps/formats/old_pdf/renderer/docx/test_section.py
- tests/sps/formats/old_pdf/renderer/docx/test_table.py
- tests/sps/formats/old_pdf/renderer/docx/test_text.py
- tests/sps/formats/old_pdf/test_rendered_page_layout.py
"""

import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from docx.enum.section import WD_SECTION
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt
from lxml import etree
from PIL import Image

from packtools.sps.formats.pdf import assets as assets_module
from packtools.sps.formats.pdf.config import customization
from packtools.sps.formats.pdf.config import page as page_config
from packtools.sps.formats.pdf.convert import convert_docx_to_pdf
from packtools.sps.formats.pdf.assets import EMU_PER_INCH, Assets
from packtools.sps.formats.pdf.layout import page as page_layout
from packtools.sps.formats.pdf.layout.placement import EMPTY_COLUMN_WIDTH, figure_layout, place
from packtools.sps.formats.pdf.render import blocks as blocks_module
from packtools.sps.formats.pdf.render import document as document_module
from packtools.sps.formats.pdf.render.blocks import (
    BLOCK_GAP, BODY_GAP, COMPACT_GAP, FRAMED_AFTER, FRAMED_BEFORE, SECTION_GAP, block_gap,
)
from packtools.sps.formats.pdf.render.blocks import _picture, figure, formula, paragraph, render_blocks
from packtools.sps.formats.pdf.render.document import State, new_document
from packtools.sps.formats.pdf.render.inline import add_runs
from packtools.sps.formats.pdf.render.table import CAPTION_GAP, FOOT_FIRST_SPACE, FOOT_FONT_SIZE, FOOT_SPACE, add_caption, add_table
from packtools.sps.utils import xml_utils

from tests.sps.formats.pdf.helpers import DATA, FIXTURES_DIR, NS, docx, extract, xml

_OMML_NS = 'http://schemas.openxmlformats.org/officeDocument/2006/math'
_W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
_MATH = '<mml:math><mml:mi>x</mml:mi></mml:math>'


# Corpo em 8 pt, o tamanho do layout.docx: os testes de render medem os
# tamanhos do layout sem a escala da customização (padrão: 10 pt).
_LAYOUT_SIZES = {'sizes': {'body_pt': 8}}


def _state(base_layout=DATA['base_layout'], assets_dir=None, page=None):
    """State novo: documento com os estilos do layout base, página padrão e imagens de assets_dir."""
    return State(
        new_document(base_layout), page or page_config.load_page(), Assets(assets_dir),
        customization.load(_LAYOUT_SIZES),
    )


def _omml():
    return etree.fromstring(f'<m:oMath xmlns:m="{_OMML_NS}"><m:r><m:rPr/><m:t>x</m:t></m:r></m:oMath>')


def _figure_block(href, **extra):
    return {'type': 'figure', 'id': 'f1', 'href': href, 'alt': '', 'caption': [{'text': 'Figure 1', 'bold': True}],
            'caption_role': 'figure_caption', 'caption_first': False, **extra}


def _placed(block, page=None, layout=None):
    """O bloco com layout e medidas anotados por place (layout: força um layout), como no pipeline."""
    return place([block], page or page_config.load_page(), Assets(), force=layout)[0]


def _sec(body):
    """Blocos de um <sec> com o conteúdo dado."""
    return extract(xml(f'<sec {NS}>{body}</sec>'))


class _WithTmp(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def _png(self, name, px_width, px_height=100, dpi=None):
        path = os.path.join(self.tmp, name)
        image = Image.new('RGB', (px_width, px_height), 'white')
        image.save(path, format='PNG', **({'dpi': (dpi, dpi)} if dpi else {}))
        return path


# -----------------
# Figuras (old: renderer/docx/test_figure.py)
# -----------------


class TestAssetsPath(_WithTmp):
    """Resolução do href da imagem (old _resolve_image_path -> Assets.path)."""

    def test_relative_href_resolves_against_assets_dir(self):
        """old: test_figure.py TestResolveImagePath.test_relative_local_path_resolves_against_assets_dir"""
        path = self._png('fig1.png', 10)
        self.assertEqual(Assets(self.tmp).path('fig1.png'), path)

    def test_empty_href_returns_none(self):
        """old: test_figure.py TestResolveImagePath.test_empty_href_returns_none"""
        for href in ('', None):
            with self.subTest(href=href):
                self.assertIsNone(Assets(self.tmp).path(href))

    def test_absolute_path_returned_unchanged(self):
        """old: test_figure.py TestResolveImagePath.test_absolute_local_path_returned_unchanged"""
        path = self._png('fig1.png', 10)
        self.assertEqual(Assets('/some/other/dir').path(path), path)

    def test_missing_local_file_is_logged_once(self):
        assets = Assets(self.tmp)
        with self.assertLogs(assets_module.logger, level='WARNING') as logs:
            self.assertIsNone(assets.path('fig1.tif'))
            self.assertIsNone(assets.path('fig1.tif'))
            self.assertIsNone(assets.natural_size('fig1.tif'))
        self.assertEqual(len(logs.output), 1)
        self.assertIn('fig1.tif', logs.output[0])
        self.assertIn(os.path.join(self.tmp, 'fig1.tif'), logs.output[0])

    def test_unreadable_image_is_logged_once(self):
        with open(os.path.join(self.tmp, 'fig1.png'), 'w') as f:
            f.write('não é imagem')
        assets = Assets(self.tmp)
        with self.assertLogs(assets_module.logger, level='WARNING') as logs:
            self.assertIsNone(assets.natural_size('fig1.png'))
            self.assertIsNone(assets.natural_width('fig1.png'))
        self.assertEqual(len(logs.output), 1)
        self.assertIn('fig1.png', logs.output[0])
        self.assertIn('UnidentifiedImageError', logs.output[0])

    def test_remote_url_is_downloaded_once(self):
        """
        old: test_figure.py TestResolveImagePath.test_remote_url_is_downloaded

        A URL é baixada para um cache local (uma vez por Assets) e o caminho
        devolvido é o do arquivo baixado.
        """
        response = MagicMock()
        response.__enter__.return_value = io.BytesIO(b'fake')
        with patch('packtools.sps.formats.pdf.assets.urlopen', return_value=response) as mock_open:
            assets = Assets()
            first = assets.path('https://example.org/fig1.png')
            second = assets.path('https://example.org/fig1.png')
        self.assertEqual(mock_open.call_count, 1)
        self.assertEqual(mock_open.call_args[0][0].full_url, 'https://example.org/fig1.png')
        self.assertEqual(first, second)
        self.assertTrue(first.endswith('.png'))
        with open(first, 'rb') as f:
            self.assertEqual(f.read(), b'fake')
        shutil.rmtree(assets._cache_dir)

    def test_failed_download_is_logged_and_not_retried(self):
        """O href passa pelo layout e pelo render: uma tentativa e um aviso só."""
        url = 'https://example.org/fig1.png'
        with patch('packtools.sps.formats.pdf.assets.urlopen', side_effect=URLError('timed out')) as mock_open:
            assets = Assets()
            with self.assertLogs(assets_module.logger, level='WARNING') as logs:
                self.assertIsNone(assets.path(url))
                self.assertIsNone(assets.path(url))
                self.assertIsNone(assets.natural_size(url))
        self.assertEqual(mock_open.call_count, 1)
        self.assertEqual(len(logs.output), 1)
        self.assertIn(url, logs.output[0])
        self.assertIn('URLError', logs.output[0])
        shutil.rmtree(assets._cache_dir)

    def test_empty_download_is_logged(self):
        response = MagicMock()
        response.__enter__.return_value = io.BytesIO(b'')
        with patch('packtools.sps.formats.pdf.assets.urlopen', return_value=response):
            assets = Assets()
            with self.assertLogs(assets_module.logger, level='WARNING') as logs:
                self.assertIsNone(assets.path('https://example.org/fig1.png'))
                self.assertIsNone(assets.path('https://example.org/fig1.png'))
        self.assertEqual(len(logs.output), 1)
        self.assertIn('sem conteúdo', logs.output[0])
        shutil.rmtree(assets._cache_dir)


class TestFigureCaption(unittest.TestCase):
    """Legenda da figura no estilo próprio 'SCL Figure Caption' (#1346, PR #1358)."""

    def test_caption_uses_dedicated_style(self):
        """old: test_figure.py TestAddCaption.test_caption_uses_dedicated_style"""
        state = _state()
        figure(state, _placed(_figure_block('missing.png')))
        self.assertEqual(state.doc.paragraphs[-1].style.name, 'SCL Figure Caption')
        self.assertEqual(state.doc.paragraphs[-1].text, 'Figure 1')

    def test_dedicated_style_spacing(self):
        """
        old: test_figure.py TestAddCaption.test_dedicated_style_has_single_line_spacing
        old: test_figure.py TestAddCaption.test_dedicated_style_has_space_after_matching_body_paragraph
        """
        style = new_document(DATA['base_layout']).styles['SCL Figure Caption']
        self.assertEqual(style.paragraph_format.line_spacing, 1.0)
        self.assertEqual(style.paragraph_format.space_after, Pt(5.65))


class TestFigureLayout(_WithTmp):
    """Coluna ou largura toda pela largura natural da imagem (old decide_figure_layout -> figure_layout)."""

    def _layout(self, path, **extra):
        return figure_layout(_figure_block(path, **extra), page_config.load_page(), Assets())

    def test_wide_image_gets_full_width_layout(self):
        """old: test_figure.py TestDecideFigureLayoutUnits.test_wide_image_gets_full_width_layout"""
        # ~18,5 cm a 96 DPI: bem mais larga que uma coluna
        self.assertEqual(self._layout(self._png('wide.png', 698, dpi=96)), page_config.SINGLE_COLUMN)

    def test_narrow_image_stays_within_column(self):
        """old: test_figure.py TestDecideFigureLayoutUnits.test_narrow_image_stays_within_column"""
        self.assertEqual(self._layout(self._png('narrow.png', 100, dpi=96)), page_config.DOUBLE_COLUMN)

    def test_untagged_image_uses_print_resolution_fallback(self):
        """old: test_figure.py TestDecideFigureLayoutUnits.test_untagged_image_uses_print_resolution_fallback"""
        # sem DPI: 300 DPI (impressão) -> ~5,9 cm, cabe na coluna
        self.assertEqual(self._layout(self._png('nodpi.png', 700)), page_config.DOUBLE_COLUMN)

    def test_per_figure_override_replaces_natural_width_decision(self):
        """
        old: test_figure.py TestDecideFigureLayoutUnits.test_layout_dpi_override_replaces_embedded_dpi

        diferença intencional: não há mais 'layout_dpi_override' (chave que
        nenhuma extração preenchia); o ajuste por figura é o override de
        layout por id (data['table_layout_overrides'] -> place(overrides=...)),
        que prevalece sobre o DPI embutido.
        """
        path = self._png('dpi72.png', 612, dpi=72)  # ~21,6 cm a 72 DPI
        page = page_config.load_page()
        self.assertEqual(place([_figure_block(path)], page, Assets())[0]['layout'], page_config.SINGLE_COLUMN)
        block = place([_figure_block(path)], page, Assets(), overrides={'f1': page_config.DOUBLE_COLUMN})[0]
        self.assertEqual(block['layout'], page_config.DOUBLE_COLUMN)


class TestPictureSize(_WithTmp):
    """
    Tamanho da figura: decidido no layout (layout.page.fit_image, anotado por
    place) e só aplicado no render (render.blocks._picture).
    old _natural_width_capped -> layout.page.fit_image.
    """

    def test_natural_width_shrinks_to_ceiling_when_larger(self):
        """old: test_figure.py TestNaturalWidthCapped.test_natural_width_shrinks_to_ceiling_when_larger"""
        self.assertEqual(page_layout.fit_image((Cm(50), Cm(25)), Cm(10), Cm(100)), (Cm(10), Cm(5)))

    def test_natural_width_kept_when_smaller_than_ceiling(self):
        """old: test_figure.py TestNaturalWidthCapped.test_natural_width_kept_when_smaller_than_ceiling"""
        block = _placed(_figure_block(self._png('small.png', 200, dpi=96)))
        # pHYs guarda pixels por metro (inteiro): o DPI relido é aproximado
        self.assertAlmostEqual(block['width'], int(Cm(200 / 96 * 2.54)), delta=5000)
        state = _state()
        figure(state, block)
        self.assertEqual(state.doc.inline_shapes[0].width, block['width'])

    def test_tall_image_shrinks_to_content_height_keeping_proportion(self):
        """Altura acima da útil: as duas medidas reduzidas na mesma proporção (antes, no render)."""
        self.assertEqual(page_layout.fit_image((Cm(10), Cm(40)), Cm(10), Cm(20)), (Cm(5), Cm(20)))
        page = page_config.load_page()
        block = _placed(_figure_block(self._png('tall.png', 100, px_height=2000, dpi=10)), page)
        self.assertEqual(block['height'], page_layout.content_height(page))
        state = _state()
        figure(state, block)
        shape = state.doc.inline_shapes[0]
        self.assertEqual((shape.width, shape.height), (block['width'], block['height']))

    def test_unreadable_image_gets_column_width_and_no_height(self):
        """
        Sem tamanho natural: largura da coluna (no PDF sai só o nome do
        arquivo; na largura toda, abriria à toa uma seção de 1 coluna em
        página nova) e altura a cargo do python-docx.
        """
        page = page_config.load_page()
        block = _placed(_figure_block('/no/such/file.png'), page)
        self.assertEqual(block['layout'], page_config.DOUBLE_COLUMN)
        self.assertEqual((block['width'], block['height']), (page_layout.column_width(page), None))

    def test_missing_file_prints_alt_text(self):
        """
        old: test_figure.py TestNaturalWidthCapped.test_missing_file_falls_back_to_ceiling

        diferença intencional: sem arquivo não há largura a calcular
        (Assets.natural_width é None) nem imagem a inserir (_picture devolve
        None); a figura imprime o texto alternativo no lugar.
        """
        state = _state()
        self.assertIsNone(Assets().natural_width('/no/such/file.png'))
        self.assertIsNone(_picture(state, '/no/such/file.png', Cm(10), None))
        figure(state, _placed(_figure_block('/no/such/file.png', alt='Texto alternativo')))
        self.assertEqual(len(state.doc.inline_shapes), 0)
        self.assertEqual([p.text for p in state.doc.paragraphs][-2:], ['Texto alternativo', 'Figure 1'])


class TestFigureInsertedPicture(_WithTmp):
    """Imagem inserida pelo handler de figura."""

    def test_inserted_width_uses_assets_dpi_not_python_docx_default(self):
        """
        old: test_figure.py TestAddFigureInsertedWidth.test_inserted_picture_width_matches_infer_image_dpi_not_python_docx_default

        Sem DPI no arquivo vale o fallback de Assets (300 DPI), e não os 72 DPI
        que o python-docx usaria sem largura explícita.
        """
        state = _state()
        figure(state, _placed(_figure_block(self._png('no_dpi.png', 200))))
        self.assertEqual(len(state.doc.inline_shapes), 1)
        width = state.doc.inline_shapes[0].width
        self.assertEqual(width, int(200 / 300 * EMU_PER_INCH))
        self.assertNotEqual(width, int(Cm(200 / 72 * 2.54)))

    def test_inserted_picture_has_zero_wrap_distance(self):
        """old: test_figure.py TestAddFigureInsertedWidth.test_inserted_picture_has_zero_wrap_distance"""
        # sem dist*, o LibreOffice desloca a figura 0,32 cm para a direita (#1395)
        state = _state()
        figure(state, _placed(_figure_block(self._png('fig.png', 200))))
        inline = state.doc.inline_shapes[0]._inline
        for side in ('distT', 'distB', 'distL', 'distR'):
            with self.subTest(side=side):
                self.assertEqual(inline.get(side), '0')


class TestPictureInsertFailure(_WithTmp):
    """Arquivo que o python-docx não reconhece como imagem: sai texto no lugar e a falha fica no log."""

    def setUp(self):
        super().setUp()
        with open(os.path.join(self.tmp, 'bad.png'), 'w') as f:
            f.write('não é imagem')
        self.state = _state(assets_dir=self.tmp)

    def test_figure_failure_is_logged(self):
        with self.assertLogs(blocks_module.logger, level='WARNING') as logs:
            self.assertIsNone(_picture(self.state, 'bad.png', Cm(10), None))
        self.assertEqual(len(self.state.doc.inline_shapes), 0)
        self.assertIn('bad.png', logs.output[0])
        self.assertIn('UnrecognizedImageError', logs.output[0])

    def test_inline_image_failure_is_logged(self):
        run = self.state.doc.add_paragraph().add_run()
        with self.assertLogs(document_module.logger, level='WARNING') as logs:
            self.assertFalse(self.state.add_inline_image(run, 'bad.png'))
        self.assertIn('bad.png', logs.output[0])
        self.assertIn('UnrecognizedImageError', logs.output[0])


# -----------------
# Seções (old: renderer/docx/test_section.py)
# -----------------


class TestBodySection(unittest.TestCase):
    """
    Seção do corpo: em página nova (padrão, o layout mais recorrente no
    acervo: 1ª página só com cabeçalho e resumos) ou contínua (capa e corpo
    dividem a página 1, #1295/#1296), conforme body_start_type.
    """

    def test_body_section_starts_on_new_page_by_default(self):
        """old: test_section.py TestGetOrCreateSecondSection.test_second_section_uses_continuous_break"""
        self.assertEqual(_state().body_section().start_type, WD_SECTION.NEW_PAGE)

    def test_body_section_continuous_when_configured(self):
        page = page_config.load_page(overrides={'body_start_type': 'continuous'})
        self.assertEqual(_state(page=page).body_section().start_type, WD_SECTION.CONTINUOUS)

    def test_reuses_existing_body_section(self):
        """old: test_section.py TestGetOrCreateSecondSection.test_reuses_existing_second_section_without_adding_more"""
        state = _state()
        state.body_section()
        state.body_section()
        self.assertEqual(len(state.doc.sections), 2)

    def test_start_type_is_configurable(self):
        """old: test_section.py TestGetOrCreateSecondSection.test_start_type_is_configurable"""
        page = dict(page_config.load_page(), start_type=WD_SECTION.NEW_PAGE)
        self.assertEqual(_state(page=page).body_section().start_type, WD_SECTION.NEW_PAGE)


class TestRunningHeader(unittest.TestCase):
    """
    Cabeçalho corrente no cabeçalho padrão da 1ª seção, herdado (vinculado)
    pelas seguintes: o LibreOffice não mostra cabeçalho de seção contínua desvinculada.
    """

    @classmethod
    def setUpClass(cls):
        cls.doc = docx(xml_utils.get_xml_tree(str(FIXTURES_DIR / 'a1.xml')))

    def test_running_header_targets_first_section(self):
        """old: test_section.py TestDefaultHeaderInheritance.test_get_default_header_targets_first_section"""
        cells = self.doc.sections[0].header.tables[0].rows[0].cells
        self.assertIn('Acta', cells[0].text)
        self.assertTrue(cells[1].text.strip())

    def test_body_section_has_its_own_running_header(self):
        """
        old: test_section.py TestDefaultHeaderInheritance.test_second_section_header_stays_linked_after_setup
        Corpo em página nova: o LibreOffice não mostra o cabeçalho herdado,
        então a seção do corpo tem o seu; as seguintes continuam vinculadas.
        """
        self.assertGreater(len(self.doc.sections), 1)
        body = self.doc.sections[1].header
        self.assertFalse(body.is_linked_to_previous)
        self.assertIn('Acta', body.tables[0].rows[0].cells[0].text)
        for index, section in enumerate(self.doc.sections[2:], 2):
            with self.subTest(section=index):
                self.assertTrue(section.header.is_linked_to_previous)


# -----------------
# Tabelas (old: renderer/docx/test_table.py)
# -----------------


def _table_block(ncols=1, foot=()):
    """Bloco de tabela como sai da extração (sem layout nem medidas: ver _placed)."""
    cells = [{'row': 0, 'col': c, 'rowspan': 1, 'colspan': 1, 'header': True, 'runs': [{'text': f'Col{c}'}]}
             for c in range(ncols)]
    return {'type': 'table', 'id': 't1', 'panel': 0, 'caption': [{'text': 'Table 1', 'bold': True}],
            'nrows': 1, 'ncols': ncols, 'cells': cells, 'foot': [[{'text': t}] for t in foot]}


def _table_width_twips(table):
    return int(table._element.tblPr.find(qn('w:tblW')).get(qn('w:w')))


class TestTableWidth(unittest.TestCase):
    """Largura da tabela respeita o número de colunas da página (não um 2 fixo)."""

    def _page(self, count):
        return dict(page_config.load_page(), column_count=count)

    def test_column_width_by_column_count(self):
        """
        old: test_table.py TestComputeTableWidth.test_two_columns_matches_legacy_formula
        old: test_table.py TestComputeTableWidth.test_one_column_equals_full_content_width
        old: test_table.py TestComputeTableWidth.test_three_columns_uses_generic_formula
        """
        for count in (1, 2, 3):
            with self.subTest(count=count):
                page = self._page(count)
                spacing = page['column_spacing'] * 635
                expected = int((page_layout.content_width(page) - (count - 1) * spacing) / count)
                self.assertEqual(page_layout.column_width(page), expected)
                if count == 1:
                    self.assertEqual(page_layout.column_width(page), page_layout.content_width(page))
                state = _state(page=page)
                add_table(state, _placed(_table_block(), page))
                self.assertEqual(_table_width_twips(state.doc.tables[0]), int(expected / 635))

    def test_single_column_layout_uses_content_width(self):
        """old: test_table.py TestComputeTableWidth.test_single_column_layout_override_ignores_column_count"""
        for count in (1, 2):
            with self.subTest(count=count):
                page = self._page(count)
                state = _state(page=page)
                add_table(state, _placed(_table_block(), page, layout=page_config.SINGLE_COLUMN))
                self.assertEqual(_table_width_twips(state.doc.tables[0]), int(page_layout.content_width(page) / 635))


class TestTableCellImage(_WithTmp):
    """
    #1442: coluna só com imagem ficava com a largura mínima (0,38 cm) e a
    imagem, limitada só à coluna do corpo, saía da célula (codas-38-5-e20250355).
    """

    def _table(self, href):
        cells = [
            {'row': 0, 'col': 0, 'rowspan': 1, 'colspan': 1, 'header': False, 'runs': [{'text': 'Lábio superior'}]},
            {'row': 0, 'col': 1, 'rowspan': 1, 'colspan': 1, 'header': False, 'runs': [{'image': href, 'alt': ''}]},
        ]
        return dict(_table_block(), nrows=1, ncols=2, cells=cells)

    def _render(self, href):
        page = page_config.load_page()
        block = place([self._table(href)], page, Assets(self.tmp))[0]
        state = _state(assets_dir=self.tmp, page=page)
        add_table(state, block)
        extent = state.doc.tables[0]._element.find('.//' + qn('wp:extent'))
        return block['column_widths'], int(extent.get('cx'))

    def test_image_only_column_is_not_empty(self):
        self._png('small.png', 100, dpi=96)  # 75pt
        widths, image = self._render('small.png')
        self.assertGreater(widths[1], EMPTY_COLUMN_WIDTH)
        self.assertEqual(image, Assets(self.tmp).natural_width('small.png'))
        self.assertLessEqual(image, widths[1])

    def test_wide_image_shrinks_to_the_cell(self):
        self._png('wide.png', 800, dpi=96)  # 600pt, mais que a coluna do corpo
        widths, image = self._render('wide.png')
        self.assertEqual(image, widths[1])


class TestTableCaption(unittest.TestCase):
    """Legenda da tabela com entrelinha simples, mesmo sem o estilo no layout."""

    def test_caption_has_single_line_spacing(self):
        """
        old: test_table.py TestAddCaptionParagraph.test_caption_has_single_line_spacing
        old: test_table.py TestAddCaptionParagraph.test_line_spacing_set_even_when_named_style_is_missing
        """
        for base_layout in (DATA['base_layout'], None):
            with self.subTest(base_layout=base_layout):
                state = _state(base_layout=base_layout)
                caption = add_caption(state, [{'text': 'Table 1', 'bold': True}, {'text': '. A caption'}],
                                      'table_caption')
                self.assertEqual(caption.paragraph_format.line_spacing, 1.0)
                expected_style = 'SCL Table Heading' if base_layout else 'Normal'
                self.assertEqual(caption.style.name, expected_style)


class TestTableFoot(unittest.TestCase):
    """Notas de <table-wrap-foot> saem como parágrafos abaixo da tabela."""

    def test_foot_notes_are_rendered_as_paragraphs(self):
        """old: test_table.py TestAddTableFoot.test_foot_notes_are_rendered_as_paragraphs"""
        state = _state()
        add_table(state, _placed(_table_block(foot=['Source: Authors.', '* p < 0.05.'])))
        paragraphs = state.doc.paragraphs
        self.assertEqual([p.text for p in paragraphs][-2:], ['Source: Authors.', '* p < 0.05.'])
        for p in paragraphs[-2:]:
            self.assertTrue(all(r.italic and r.font.size == Pt(FOOT_FONT_SIZE) for r in p.runs))

    def test_no_foot_notes_adds_no_extra_paragraphs(self):
        """old: test_table.py TestAddTableFoot.test_no_foot_notes_adds_no_extra_paragraphs"""
        state = _state()
        before = len(state.doc.paragraphs)
        add_table(state, _placed(_table_block()))
        # só a legenda
        self.assertEqual(len(state.doc.paragraphs) - before, 1)

    def test_foot_from_xml_reaches_document(self):
        """old: test_table.py TestAddTableFoot.test_foot_notes_are_rendered_as_paragraphs (pelo XML)"""
        state = _state()
        render_blocks(state, place(_sec(
            '<table-wrap id="t1"><label>Table 1</label><caption><title>T</title></caption>'
            '<table><tbody><tr><td>Data1</td></tr></tbody></table><table-wrap-foot>'
            '<fn id="fn1"><p>Source: Authors.</p></fn><fn id="fn2"><p>* p &lt; 0.05.</p></fn>'
            '</table-wrap-foot></table-wrap>'), state.page, state.assets))
        texts = [p.text for p in state.doc.paragraphs]
        self.assertIn('Source: Authors.', texts)
        self.assertIn('* p < 0.05.', texts)


class TestTableFootImage(_WithTmp):
    """#1441: <graphic> em <table-wrap-foot> interrompia a geração com KeyError: 'runs'."""

    def test_foot_image_reaches_document(self):
        self._png('legend.png', 100, dpi=96)
        state = _state(assets_dir=self.tmp)
        render_blocks(state, place(_sec(
            '<table-wrap id="t1"><label>Table 1</label><caption><title>T</title></caption>'
            '<table><tbody><tr><td>Data1</td></tr></tbody></table><table-wrap-foot>'
            '<graphic xlink:href="legend.png"/><p>Source: Authors.</p>'
            '</table-wrap-foot></table-wrap>'), state.page, state.assets))
        foot = [p for p in state.doc.paragraphs if p._p.findall('.//' + qn('w:drawing'))]
        self.assertEqual(len(foot), 1)
        self.assertIn('Source: Authors.', [p.text for p in state.doc.paragraphs])


class TestTableFootSpacing(unittest.TestCase):
    """Notas da tabela não herdam o Normal (10pt depois, entrelinha 1,15): ficavam muito afastadas."""

    def test_foot_notes_are_compact(self):
        state = _state()
        add_table(state, _placed(_table_block(foot=['Source: Authors.', '* p < 0.05.'])))
        first, second = state.doc.paragraphs[-2:]
        self.assertEqual(first.paragraph_format.space_before, FOOT_FIRST_SPACE)
        self.assertEqual(second.paragraph_format.space_before, FOOT_SPACE)
        for p in (first, second):
            self.assertEqual(p.paragraph_format.space_after, Pt(0))
            self.assertEqual(p.paragraph_format.line_spacing, 1.0)


def _texts_with_space_before(state):
    """Texto do parágrafo -> space_before definido nele (None: vale o do estilo)."""
    return {p.text: p.paragraph_format.space_before for p in state.doc.paragraphs if p.text}


def _p(role='body', text='x'):
    return {'type': 'paragraph', 'role': role, 'runs': [{'text': text}]}


def _h(level, text='H'):
    return {'type': 'heading', 'level': level, 'runs': [{'text': text}]}


class TestBlockGapRule(unittest.TestCase):
    """block_gap: espaço mínimo entre cada bloco e o anterior."""

    def test_first_block_has_no_rule(self):
        self.assertIsNone(block_gap(None, _p()))

    def test_body_paragraphs(self):
        self.assertEqual(block_gap(_p(), _p()), BODY_GAP)

    def test_table_and_figure_before_and_after(self):
        """Medianas dos PDFs publicados: 14pt antes; 11pt depois da tabela, 16pt depois da figura."""
        self.assertEqual(FRAMED_BEFORE, Pt(14))
        self.assertEqual(FRAMED_AFTER, {'table': Pt(11), 'figure': Pt(16)})
        for kind in ('table', 'figure'):
            framed = {'type': kind}
            self.assertEqual(block_gap(_p(), framed), FRAMED_BEFORE)
            self.assertEqual(block_gap(framed, _p()), FRAMED_AFTER[kind])
            self.assertEqual(block_gap(framed, _p('reference')), FRAMED_AFTER[kind])

    def test_heading_before(self):
        self.assertEqual(block_gap(_p(), _h(2)), SECTION_GAP)
        self.assertEqual(block_gap(_p(), _h(3)), BLOCK_GAP)
        self.assertEqual(block_gap({'type': 'table'}, _h(2)), SECTION_GAP)
        # depois de figura vale o maior: 16pt
        self.assertEqual(block_gap({'type': 'figure'}, _h(2)), FRAMED_AFTER['figure'])

    def test_title_stays_close_to_what_it_introduces(self):
        """Título de seção -> texto: 5.65pt (mediana medida 5,7pt); título de resumo: 2.85pt."""
        self.assertEqual(block_gap(_h(2), _p()), BODY_GAP)
        self.assertEqual(block_gap(_h(2), _h(3)), BODY_GAP)
        self.assertEqual(block_gap(_p('abstract_title'), _p('abstract')), COMPACT_GAP)

    def test_title_stays_close_to_table_and_figure(self):
        """O título fica perto da tabela ou figura que introduz, como do texto (revisão do #1686)."""
        for kind in ('table', 'figure'):
            self.assertEqual(block_gap(_h(2), {'type': kind}), BODY_GAP)
            self.assertEqual(block_gap(_h(3), {'type': kind}), BODY_GAP)

    def test_compact_roles(self):
        for role in ('reference', 'author', 'affiliation', 'abstract', 'article_title'):
            self.assertEqual(block_gap(_p(role), _p(role)), COMPACT_GAP, role)


class TestBlockGapInDocument(unittest.TestCase):
    """O espaço de block_gap chega ao DOCX só onde o estilo não o dá."""

    def _spaces(self, blocks):
        state = _state()
        render_blocks(state, blocks)
        return _texts_with_space_before(state)

    def test_abstract_paragraphs_are_separated(self):
        """SCL Paragraph Abstract não tem espaço: os parágrafos do resumo estruturado colavam."""
        spaces = self._spaces([_p('abstract', 'Objetivo: a.'), _p('abstract', 'Método: b.')])
        self.assertEqual(spaces['Método: b.'], COMPACT_GAP)

    def test_text_after_section_title_is_separated(self):
        """SCL Section Title não tem espaço depois: o texto colava no título."""
        spaces = self._spaces([_h(2, 'INTRODUÇÃO'), _p(text='Texto.')])
        self.assertEqual(spaces['Texto.'], BODY_GAP)

    def test_section_title_stands_out_from_text_above(self):
        spaces = self._spaces([_p(text='Texto.'), _h(2, 'MÉTODO')])
        self.assertEqual(spaces['MÉTODO'], SECTION_GAP)

    def test_style_space_is_not_repeated(self):
        """Entre parágrafos do corpo, o 'depois' do SCL Paragraph já dá BODY_GAP: nada é escrito."""
        spaces = self._spaces([_p(text='Um.'), _p(text='Dois.')])
        self.assertIsNone(spaces['Dois.'])

    def test_titles_do_not_keep_with_next(self):
        """
        Títulos sem "manter com o próximo": com a opção, o LibreOffice
        travava na conversão de artigos com tabela flutuante, mesmo só nos
        títulos seguidos de texto (revisão do #1686; família do #1402).
        """
        state = _state()
        render_blocks(state, [_h(2, 'INTRODUÇÃO'), _h(3, 'Sub'), _p('abstract_title', 'RESUMO'), _p(text='x'),
                              *place(_sec(TestBlockGap._TABLE.format(foot='')), state.page, state.assets)])
        keep = {p.text: p.paragraph_format.keep_with_next for p in state.doc.paragraphs if p.text in
                ('INTRODUÇÃO', 'Sub', 'RESUMO', 'x')}
        self.assertEqual(keep, {'INTRODUÇÃO': None, 'Sub': None, 'RESUMO': None, 'x': None})

    def test_previous_block_carries_across_calls(self):
        """O 1º bloco do corpo fica separado do último da capa (render_blocks chamado duas vezes)."""
        state = _state()
        render_blocks(state, [_p('keywords', 'Palavras-chave: x')])
        render_blocks(state, [_h(2, 'INTRODUÇÃO')])
        self.assertEqual(_texts_with_space_before(state)['INTRODUÇÃO'], SECTION_GAP)


class TestBlockGap(unittest.TestCase):
    """Tabelas e figuras ficam separadas do texto antes e depois (o texto seguinte colava na tabela)."""

    _TABLE = ('<table-wrap id="t1"><label>Table 1</label><caption><title>T</title></caption>'
              '<table><tbody><tr><td>Data1</td></tr></tbody></table>{foot}</table-wrap>')

    def _render(self, body):
        state = _state()
        render_blocks(state, place(_sec(body), state.page, state.assets))
        return _texts_with_space_before(state)

    def test_text_after_table_gets_gap(self):
        spaces = self._render(f'<p>Antes.</p>{self._TABLE.format(foot="")}<p>Depois.</p>')
        self.assertEqual(spaces['Depois.'], FRAMED_AFTER['table'])

    def test_caption_gets_gap_from_text_above(self):
        spaces = self._render(f'<p>Antes.</p>{self._TABLE.format(foot="")}')
        self.assertEqual(spaces['Table 1. T'], FRAMED_BEFORE)
        self.assertIsNone(spaces['Antes.'])

    def test_text_after_table_foot_gets_gap(self):
        foot = '<table-wrap-foot><fn id="fn1"><p>Fonte: autores.</p></fn></table-wrap-foot>'
        spaces = self._render(f'{self._TABLE.format(foot=foot)}<p>Depois.</p>')
        self.assertEqual(spaces['Fonte: autores.'], FOOT_FIRST_SPACE)
        self.assertEqual(spaces['Depois.'], FRAMED_AFTER['table'])

    def test_caption_of_table_after_table_gets_gap(self):
        second = self._TABLE.format(foot='').replace('t1', 't2').replace('Table 1', 'Table 2')
        spaces = self._render(self._TABLE.format(foot='') + second)
        self.assertEqual(spaces['Table 2. T'], FRAMED_BEFORE)

    def test_text_between_paragraphs_is_unchanged(self):
        spaces = self._render('<p>Um.</p><p>Dois.</p>')
        self.assertIsNone(spaces['Dois.'])

    def test_heading_after_table_gets_gap(self):
        """SCL Subsection Title tem 5.65pt antes, menos que o espaço depois da tabela: vale o maior."""
        state = _state()
        render_blocks(state, [
            _placed(_table_block()),
            {'type': 'heading', 'level': 3, 'runs': [{'text': 'Sub'}]},
        ])
        self.assertEqual(state.doc.paragraphs[-1].paragraph_format.space_before, FRAMED_AFTER['table'])

    def test_larger_style_space_is_kept(self):
        """Espaço antes já maior que BLOCK_GAP fica como está."""
        state = _state()
        render_blocks(state, [_placed(_table_block())])
        start = len(state.doc.element.body)
        p = state.doc.add_paragraph('x')
        p.paragraph_format.space_before = Pt(12)
        blocks_module._ensure_space_before(state, state.doc.element.body, start, BLOCK_GAP)
        self.assertEqual(p.paragraph_format.space_before, Pt(12))

    def test_figure_is_separated_from_text(self):
        state = _state()
        render_blocks(state, [
            {'type': 'paragraph', 'role': 'body', 'runs': [{'text': 'Antes.'}]},
            _placed(_figure_block('missing.png')),
            {'type': 'paragraph', 'role': 'body', 'runs': [{'text': 'Depois.'}]},
        ])
        spaces = _texts_with_space_before(state)
        self.assertEqual(spaces['missing.png'], FRAMED_BEFORE)
        self.assertEqual(spaces['Depois.'], FRAMED_AFTER['figure'])


class TestCaptionGap(_WithTmp):
    """Legenda a 6pt do objeto (mediana medida): a de tabela colava nela; a de figura ficava a 10pt (Normal)."""

    def test_table_caption_space_after(self):
        state = _state()
        add_table(state, _placed(_table_block()))
        self.assertEqual(state.doc.paragraphs[0].paragraph_format.space_after, CAPTION_GAP)

    def test_picture_space_after(self):
        self._png('fig.png', 100, dpi=96)
        state = _state(assets_dir=self.tmp)
        figure(state, _placed(_figure_block('fig.png')))
        picture = [p for p in state.doc.paragraphs if p._p.findall('.//' + qn('w:drawing'))][0]
        self.assertEqual(picture.paragraph_format.space_after, CAPTION_GAP)

    def test_caption_above_picture_space_after(self):
        self._png('fig.png', 100, dpi=96)
        state = _state(assets_dir=self.tmp)
        state.custom = customization.load({'figures': {'caption_position': 'above'}})
        figure(state, _placed(_figure_block('fig.png')))
        self.assertEqual(state.doc.paragraphs[0].text, 'Figure 1')
        self.assertEqual(state.doc.paragraphs[0].paragraph_format.space_after, CAPTION_GAP)


class TestTableHeaderRule(unittest.TestCase):
    """Régua sob o cabeçalho (como em 86% das tabelas só com réguas horizontais nos PDFs publicados)."""

    def _bottom(self, cell):
        return cell._element.find(f"{qn('w:tcPr')}/{qn('w:tcBorders')}/{qn('w:bottom')}")

    def _render(self, xml_table):
        state = _state()
        render_blocks(state, place(_sec(xml_table), state.page, state.assets))
        return state.doc.tables[0]

    def test_rule_under_header_row(self):
        table = self._render(_table_xml(['A', 'B'], ['1', '2']))
        for cell in table.rows[0].cells:
            self.assertEqual(self._bottom(cell).get(qn('w:val')), 'single')
        for cell in table.rows[1].cells:
            self.assertIsNone(self._bottom(cell))

    def test_no_rule_without_header(self):
        table = self._render(_table_xml(None, ['1', '2']))
        self.assertIsNone(self._bottom(table.rows[0].cells[0]))

    def test_th_in_body_does_not_extend_header(self):
        """
        <th> no corpo (cabeçalho de linha) não estende o cabeçalho: a régua
        fica sob a 1ª linha, não no meio da tabela (revisão do #1686).
        """
        table = self._render(
            '<table-wrap id="t1"><label>Table 1</label><caption><title>T</title></caption><table>'
            '<thead><tr><th>A</th><th>B</th></tr></thead><tbody>'
            '<tr><td>1</td><td>2</td></tr><tr><th>Grupo</th><td>3</td></tr><tr><td>4</td><td>5</td></tr>'
            '</tbody></table></table-wrap>'
        )
        self.assertIsNotNone(self._bottom(table.rows[0].cells[0]))
        for row in table.rows[1:]:
            self.assertIsNone(self._bottom(row.cells[0]))

    def test_tcborders_in_schema_order(self):
        """tcBorders antes de tcMar e vAlign (ordem de CT_TcPr), para o Word abrir o arquivo."""
        table = self._render(_table_xml(['A'], ['1']))
        tags = [c.tag for c in table.rows[0].cells[0]._element.find(qn('w:tcPr'))]
        border = tags.index(qn('w:tcBorders'))
        for later in ('w:tcMar', 'w:vAlign'):
            if qn(later) in tags:
                self.assertLess(border, tags.index(qn(later)))


_TH = '<th>{}</th>'
_TD = '<td>{}</td>'


def _table_xml(head, body):
    thead = f'<thead><tr>{"".join(_TH.format(h) for h in head)}</tr></thead>' if head is not None else ''
    return (f'<table-wrap id="t1"><label>Table 1</label><caption><title>T</title></caption><table>{thead}'
            f'<tbody><tr>{"".join(_TD.format(c) for c in body)}</tr></tbody></table></table-wrap>')


class TestTableColumnCount(unittest.TestCase):
    """Número de colunas = o maior entre cabeçalho e corpo (#1371)."""

    def test_ncols_is_widest_of_header_and_body(self):
        """
        old: test_table.py TestDetermineNumColsHeaderBodyMismatch.test_body_wider_than_header_uses_body_width
        old: test_table.py TestDetermineNumColsHeaderBodyMismatch.test_header_wider_than_body_uses_header_width
        old: test_table.py TestDetermineNumColsHeaderBodyMismatch.test_no_spans_falls_back_to_widest_of_headers_and_rows
        """
        cases = (
            (['c0', 'c1'], ['c0', 'c1', 'c2'], 3),
            (['c0', 'c1', 'c2', 'c3'], ['c0', 'c1'], 4),
            (None, ['A', 'B', 'C'], 3),  # sem <thead>: só <tr> soltos
        )
        for head, body, expected in cases:
            with self.subTest(head=head, body=body):
                (block,) = [b for b in _sec(_table_xml(head, body)) if b['type'] == 'table']
                self.assertEqual(block['ncols'], expected)


class TestTableHeaderBodyMismatch(unittest.TestCase):
    """Tabela com thead de 2 colunas e tbody de 3 (sem colspan), como no corpus real (#1371)."""

    def _render(self):
        state = _state()
        blocks = place(_sec(_table_xml(['', 'H1'], ['row-label', 'A', 'B'])), state.page, state.assets)
        render_blocks(state, blocks)
        return state.doc

    def test_does_not_raise(self):
        """old: test_table.py TestAddTableHeaderBodyColumnMismatch.test_does_not_raise"""
        self.assertEqual(len(self._render().tables), 1)

    def test_table_has_enough_columns_for_body(self):
        """old: test_table.py TestAddTableHeaderBodyColumnMismatch.test_table_has_enough_columns_for_body"""
        table = self._render().tables[0]
        self.assertEqual(len(table.columns), 3)
        self.assertEqual(table.rows[-1].cells[2].text, 'B')

    def test_position_without_cell_is_formatted_like_the_others(self):
        """#1380: com o estilo Normal (11pt, 10pt depois), a posição vazia triplicava a altura da linha."""
        hole = self._render().tables[0].cell(0, 2)
        p_pr = hole.paragraphs[0]._p.pPr
        spacing = p_pr.find(qn('w:spacing'))
        self.assertEqual((spacing.get(qn('w:before')), spacing.get(qn('w:after'))), ('0', '0'))
        self.assertEqual(p_pr.find(qn('w:rPr')).find(qn('w:sz')).get(qn('w:val')), '14')
        self.assertIsNotNone(hole._element.tcPr.find(qn('w:tcMar')))


# -----------------
# Texto e fórmulas (old: renderer/docx/test_text.py)
# -----------------


class TestInlineFormula(unittest.TestCase):
    """Run 'omml' entra como XML bruto no parágrafo, não como run de texto."""

    def test_formula_is_appended_as_raw_xml_not_a_run(self):
        """old: test_text.py TestAddParagraphWithSegmentsFormula.test_formula_segment_is_appended_as_raw_xml_not_a_run"""
        state = _state()
        omml = _omml()
        para = add_runs(state.doc.add_paragraph(), [{'omml': omml}], state)
        self.assertEqual(len(para.runs), 0)
        self.assertIn(omml, list(para._p))

    def test_formula_gets_paragraph_font_size_and_family(self):
        """old: test_text.py TestAddParagraphWithSegmentsFormula.test_formula_segment_gets_paragraph_font_size_and_family"""
        state = _state()
        omml = _omml()
        paragraph(state, {'type': 'paragraph', 'role': 'body', 'runs': [{'omml': omml}], 'indent': 0,
                          'preserve': False})
        self.assertEqual(state.doc.paragraphs[-1].style.name, 'SCL Paragraph')
        w_rpr = omml.find(f'{{{_OMML_NS}}}r').find(f'{{{_W_NS}}}rPr')
        self.assertIsNotNone(w_rpr)
        self.assertIsNotNone(w_rpr.find(f'{{{_W_NS}}}sz'))
        self.assertEqual(w_rpr.find(f'{{{_W_NS}}}rFonts').get(f'{{{_W_NS}}}ascii'), 'Noto Serif')

    def test_text_before_and_after_formula_render_as_runs(self):
        """old: test_text.py TestAddParagraphWithSegmentsFormula.test_text_segments_before_and_after_formula_still_render_as_runs"""
        state = _state()
        omml = _omml()
        para = add_runs(state.doc.add_paragraph(),
                        [{'text': 'Total biomass:'}, {'omml': omml}, {'text': ' (3)'}], state)
        self.assertEqual([r.text for r in para.runs], ['Total biomass:', ' (3)'])
        self.assertIn(omml, list(para._p))


class TestDisplayFormulaParagraphs(unittest.TestCase):
    """
    Fórmula em bloco (<disp-formula>) em parágrafo próprio "SCL Formula",
    separado do texto antes dela; fórmula inline fica no parágrafo do texto (#1385).
    A separação agora é feita na extração (bloco 'formula'); aqui o XML
    passa pela extração e pelo render.
    """

    def _render(self, body, state=None):
        state = state or _state()
        before = len(state.doc.paragraphs)
        render_blocks(state, place(_sec(body), state.page, Assets()))
        return state.doc.paragraphs[before:]

    def test_display_formula_alone_uses_formula_style(self):
        """old: test_text.py TestAddParagraphWithSegmentsFormulaStyle.test_display_formula_alone_uses_formula_style"""
        state = _state()
        formula(state, _placed({'type': 'formula', 'runs': [{'omml': _omml()}]}))
        self.assertEqual(len(state.doc.paragraphs), 1)
        self.assertEqual(state.doc.paragraphs[0].style.name, 'SCL Formula')
        added = self._render(f'<p><disp-formula>{_MATH}</disp-formula></p>')
        self.assertEqual([p.style.name for p in added], ['SCL Formula'])

    def test_text_before_display_formula_goes_to_its_own_paragraph(self):
        """
        old: test_text.py TestAddParagraphWithSegmentsFormulaStyle.test_text_before_display_formula_goes_to_its_own_paragraph

        O "(3)" é o <label> da fórmula (como no SPS) e fica no parágrafo da fórmula.
        """
        added = self._render(f'<p>Total plant biomass: <disp-formula id="e3"><label>(3)</label>{_MATH}'
                             '</disp-formula></p>')
        self.assertEqual([(p.style.name, p.text) for p in added],
                         [('SCL Paragraph', 'Total plant biomass:'), ('SCL Formula', '\t\t(3)')])
        self.assertIsNotNone(added[1]._p.find(f'{{{_OMML_NS}}}oMath'))

    def test_blank_text_before_display_formula_does_not_create_empty_paragraph(self):
        """old: test_text.py TestAddParagraphWithSegmentsFormulaStyle.test_blank_text_before_display_formula_does_not_create_empty_paragraph"""
        self.assertEqual(len(self._render(f'<p>  <disp-formula>{_MATH}</disp-formula></p>')), 1)

    def test_inline_formula_before_display_formula_is_kept(self):
        """old: test_text.py TestAddParagraphWithSegmentsFormulaStyle.test_inline_formula_before_display_formula_is_kept"""
        added = self._render(f'<p><inline-formula>{_MATH}</inline-formula><disp-formula>{_MATH}</disp-formula></p>')
        self.assertEqual([p.style.name for p in added], ['SCL Paragraph', 'SCL Formula'])
        for p in added:
            self.assertIsNotNone(p._p.find(f'{{{_OMML_NS}}}oMath'))

    def test_inline_formula_and_plain_text_keep_default_style(self):
        """
        old: test_text.py TestAddParagraphWithSegmentsFormulaStyle.test_inline_formula_keeps_text_paragraph_and_default_style
        old: test_text.py TestAddParagraphWithSegmentsFormulaStyle.test_paragraph_without_formula_keeps_default_style
        """
        for body in (f'<p>Where <inline-formula>{_MATH}</inline-formula> is the mean value.</p>',
                     '<p>Plain paragraph.</p>'):
            with self.subTest(body=body):
                added = self._render(body)
                self.assertEqual([p.style.name for p in added], ['SCL Paragraph'])

    def test_display_formula_in_reference_keeps_reference_style(self):
        """
        old: test_text.py TestAddParagraphWithSegmentsFormulaStyle.test_explicit_non_default_style_is_not_overridden

        Fórmula em bloco dentro de uma referência fica no mesmo parágrafo, no
        estilo da referência.
        """
        added = self._render(f'<ref-list><ref id="B1"><mixed-citation>x <disp-formula>{_MATH}</disp-formula>'
                             '</mixed-citation></ref></ref-list>')
        self.assertEqual(added[-1].style.name, 'SCL Paragraph Reference')
        self.assertIsNotNone(added[-1]._p.find(f'{{{_OMML_NS}}}oMath'))

    def test_formula_style_missing_from_template_falls_back_to_body_style(self):
        """
        old: test_text.py TestAddParagraphWithSegmentsFormulaStyle.test_falls_back_to_requested_style_when_formula_style_missing_from_template

        diferença intencional: a separação texto/fórmula é feita na extração
        e não depende do layout; sem "SCL Formula" no layout, o parágrafo da
        fórmula usa o estilo do corpo (SCL Paragraph) em vez de juntar texto e
        fórmula num parágrafo só.
        """
        state = _state()
        state.doc.styles['SCL Formula'].delete()
        added = self._render(f'<p>x<disp-formula>{_MATH}</disp-formula></p>', state)
        self.assertNotIn('SCL Formula', state.doc.styles)
        self.assertEqual([(p.style.name, p.text) for p in added], [('SCL Paragraph', 'x'), ('SCL Paragraph', '\t')])


class TestDisplayFormulaAlignment(unittest.TestCase):
    """Fórmula em bloco centralizada na coluna, com o número na borda direita (#1392)."""

    def test_formula_width_is_the_body_column_or_the_full_width_when_forced(self):
        page = page_config.load_page()
        block = {'type': 'formula', 'runs': [{'omml': _omml()}]}
        self.assertEqual(_placed(dict(block), page)['width'], page_layout.column_width(page))
        self.assertEqual(_placed(dict(block), page, page_config.SINGLE_COLUMN)['width'],
                         page_layout.content_width(page))

    def _render(self, block, page=None):
        state = _state(page=page)
        formula(state, _placed(block, state.page))
        paragraph = state.doc.paragraphs[-1]
        # o DOCX guarda a posição em twips: compara-se em twips
        stops = [(stop.position.twips, stop.alignment) for stop in paragraph.paragraph_format.tab_stops]
        return paragraph, stops

    def _stops(self, width, label=True):
        stops = [(Emu(width // 2).twips, WD_TAB_ALIGNMENT.CENTER)]
        return stops + [(Emu(width).twips, WD_TAB_ALIGNMENT.RIGHT)] if label else stops

    def test_formula_is_centered_and_label_goes_to_the_right_edge(self):
        width = page_layout.column_width(page_config.load_page())
        paragraph, stops = self._render({'type': 'formula', 'runs': [
            {'bookmark': 'e1'}, {'omml': _omml()}, {'text': ' (1)', 'label': True}]})
        self.assertEqual(stops, self._stops(width))
        # tabulação, fórmula, tabulação e o rótulo sem o espaço do texto corrido
        self.assertEqual(paragraph.text, '\t\t(1)')
        self.assertIsNotNone(paragraph._p.find(f'{{{_OMML_NS}}}oMath'))
        self.assertIsNotNone(paragraph._p.find(qn('w:bookmarkStart')))

    def test_formula_without_label_gets_only_the_center_tab(self):
        width = page_layout.column_width(page_config.load_page())
        paragraph, stops = self._render({'type': 'formula', 'runs': [{'omml': _omml()}]})
        self.assertEqual(stops, self._stops(width, label=False))
        self.assertEqual(paragraph.text, '\t')

    def test_one_column_page_uses_the_full_text_width(self):
        page = page_config.load_page() | {'column_count': 1}
        width = page_layout.content_width(page)
        _, stops = self._render({'type': 'formula', 'runs': [
            {'omml': _omml()}, {'text': ' (1)', 'label': True}]}, page)
        self.assertEqual(stops, self._stops(width))


# -----------------
# Página renderizada (old: test_rendered_page_layout.py)
# -----------------


def _libreoffice():
    return shutil.which('libreoffice') or shutil.which('soffice')


@unittest.skipUnless(_libreoffice() and shutil.which('pdftotext'), 'requer LibreOffice e pdftotext')
class TestRenderedPageLayout(unittest.TestCase):
    """
    O corpo começa na página 1 (quebra contínua) e a página 2 tem a
    numeração editorial (#1295/#1296); sem fpage, numeração natural (#1302).
    Só o PDF renderizado mostra isso: o .docx parece certo nos dois casos.
    """

    def _pages(self, name):
        with tempfile.TemporaryDirectory() as tmp:
            docx_path = Path(tmp) / 'out.docx'
            docx(xml_utils.get_xml_tree(str(FIXTURES_DIR / name))).save(docx_path)
            pdf = convert_docx_to_pdf(str(docx_path), _libreoffice())
            return [subprocess.run(['pdftotext', '-f', str(p), '-l', str(p), '-layout', pdf, '-'],
                                   capture_output=True, text=True, check=True).stdout for p in (1, 2)]

    def test_body_starts_page_one_with_editorial_numbering(self):
        """old: test_rendered_page_layout.py TestBodyStartsPageOneRenderedPageNumbers.test_body_starts_page_one_with_editorial_numbering"""
        page1, page2 = self._pages('a1.xml')
        self.assertIn('271 | VOL.', page1)
        self.assertIn('272 | VOL.', page2)
        self.assertIn('biodiversity', page1.lower())

    def test_body_starts_page_one_without_fpage_numbers_sheets_naturally(self):
        """old: test_rendered_page_layout.py TestBodyStartsPageOneRenderedPageNumbers.test_body_starts_page_one_without_fpage_numbers_sheets_naturally"""
        page1, page2 = self._pages('a4.xml')
        self.assertIn('1 | VOL.', page1)
        self.assertIn('2 | VOL.', page2)


if __name__ == '__main__':
    unittest.main()
