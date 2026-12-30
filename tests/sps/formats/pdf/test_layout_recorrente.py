"""
Layout mais recorrente no acervo e o que dele é configurável: paletas,
contraste (acessibilidade), tabela/figura no pé ou topo da página (quadros),
posição da legenda, 1ª página (faixa, alinhamento, notas no rodapé) e
cabeçalho das demais páginas.
"""

import logging
import unittest

from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

from packtools.sps.formats.pdf.assets import Assets
from packtools.sps.formats.pdf.config import customization
from packtools.sps.formats.pdf.config import page as page_config
from packtools.sps.formats.pdf.layout.placement import place

from tests.sps.formats.pdf.helpers import FIXTURES_DIR, NS, article_xml, docx, extract, xml

_SAMPLES = FIXTURES_DIR / 'customization'

LOGGER = 'packtools.sps.formats.pdf.config.customization'

_TABLE = (
    '<table-wrap id="t1"><label>Tabela 1</label><caption><title>T</title></caption><table>'
    '<thead><tr><th>A</th><th>B</th></tr></thead>'
    '<tbody><tr><td>1</td><td>2</td></tr></tbody></table>'
    '<table-wrap-foot><fn id="tn1"><p>Nota</p></fn></table-wrap-foot></table-wrap>'
)
_PARA = '<p>' + 'Texto do corpo do artigo. ' * 30 + '</p>'

_FRONT = (
    '<article-id pub-id-type="doi">10.1590/xyz</article-id>'
    '<article-categories><subj-group subj-group-type="heading"><subject>Artigo</subject>'
    '</subj-group></article-categories>'
    '<title-group><article-title>Título do artigo</article-title></title-group>'
    '<contrib-group><contrib contrib-type="author"><name><surname>Silva</surname>'
    '<given-names>Ana</given-names></name><xref ref-type="aff" rid="aff1">1</xref></contrib>'
    '</contrib-group>'
    '<aff id="aff1"><label>1</label><institution content-type="orgname">Universidade X</institution>'
    '<country country="BR">Brasil</country></aff>'
)


def _contrast(a, b):
    return customization.contrast(a.lstrip('#').upper(), b.lstrip('#').upper())


class TestPalettes(unittest.TestCase):
    def test_default_is_neutral_black_and_gray(self):
        colors = customization.load()['colors']
        self.assertEqual(colors['text'], '000000')
        self.assertEqual(colors['primary'], '000000')
        self.assertEqual(colors['secondary'], '4D4D4D')
        self.assertEqual(customization.load()['palette'], 'neutra')

    def test_every_palette_passes_contrast(self):
        # ACESSIBILIDADE: texto 4.5:1 sobre branco e sobre os fundos; réguas 3:1
        for name in customization.palette_names():
            with self.subTest(palette=name):
                self._assert_contrast(customization.palette_colors(name))

    def test_beige_samples_load_without_warnings(self):
        """
        Amostras em tons de bege (tests/fixtures/pdf/customization): cores
        em hex sobre a paleta neutra, só para visualizar; não são paletas
        do pacote.
        """
        for path in sorted(_SAMPLES.glob('bege_*.json')):
            with self.subTest(sample=path.stem):
                with self.assertNoLogs(LOGGER, logging.WARNING):
                    custom = customization.load(str(path))
                self._assert_contrast(custom['colors'])
                self.assertEqual(custom['first_page']['header_style'], 'band')

    def _assert_contrast(self, colors):
        for key in ('text', 'primary', 'secondary', 'accent'):
            self.assertGreaterEqual(_contrast(colors[key], 'FFFFFF'), 4.5, key)
        for key in ('rules', 'page_rules'):
            self.assertGreaterEqual(_contrast(colors[key], 'FFFFFF'), 3.0, key)
        for key in ('text', 'primary', 'secondary'):
            self.assertGreaterEqual(_contrast(colors[key], colors['band_fill']), 4.5, key)
        if colors['table_header_fill']:
            self.assertGreaterEqual(_contrast(colors['text'], colors['table_header_fill']), 4.5)

    def test_explicit_hex_overrides_palette(self):
        custom = customization.load({'colors': {'primary': '#333333'}})
        self.assertEqual(custom['colors']['primary'], '333333')
        self.assertEqual(custom['colors']['band_fill'], customization.palette_colors('neutra')['band_fill'])

    def test_unknown_palette_falls_back_to_default(self):
        with self.assertLogs(LOGGER, logging.WARNING):
            custom = customization.load({'palette': 'roxa'})
        self.assertEqual(custom['palette'], 'neutra')

    def test_low_contrast_text_color_is_rejected(self):
        with self.assertLogs(LOGGER, logging.WARNING):
            custom = customization.load({'colors': {'text': '#BBBBBB'}})
        self.assertEqual(custom['colors']['text'], '000000')

    def test_dark_band_fill_is_rejected(self):
        with self.assertLogs(LOGGER, logging.WARNING):
            custom = customization.load({'colors': {'band_fill': '#555555'}})
        self.assertNotEqual(custom['colors']['band_fill'], '555555')

    def test_links_underlined_only_when_not_distinguishable(self):
        # ACESSIBILIDADE (WCAG 1.4.1): link sem sublinhado precisa de 3:1 com o texto
        self.assertFalse(customization.links_underlined(customization.load()['colors']))
        colors = customization.load({'colors': {'accent': '#1A1A1A'}})['colors']
        self.assertTrue(customization.links_underlined(colors))


