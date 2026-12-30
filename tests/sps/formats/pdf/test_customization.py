"""
Customização do PDF (config.customization e render.customize): valores
limitados a faixas, padrão quando ausente/inválido e o efeito no DOCX.
"""

import json
import tempfile
import unittest
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

from packtools.sps.formats.pdf.assets import Assets
from packtools.sps.formats.pdf.config import customization
from packtools.sps.formats.pdf.config import page as page_config
from packtools.sps.formats.pdf.layout.placement import place
from packtools.sps.formats.pdf.render import customize, styles
from packtools.sps.formats.pdf.render.blocks import FRAMED_AFTER, FRAMED_BEFORE, block_gap, render_blocks
from packtools.sps.formats.pdf.render.document import State, new_document

from tests.sps.formats.pdf.helpers import DATA, NS, docx, extract, xml

LOGGER = 'packtools.sps.formats.pdf.config.customization'


def _state(custom=None):
    """State com o layout.docx e a customização (dict cru, validado aqui), estilos já ajustados."""
    state = State(
        new_document(DATA['base_layout']), page_config.load_page(), Assets(),
        customization.load(custom),
    )
    customize.apply_to_styles(state.doc, state.custom)
    return state


def _render(state, body):
    render_blocks(state, place(extract(xml(f'<sec {NS}>{body}</sec>')), state.page, state.assets))
    return state


_TABLE = (
    '<table-wrap id="t1"><label>Table 1</label><caption><title>T</title></caption><table>'
    '<thead><tr><th>A</th><th>B</th></tr></thead>'
    '<tbody><tr><td>1</td><td>2</td></tr></tbody></table></table-wrap>'
)


class TestLoad(unittest.TestCase):
    def test_without_customization_all_defaults(self):
        custom = customization.load()
        for group, rules in customization.SPEC.items():
            if group == 'colors':
                # cores: as da paleta padrão (neutra: preto e cinzas)
                self.assertEqual(custom[group], customization.palette_colors(customization.DEFAULT_PALETTE))
                continue
            self.assertEqual(custom[group], {k: r.default for k, r in rules.items()})
        self.assertIsNone(custom['logo'])
        self.assertEqual(custom['palette'], 'neutra')

    def test_value_inside_range_is_kept(self):
        custom = customization.load({'spacing': {'before_table_pt': 18}, 'sizes': {'body_pt': 9.5}})
        self.assertEqual(custom['spacing']['before_table_pt'], 18)
        self.assertEqual(custom['sizes']['body_pt'], 9.5)

    def test_value_outside_range_goes_to_nearest_limit(self):
        with self.assertLogs(LOGGER, 'WARNING') as logs:
            custom = customization.load({'spacing': {'before_table_pt': 100, 'caption_gap_pt': -3}})
        self.assertEqual(custom['spacing']['before_table_pt'], 20)
        self.assertEqual(custom['spacing']['caption_gap_pt'], 2)
        self.assertIn('fora da faixa', logs.output[0])

    def test_wrong_type_keeps_default(self):
        with self.assertLogs(LOGGER, 'WARNING'):
            custom = customization.load({
                'spacing': {'after_table_pt': '12'},
                'page': {'default_column_count': 1.5},
                'tables': {'header_rule': 'no'},
            })
        self.assertEqual(custom['spacing']['after_table_pt'], 11)
        self.assertIsNone(custom['page']['default_column_count'])
        self.assertTrue(custom['tables']['header_rule'])

    def test_bool_is_not_a_number(self):
        with self.assertLogs(LOGGER, 'WARNING'):
            custom = customization.load({'sizes': {'body_pt': True}})
        self.assertEqual(custom['sizes']['body_pt'], 10)

    def test_unknown_option_keeps_default(self):
        with self.assertLogs(LOGGER, 'WARNING'):
            custom = customization.load({'fonts': {'text': 'Comic Sans MS'}, 'tables': {'rules': 'dotted'}})
        self.assertIsNone(custom['fonts']['text'])
        self.assertEqual(custom['tables']['rules'], 'horizontal')

    def test_unknown_group_and_key_are_ignored(self):
        with self.assertLogs(LOGGER, 'WARNING') as logs:
            custom = customization.load({'theme': {}, 'colors': {'background': '#000000'}, 'schema_version': 1})
        self.assertNotIn('theme', custom)
        self.assertNotIn('background', custom['colors'])
        self.assertEqual(len(logs.output), 2)

    def test_group_must_be_object(self):
        with self.assertLogs(LOGGER, 'WARNING'):
            custom = customization.load({'spacing': 12})
        self.assertEqual(custom['spacing']['paragraph_pt'], 5.65)

    def test_not_a_dict_nor_path(self):
        with self.assertLogs(LOGGER, 'WARNING'):
            custom = customization.load(42)
        self.assertEqual(custom['tables']['rules'], 'horizontal')

    def test_unreadable_json_keeps_defaults(self):
        """
        Arquivo ausente, sintaxe inválida, vazio ou lista: aviso no log e PDF
        no padrão, sem exceção (geração em lote; revisão do #1686).
        """
        with tempfile.TemporaryDirectory() as tmp:
            cases = {'sintaxe.json': '{"colors": {', 'vazio.json': '', 'lista.json': '[1, 2]'}
            for name, text in cases.items():
                (Path(tmp) / name).write_text(text)
            for name in [*cases, 'ausente.json']:
                with self.subTest(name), self.assertLogs(LOGGER, 'WARNING') as logs:
                    custom = customization.load(str(Path(tmp) / name))
                self.assertEqual(custom['tables']['rules'], 'horizontal')
                self.assertIn('PDF no padrão', logs.output[0])

    def test_read_json_raises_with_reason(self):
        """A CLI usa read_json para recusar o arquivo com o motivo."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'lista.json'
            path.write_text('[]')
            with self.assertRaisesRegex(ValueError, 'objeto JSON'):
                customization.read_json(path)
            with self.assertRaisesRegex(ValueError, 'não é JSON válido'):
                path.write_text('{')
                customization.read_json(path)

    def test_unknown_schema_version_warns(self):
        with self.assertLogs(LOGGER, 'WARNING') as logs:
            custom = customization.load({'schema_version': 2, 'tables': {'rules': 'grid'}})
        self.assertIn('schema_version', logs.output[0])
        self.assertEqual(custom['tables']['rules'], 'grid')

    def test_from_json_file_with_relative_logo(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'revista.json'
            path.write_text(json.dumps({'colors': {'primary': '#1a4d80'}, 'logo': {'path': 'logo.png'}}))
            custom = customization.load(str(path))
        self.assertEqual(custom['colors']['primary'], '1A4D80')
        self.assertEqual(custom['logo']['path'], str(Path(tmp) / 'logo.png'))


class TestColors(unittest.TestCase):
    def test_schema_pattern_matches_validation(self):
        """O esquema aceita o que load aceita: '#' opcional."""
        import re
        pattern = customization.json_schema()['properties']['colors']['properties']['primary']['pattern']
        for value in ('#003366', '003366'):
            self.assertTrue(re.match(pattern, value))
            self.assertEqual(customization.load({'colors': {'primary': value}})['colors']['primary'], '003366')

    def test_hex_with_or_without_hash(self):
        custom = customization.load({'colors': {'primary': '#003366', 'accent': '8B0000'}})
        self.assertEqual(custom['colors']['primary'], '003366')
        self.assertEqual(custom['colors']['accent'], '8B0000')

    def test_invalid_color_keeps_default(self):
        with self.assertLogs(LOGGER, 'WARNING'):
            custom = customization.load({'colors': {'primary': 'navy', 'rules': '#12345'}})
        # fica a cor da paleta (neutra)
        self.assertEqual(custom['colors']['primary'], '000000')
        self.assertEqual(custom['colors']['rules'], '000000')

    def test_text_color_needs_contrast_with_white(self):
        """Amarelo-claro no título não passa (PDF acessível: 4.5:1)."""
        with self.assertLogs(LOGGER, 'WARNING') as logs:
            custom = customization.load({'colors': {'primary': '#FFD700'}})
        self.assertEqual(custom['colors']['primary'], '000000')
        self.assertIn('contraste', logs.output[0])

    def test_rules_need_less_contrast_than_text(self):
        """#808080 tem 3.9:1: serve para régua (3:1), não para texto (4.5:1)."""
        self.assertAlmostEqual(customization.contrast('808080', 'FFFFFF'), 3.95, places=2)
        with self.assertLogs(LOGGER, 'WARNING'):
            custom = customization.load({'colors': {'rules': '#808080', 'accent': '#808080'}})
        self.assertEqual(custom['colors']['rules'], '808080')
        self.assertEqual(custom['colors']['accent'], '6B6B6B')

    def test_header_fill_must_keep_black_text_readable(self):
        custom = customization.load({'colors': {'table_header_fill': '#E6E6E6'}})
        self.assertEqual(custom['colors']['table_header_fill'], 'E6E6E6')
        with self.assertLogs(LOGGER, 'WARNING'):
            custom = customization.load({'colors': {'table_header_fill': '#333333'}})
        self.assertIsNone(custom['colors']['table_header_fill'])