class TestFloatPosition(unittest.TestCase):
    def _blocks(self, custom, body=_PARA + _TABLE + _PARA):
        page = page_config.load_page()
        return place(extract(xml(f'<sec {NS}>{body}</sec>')), page, None, custom=customization.load(custom))

    def test_table_goes_to_page_bottom_by_default(self):
        table = next(b for b in self._blocks(None) if b['type'] == 'table')
        self.assertEqual(table['float'], 'bottom')

    def test_placement_top_and_inline(self):
        for value, expected in (('top', 'top'), ('inline', None)):
            table = next(b for b in self._blocks({'tables': {'placement': value}}) if b['type'] == 'table')
            self.assertEqual(table['float'], expected)

    def test_tall_table_stays_in_flow(self):
        rows = ''.join(f'<tr><td>{i}</td><td>x</td></tr>' for i in range(200))
        body = _PARA + f'<table-wrap id="t1"><table><tbody>{rows}</tbody></table></table-wrap>'
        table = next(b for b in self._blocks(None, body) if b['type'] == 'table')
        self.assertIsNone(table['float'])

    def test_second_float_on_same_page_moves_to_top(self):
        second = _TABLE.replace('t1', 't2').replace('tn1', 'tn2')
        tables = [b for b in self._blocks(None, _PARA + _TABLE + second + _PARA) if b['type'] == 'table']
        self.assertEqual([t['float'] for t in tables], ['bottom', 'top'])


class TestFloatsAndSectionSwitches(unittest.TestCase):
    """
    Quadro numa página com quebra de seção contínua faz o LibreOffice perder
    o quadro e o texto em volta, sem aviso (revisão do PR #1687). Com
    quadros, a seção larga do fluxo abre em página nova.
    """

    def _blocks(self, body, overrides=None):
        page = page_config.load_page()
        return place(
            extract(xml(f'<sec {NS}>{body}</sec>')), page, Assets(), overrides=overrides,
            custom=customization.load(),
        )

    def test_figure_without_image_stays_in_column(self):
        fig = '<fig id="f1"><label>Figura 1</label><caption><title>F</title></caption><graphic xlink:href="nao_existe.png"/></fig>'
        (figure,) = [b for b in self._blocks(_PARA + fig + _PARA) if b['type'] == 'figure']
        self.assertEqual(figure['layout'], page_config.DOUBLE_COLUMN)
        self.assertIsNone(figure['float'])

    def _section_starts(self, custom):
        body = f'<sec><title>S</title>{_PARA}{_TABLE}{_PARA}</sec>'
        document = docx(
            article_xml(_FRONT, body=body), customization=custom,
            table_layout_overrides={'t1': page_config.SINGLE_COLUMN},
        )
        return [s.start_type for s in document.sections[2:]]

    def test_wide_section_starts_on_new_page_with_frames(self):
        # t1 forçada larga e no fluxo; o resto pode ir para quadros
        custom = {'tables': {'placement': 'inline'}}
        starts = self._section_starts(custom)
        self.assertTrue(starts)
        self.assertEqual(set(starts), {WD_SECTION.NEW_PAGE})

    def test_wide_section_continuous_without_frames(self):
        custom = {'tables': {'placement': 'inline'}, 'figures': {'placement': 'inline'}}
        starts = self._section_starts(custom)
        self.assertTrue(starts)
        self.assertEqual(set(starts), {WD_SECTION.CONTINUOUS})


class TestFloatRender(unittest.TestCase):
    def _document(self, custom=None, body=_PARA + _TABLE + _PARA):
        return docx(article_xml(_FRONT, body=f'<sec><title>S</title>{body}</sec>'), customization=custom)

    def test_frame_wraps_caption_table_and_note(self):
        document = self._document()
        body = document.element.body
        framed = [p for p in body.iter(qn('w:p')) if p.find(f"{qn('w:pPr')}/{qn('w:framePr')}") is not None]
        texts = {''.join(t.text for t in p.iter(qn('w:t'))) for p in framed}
        self.assertIn('Tabela 1. T', texts)
        self.assertIn('A', texts)  # célula
        self.assertTrue(any('Nota' in t for t in texts))
        frame = framed[0].find(f"{qn('w:pPr')}/{qn('w:framePr')}")
        self.assertEqual(frame.get(qn('w:yAlign')), 'bottom')
        # ACESSIBILIDADE: quadro (framePr), nunca caixa de texto, que gera
        # uma tag Figure vazia, sem Alt
        self.assertEqual(list(body.iter(qn('w:txbxContent'))), [])

    def test_no_page_break_before_inside_frame(self):
        body = self._document().element.body
        for p in body.iter(qn('w:p')):
            if p.find(f"{qn('w:pPr')}/{qn('w:framePr')}") is not None:
                self.assertIsNone(p.find(f"{qn('w:pPr')}/{qn('w:pageBreakBefore')}"))

    def test_inline_placement_has_no_frame(self):
        body = self._document({'tables': {'placement': 'inline'}}).element.body
        self.assertEqual(list(body.iter(qn('w:framePr'))), [])

    def test_caption_below_table(self):
        document = self._document({'tables': {'placement': 'inline', 'caption_position': 'below'}})
        body = list(document.element.body)
        table = next(i for i, e in enumerate(body) if e.tag == qn('w:tbl'))
        caption = next(
            i for i, e in enumerate(body)
            if e.tag == qn('w:p') and ''.join(t.text for t in e.iter(qn('w:t'))).startswith('Tabela 1. T')
        )
        self.assertGreater(caption, table)


class TestFirstPage(unittest.TestCase):
    def _document(self, custom=None):
        return docx(article_xml(_FRONT, body=f'<sec><title>S</title>{_PARA}</sec>'), customization=custom)

    def test_affiliation_goes_to_first_page_footer(self):
        document = self._document()
        footer = document.sections[0].first_page_footer
        self.assertIn('Universidade X', ''.join(p.text for p in footer.paragraphs))
        self.assertNotIn('Universidade X', ''.join(p.text for p in document.paragraphs))
        # e o "como citar" continua no rodapé, depois das notas
        texts = [p.text for p in footer.paragraphs]
        notes = next(i for i, t in enumerate(texts) if 'Universidade X' in t)
        cite = next(i for i, t in enumerate(texts) if 'Título do artigo' in t)
        self.assertLess(notes, cite)

    def test_affiliation_inline(self):
        document = self._document({'first_page': {'front_notes': 'inline'}})
        self.assertIn('Universidade X', ''.join(p.text for p in document.paragraphs))

    def test_title_centered(self):
        document = self._document({'first_page': {'title_align': 'center'}})
        title = next(p for p in document.paragraphs if p.text == 'Título do artigo')
        self.assertEqual(title.alignment, WD_ALIGN_PARAGRAPH.CENTER)

    def test_band_shades_first_header(self):
        document = self._document({'first_page': {'header_style': 'band'}})
        header = document.sections[0].first_page_header._element
        fills = {s.get(qn('w:fill')) for s in header.iter(qn('w:shd'))}
        self.assertIn('F0F0F0', fills)

    def test_plain_header_has_no_fill(self):
        header = self._document().sections[0].first_page_header._element
        self.assertEqual(list(header.iter(qn('w:shd'))), [])


class TestRunningHead(unittest.TestCase):
    def _document(self, custom=None):
        return docx(article_xml(_FRONT, body=f'<sec><title>S</title>{_PARA}</sec>'), customization=custom)

    def _head(self, document):
        return [p.text for p in document.sections[-1].header.paragraphs] + [
            c.text for t in document.sections[-1].header.tables for c in t.rows[0].cells
        ]

    def test_default_journal_and_article_title(self):
        head = self._head(self._document())
        self.assertIn('Revista', head)
        self.assertIn('Título do artigo', head)

    def test_none_leaves_side_empty(self):
        head = self._head(self._document({'running_head': {'left': 'none'}}))
        self.assertNotIn('Revista', head)
        self.assertIn('Título do artigo', head)

    def test_body_starts_on_new_page(self):
        from docx.enum.section import WD_SECTION
        document = self._document()
        self.assertEqual(document.sections[-1].start_type, WD_SECTION.NEW_PAGE)