class TestSchema(unittest.TestCase):
    def test_schema_file_is_up_to_date(self):
        """customization.schema.json é gerado de SPEC: python -m packtools.sps.formats.pdf.config.customization"""
        self.assertEqual(json.loads(customization.SCHEMA_PATH.read_text()), customization.json_schema())

    def test_every_number_has_range(self):
        schema = customization.json_schema()
        for group, rules in customization.SPEC.items():
            for key, prop in schema['properties'][group]['properties'].items():
                if prop.get('type') in ('number', 'integer'):
                    self.assertLess(prop['minimum'], prop['maximum'], f'{group}.{key}')

    def test_example_is_valid_without_warnings(self):
        example = customization.SCHEMA_PATH.with_name('customization.example.json')
        with self.assertNoLogs(LOGGER, 'WARNING'):
            custom = customization.load(str(example))
        # o exemplo deixa explícitas as cores da paleta neutra (preto e cinzas)
        self.assertEqual(custom['colors']['primary'], '000000')
        self.assertEqual(custom['colors']['secondary'], '4D4D4D')

    def test_defaults_inside_ranges(self):
        for group, rules in customization.SPEC.items():
            for key, rule in rules.items():
                if isinstance(rule, customization.Number) and rule.default is not None:
                    self.assertTrue(rule.low <= rule.default <= rule.high, f'{group}.{key}')


class TestPage(unittest.TestCase):
    def test_overrides_replace_layout_values(self):
        custom = customization.load({'page': {'page_size': 'Letter', 'left_margin_pt': 40, 'default_column_count': 1}})
        page = page_config.load_page(None, customization.page_overrides(custom))
        self.assertEqual(page['page_width'], Pt(612))
        self.assertEqual(page['page_height'], Pt(792))
        self.assertEqual(page['left_margin'], Pt(40))
        self.assertEqual(page['column_count'], 1)
        # o que não foi informado vem do default_layout.json
        self.assertEqual(page['right_margin'], page_config.load_page()['right_margin'])

    def test_no_overrides_without_customization(self):
        self.assertEqual(customization.page_overrides(customization.load()), {})


class TestStyles(unittest.TestCase):
    def test_default_keeps_layout_fonts(self):
        plain = new_document(DATA['base_layout'])
        state = _state()
        for role in ('body', 'heading2', 'table_caption', 'affiliation'):
            before, after = styles.get(plain, role), styles.get(state.doc, role)
            self.assertEqual(before.font.name, after.font.name, role)

    def test_default_is_recurrent_layout(self):
        """Padrão: corpo 10 pt, título do artigo 17 pt, texto preto e cinzas (paleta neutra)."""
        state = _state()
        self.assertEqual(styles.get(state.doc, 'body').font.size, Pt(10))
        self.assertEqual(styles.get(state.doc, 'article_title').font.size, Pt(17))
        self.assertEqual(styles.get(state.doc, 'heading2').font.size, Pt(12))
        self.assertEqual(styles.get(state.doc, 'body').font.color.rgb, RGBColor(0, 0, 0))
        self.assertEqual(styles.get(state.doc, 'affiliation').font.color.rgb, RGBColor(0x4D, 0x4D, 0x4D))

    def test_fonts_replace_each_family(self):
        state = _state({'fonts': {'text': 'Liberation Serif', 'headings': 'DejaVu Sans'}})
        self.assertEqual(styles.get(state.doc, 'body').font.name, 'Liberation Serif')
        self.assertEqual(styles.get(state.doc, 'heading2').font.name, 'DejaVu Sans')
        self.assertEqual(styles.get(state.doc, 'affiliation').font.name, 'DejaVu Sans')

    def test_body_size_scales_all_sizes(self):
        state = _state({'sizes': {'body_pt': 10}})
        self.assertEqual(styles.get(state.doc, 'body').font.size, Pt(10))
        # título do artigo: sizes.article_title_pt (padrão 17), não a escala
        self.assertEqual(styles.get(state.doc, 'article_title').font.size, Pt(17))
        # seção: body × section_title_ratio (1.2)
        self.assertEqual(styles.get(state.doc, 'heading2').font.size, Pt(12))

    def test_caption_ratio(self):
        state = _state({'sizes': {'body_pt': 10, 'caption_ratio': 0.9}})
        self.assertEqual(styles.get(state.doc, 'figure_caption').font.size, Pt(9))
        self.assertEqual(styles.get(state.doc, 'table_caption').font.size, Pt(9))

    def test_primary_color_on_titles_only(self):
        state = _state({'colors': {'primary': '#1A4D80'}})
        self.assertEqual(styles.get(state.doc, 'heading2').font.color.rgb, RGBColor(0x1A, 0x4D, 0x80))
        # o corpo fica na cor de texto (preto)
        self.assertEqual(styles.get(state.doc, 'body').font.color.rgb, RGBColor(0, 0, 0))

    def test_paragraph_space_and_indent(self):
        state = _state({'spacing': {'paragraph_pt': 0, 'paragraph_indent_pt': 0}})
        body = styles.get(state.doc, 'body').paragraph_format
        self.assertEqual(body.space_after, Pt(0))
        self.assertEqual(body.first_line_indent, Pt(0))


class TestSpacing(unittest.TestCase):
    def test_block_gap_uses_customized_values(self):
        spacing = customization.load({'spacing': {
            'before_table_pt': 10, 'after_figure_pt': 20, 'after_section_pt': 3, 'paragraph_pt': 9,
        }})['spacing']
        p, h2 = {'type': 'paragraph', 'role': 'body'}, {'type': 'heading', 'level': 2}
        self.assertEqual(block_gap(p, {'type': 'table'}, spacing), Pt(10))
        self.assertEqual(block_gap({'type': 'figure'}, p, spacing), Pt(20))
        self.assertEqual(block_gap(h2, p, spacing), Pt(3))
        self.assertEqual(block_gap(p, p, spacing), Pt(9))

    def test_block_gap_defaults(self):
        p = {'type': 'paragraph', 'role': 'body'}
        self.assertEqual(block_gap(p, {'type': 'table'}), FRAMED_BEFORE)
        self.assertEqual(block_gap({'type': 'table'}, p), FRAMED_AFTER['table'])

    def test_in_document(self):
        state = _render(_state({'spacing': {'before_table_pt': 18, 'after_table_pt': 15, 'caption_gap_pt': 3}}),
                        f'<p>Antes.</p>{_TABLE}<p>Depois.</p>')
        spaces = {p.text: p.paragraph_format for p in state.doc.paragraphs}
        self.assertEqual(spaces['Table 1. T'].space_before, Pt(18))
        self.assertEqual(spaces['Table 1. T'].space_after, Pt(3))
        self.assertEqual(spaces['Depois.'].space_before, Pt(15))


class TestTables(unittest.TestCase):
    def _table(self, custom=None):
        return _render(_state(custom), _TABLE).doc.tables[0]

    def _borders(self, table):
        return table._element.tblPr.find(qn('w:tblBorders'))

    def test_default_horizontal_rules_black(self):
        table = self._table()
        sides = [b.tag.split('}')[1] for b in self._borders(table)]
        self.assertEqual(sides, ['top', 'bottom'])
        self.assertTrue(all(b.get(qn('w:color')) == '000000' for b in self._borders(table)))

    def test_grid_in_schema_order(self):
        sides = [b.tag.split('}')[1] for b in self._borders(self._table({'tables': {'rules': 'grid'}}))]
        self.assertEqual(sides, ['top', 'left', 'bottom', 'right', 'insideH', 'insideV'])

    def test_rule_color(self):
        table = self._table({'colors': {'rules': '#1A4D80'}})
        self.assertTrue(all(b.get(qn('w:color')) == '1A4D80' for b in self._borders(table)))
        bottom = table.rows[0].cells[0]._element.find(f"{qn('w:tcPr')}/{qn('w:tcBorders')}/{qn('w:bottom')}")
        self.assertEqual(bottom.get(qn('w:color')), '1A4D80')

    def test_th_in_body_does_not_extend_header(self):
        """
        <th> no corpo (cabeçalho de linha): régua e fundo só na 1ª linha,
        a do <thead> (revisão do #1686: régua no meio, fundo na tabela toda).
        """
        body = (
            '<table-wrap id="t1"><label>Table 1</label><caption><title>T</title></caption><table>'
            '<thead><tr><th>A</th><th>B</th></tr></thead>'
            '<tbody><tr><th>x</th><td>1</td></tr><tr><th>y</th><td>2</td></tr></tbody></table></table-wrap>'
        )
        state = _render(_state({'colors': {'table_header_fill': '#E6E6E6'}}), body)
        table = state.doc.tables[0]

        def cell_pr(row, tag):
            return table.rows[row].cells[1]._element.find(f"{qn('w:tcPr')}/{qn(tag)}")

        self.assertIsNotNone(cell_pr(0, 'w:shd'))
        self.assertIsNotNone(cell_pr(0, 'w:tcBorders'))
        for row in (1, 2):
            self.assertIsNone(cell_pr(row, 'w:shd'), row)
            self.assertIsNone(cell_pr(row, 'w:tcBorders'), row)

    def test_without_header_rule(self):
        table = self._table({'tables': {'header_rule': False}})
        self.assertIsNone(table.rows[0].cells[0]._element.find(f"{qn('w:tcPr')}/{qn('w:tcBorders')}"))

    def test_header_fill_in_schema_order(self):
        table = self._table({'colors': {'table_header_fill': '#E6E6E6'}})
        tc_pr = table.rows[0].cells[0]._element.find(qn('w:tcPr'))
        self.assertEqual(tc_pr.find(qn('w:shd')).get(qn('w:fill')), 'E6E6E6')
        tags = [c.tag for c in tc_pr]
        self.assertLess(tags.index(qn('w:tcBorders')), tags.index(qn('w:shd')))
        self.assertLess(tags.index(qn('w:shd')), tags.index(qn('w:tcMar')))
        # o corpo da tabela fica sem fundo
        self.assertIsNone(table.rows[1].cells[0]._element.find(f"{qn('w:tcPr')}/{qn('w:shd')}"))

    def test_cell_size_follows_body(self):
        table = self._table({'sizes': {'body_pt': 10, 'table_cell_ratio': 0.8}})
        self.assertEqual(table.rows[1].cells[0].paragraphs[0].runs[0].font.size, Pt(8))

    def test_default_cell_size_follows_body(self):
        # 10 pt × 0.875 = 8.75, arredondado ao meio ponto (w:sz)
        self.assertEqual(self._table().rows[1].cells[0].paragraphs[0].runs[0].font.size, Pt(9))


class TestCaptionsAndLinks(unittest.TestCase):
    _FIG = '<fig id="f1"><label>Figure 1</label><caption><title>F</title></caption><graphic xlink:href="x.png"/></fig>'

    def _caption(self, custom=None):
        state = _render(_state(custom), self._FIG)
        return [p for p in state.doc.paragraphs if p.text.startswith('Figure 1')][0]

    def test_figure_caption_justified_by_default(self):
        self.assertEqual(self._caption().alignment, WD_ALIGN_PARAGRAPH.JUSTIFY)

    def test_figure_caption_centered(self):
        self.assertEqual(self._caption({'figures': {'caption_align': 'center'}}).alignment,
                         WD_ALIGN_PARAGRAPH.CENTER)

    def test_accent_color_on_links(self):
        state = _render(_state({'colors': {'accent': '#8B0000'}}),
                        '<p>Ver <ext-link ext-link-type="uri" xlink:href="https://scielo.org">SciELO</ext-link>.</p>')
        runs = {r.text: r for r in state.doc.paragraphs[0].iter_inner_content() if hasattr(r, 'text')}
        link_run = [r for p in state.doc.paragraphs for h in p.hyperlinks for r in h.runs][0]
        self.assertEqual(link_run.font.color.rgb, RGBColor(0x8B, 0, 0))
        self.assertIsNone(runs['Ver '].font.color.rgb)

    def test_links_gray_by_default(self):
        """
        Paleta neutra: link cinza (#6B6B6B), 5.3:1 com o branco e 4.7:1
        com o texto preto (> 3:1), então dispensa sublinhado (WCAG 1.4.1).
        """
        state = _render(_state(), '<p><ext-link ext-link-type="uri" xlink:href="https://scielo.org">x</ext-link></p>')
        link_run = [r for p in state.doc.paragraphs for h in p.hyperlinks for r in h.runs][0]
        self.assertEqual(link_run.font.color.rgb, RGBColor(0x6B, 0x6B, 0x6B))
        self.assertFalse(link_run.font.underline)

    def test_link_close_to_text_color_is_underlined(self):
        state = _render(_state({'colors': {'accent': '#222222'}}),
                        '<p><ext-link ext-link-type="uri" xlink:href="https://scielo.org">x</ext-link></p>')
        link_run = [r for p in state.doc.paragraphs for h in p.hyperlinks for r in h.runs][0]
        self.assertTrue(link_run.font.underline)


class TestPipeline(unittest.TestCase):
    def _root(self):
        return xml(f'<article {NS} xml:lang="pt" article-type="research-article"><front><article-meta/></front>'
                   f'<body><sec><title>Intro</title><p>Texto.</p></sec></body></article>')

    def test_invalid_logo_in_customization_does_not_stop(self):
        """Logo inválido na customização: aviso e PDF sem logo (revisão do #1686, ponto 2)."""
        with self.assertLogs('packtools.sps.formats.pdf.pipeline', 'WARNING') as logs:
            document = docx(self._root(), customization={'logo': {'path': 'x.png', 'max_width_mm': 'a'}})
        self.assertIn('PDF sem logo', logs.output[0])
        self.assertIsNotNone(document)

    def test_invalid_journal_logo_still_raises(self):
        """journal_logo (opção direta) inválido continua sendo erro, como antes."""
        with self.assertRaises(ValueError):
            docx(self._root(), journal_logo={'path': 'x.png', 'max_width_mm': 'a'})

    def test_customization_reaches_document(self):
        root = xml(f'<article {NS} xml:lang="pt" article-type="research-article"><front><article-meta/></front>'
                   f'<body><sec><title>Intro</title><p>Texto.</p></sec></body></article>')
        document = docx(root, customization={'page': {'left_margin_pt': 70}, 'colors': {'primary': '#1A4D80'}})
        self.assertEqual(document.sections[-1].left_margin, Pt(70))
        self.assertEqual(styles.get(document, 'heading2').font.color.rgb, RGBColor(0x1A, 0x4D, 0x80))


if __name__ == '__main__':
    unittest.main()
