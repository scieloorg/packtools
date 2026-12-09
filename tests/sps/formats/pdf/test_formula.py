import unittest
from unittest import mock

from lxml import etree

from packtools.sps.formats.pdf.extract import formula

_MML_NS = 'http://www.w3.org/1998/Math/MathML'


def _mathml(body):
    return etree.fromstring(f'<math xmlns="{_MML_NS}">{body}</math>')


class TestNormalizeEmptyBaseSuperscripts(unittest.TestCase):
    """
    Regression for issue #1352: a5.xml's real MathML represents "x1^0.5"
    as <msub>x,1</msub> followed by a *separate* <msup> with an empty
    <mrow/> base, relying on visual adjacency - a literal conversion of
    that shape renders as a visible empty box glyph in Word/LibreOffice
    (confirmed by rendering a real PDF before this fix existed).
    """

    def test_merges_empty_base_msup_with_preceding_sibling(self):
        math = _mathml(
            '<msub><mi>x</mi><mn>1</mn></msub>'
            '<msup><mrow/><mrow><mn>0.5</mn></mrow></msup>'
        )
        result = formula.normalize_empty_base_superscripts(math)
        # The msub is no longer a direct sibling of msup - it's now msup's
        # own base (first child), and the empty mrow placeholder is gone.
        top_level_tags = [etree.QName(c).localname for c in result]
        self.assertEqual(top_level_tags, ['msup'])
        msup = result[0]
        self.assertEqual(etree.QName(msup[0]).localname, 'msub')
        self.assertEqual(''.join(msup[1].itertext()), '0.5')

    def test_leaves_normal_msup_untouched(self):
        math = _mathml('<msup><mi>x</mi><mn>2</mn></msup>')
        result = formula.normalize_empty_base_superscripts(math)
        msup = result[0]
        self.assertEqual(etree.QName(msup[0]).localname, 'mi')
        self.assertEqual(msup[0].text, 'x')

    def test_msup_with_no_preceding_sibling_is_left_untouched(self):
        # No element to merge with - left as-is (still produces an empty
        # box if converted, but that's an edge case out of this phase's
        # scope: not seen in the real corpus).
        math = _mathml('<msup><mrow/><mrow><mn>0.5</mn></mrow></msup>')
        result = formula.normalize_empty_base_superscripts(math)
        msup = result[0]
        self.assertEqual(etree.QName(msup[0]).localname, 'mrow')
        self.assertEqual(len(msup[0]), 0)

    def test_does_not_mutate_the_input_element(self):
        math = _mathml(
            '<msub><mi>x</mi><mn>1</mn></msub>'
            '<msup><mrow/><mrow><mn>0.5</mn></mrow></msup>'
        )
        original_tags = [etree.QName(c).localname for c in math]
        formula.normalize_empty_base_superscripts(math)
        self.assertEqual([etree.QName(c).localname for c in math], original_tags)

    def test_ignores_comment_nodes_in_the_tree(self):
        # comentário tem tag não-string; etree.QName() levantaria ValueError sem o filtro
        math = _mathml('<msup><mi>x</mi><mn>2</mn></msup><!-- nota -->')
        result = formula.normalize_empty_base_superscripts(math)
        top_level_tags = [etree.QName(c).localname for c in result if isinstance(c.tag, str)]
        self.assertEqual(top_level_tags, ['msup'])

    def test_handles_multiple_occurrences_in_the_same_math_element(self):
        # Regression: iterating root.iter() while mutating the tree in the
        # same pass skipped every other match - confirmed empirically
        # while validating this fix against a5.xml's real formulas (only
        # alternating x1^0.5/x2^0.5 terms got fixed before materializing
        # the candidate list up front).
        math = _mathml(
            '<msub><mi>x</mi><mn>1</mn></msub>'
            '<msup><mrow/><mrow><mn>0.5</mn></mrow></msup>'
            '<msub><mi>x</mi><mn>2</mn></msub>'
            '<msup><mrow/><mrow><mn>0.5</mn></mrow></msup>'
        )
        result = formula.normalize_empty_base_superscripts(math)
        top_level_tags = [etree.QName(c).localname for c in result]
        self.assertEqual(top_level_tags, ['msup', 'msup'])
        for msup in result:
            self.assertEqual(etree.QName(msup[0]).localname, 'msub')


def _shape(element):
    """``<msub><mi>x</mi><mn>1</mn></msub>`` -> ``('msub', ['mi:x', 'mn:1'])``."""
    name = etree.QName(element).localname
    if len(element) == 0:
        return f'{name}:{(element.text or "").strip()}'
    return (name, [_shape(child) for child in element])


class TestNormalizeEmptyBaseSubscripts(unittest.TestCase):
    """``<msub>`` de base vazia: o LibreOffice desenhava "❑" no lugar da base (#1495)."""

    _M = f'{{{formula._OMML_NS}}}'

    def _normalized(self, body):
        math = formula.detached_copy(_mathml(body))
        return _shape(formula.normalize_empty_base_subscripts(math))

    def _empty_boxes(self, body):
        omml = formula.mathml_to_omml(_mathml(body))
        return [
            etree.QName(el).localname
            for el in omml.iter(f'{self._M}e', f'{self._M}sub', f'{self._M}sup')
            if not ''.join(el.itertext()).strip()
        ]

    def test_subscript_of_a_subscript_loses_the_empty_level(self):
        # ψ̃ com índice {}_{m,g,j} é ψ̃_{m,g,j} (bjrs-v14n1-09-e3014, Eq. 6)
        self.assertEqual(
            self._normalized(
                '<msub><mi>ψ</mi>'
                '<msub><mrow/><mrow><mi>m</mi><mo>,</mo><mi>g</mi></mrow></msub></msub>'
            ),
            ('math', [('msub', ['mi:ψ', ('mrow', ['mi:m', 'mo:,', 'mi:g'])])]),
        )

    def test_subscript_wrapped_in_mrow_loses_the_empty_level(self):
        # ρ com índice {}_i em <mrow> e expoente "pro" (lajss-23-10-e9196)
        self.assertEqual(
            self._normalized(
                '<msubsup><mi>ρ</mi><mrow><msub><mrow/><mi>i</mi></msub></mrow>'
                '<mi>p</mi></msubsup>'
            ),
            ('math', [('msubsup', ['mi:ρ', 'mi:i', 'mi:p'])]),
        )

    def test_superscript_position_keeps_the_level(self):
        # índice dentro do expoente: tirar o nível mudaria a posição
        body = '<msup><mi>x</mi><msub><mrow/><mi>i</mi></msub></msup>'
        self.assertEqual(
            self._normalized(body),
            ('math', [('msup', ['mi:x', ('msub', ['mtext:\u200b', 'mi:i'])])]),
        )

    def test_previous_element_in_the_row_becomes_the_base(self):
        # σ_{yy} seguido de {}_e (lajss-23-1-e8774)
        self.assertEqual(
            self._normalized(
                '<mn>2</mn><msub><mi>σ</mi><mi>y</mi></msub>'
                '<msub><mrow/><mi>e</mi></msub><mo>+</mo>'
            ),
            ('math', ['mn:2', ('msub', [('msub', ['mi:σ', 'mi:y']), 'mi:e']), 'mo:+']),
        )

    def test_previous_sibling_outside_a_row_is_not_taken(self):
        # no expoente de <msup>, o irmão anterior é a base do <msup>
        body = '<msup><mi>x</mi><msub><mrow/><mi>i</mi></msub></msup>'
        self.assertEqual(
            self._normalized(body),
            ('math', [('msup', ['mi:x', ('msub', ['mtext:\u200b', 'mi:i'])])]),
        )

    def test_without_previous_element_the_base_is_invisible(self):
        # base de <msup> (lajss-23-1-e8774) e de <mover> (bjrs-v14n1-09-e3014)
        for body, outer in (
            ('<msup><mrow><msub><mrow/><mi>e</mi></msub></mrow><mn>2</mn></msup>', 'msup'),
            ('<mover><msub><mrow/><mi>j</mi></msub><mo>^</mo></mover>', 'mover'),
        ):
            with self.subTest(outer=outer):
                result = formula.normalize_empty_base_subscripts(
                    formula.detached_copy(_mathml(body))
                )
                msub = next(el for el in result.iter() if etree.QName(el).localname == 'msub')
                self.assertEqual(_shape(msub[0]), 'mtext:\u200b')

    def test_handles_multiple_occurrences_in_the_same_row(self):
        self.assertEqual(
            self._normalized(
                '<mi>a</mi><msub><mrow/><mi>e</mi></msub>'
                '<mi>b</mi><msub><mrow/><mi>e</mi></msub>'
            ),
            ('math', [('msub', ['mi:a', 'mi:e']), ('msub', ['mi:b', 'mi:e'])]),
        )

    def test_converted_subscript_of_a_subscript_has_no_empty_box(self):
        self.assertEqual(
            self._empty_boxes(
                '<msub><mi>ψ</mi><msub><mrow/><mi>j</mi></msub></msub>'
            ),
            [],
        )

    def test_converted_subscript_without_previous_element_has_no_empty_box(self):
        self.assertEqual(
            self._empty_boxes(
                '<msup><mrow><msub><mrow/><mi>e</mi></msub></mrow><mn>2</mn></msup>'
            ),
            [],
        )

    def test_converted_subscript_after_an_element_has_no_empty_box(self):
        self.assertEqual(
            self._empty_boxes('<mi>σ</mi><msub><mrow/><mi>e</mi></msub>'),
            [],
        )


class TestNormalizeMultiscripts(unittest.TestCase):
    """
    <mmultiscripts>: o mathml2omml gera <m:sPre> com uma caixa em cada
    posição vazia e perde os índices à direita ("k² = □□" no lugar de
    "k² = k_x² + k_y² + k_z²", rbef-48-e20250547).
    """

    def _shape(self, element):
        name = etree.QName(element).localname
        children = [c for c in element if isinstance(c.tag, str)]
        if not children:
            return name if not (element.text or '').strip() else f'{name}:{element.text.strip()}'
        return (name, [self._shape(c) for c in children])

    def _normalized(self, body):
        return self._shape(formula.normalize_multiscripts(_mathml(body)))

    def test_postscript_pairs_keep_their_columns(self):
        self.assertEqual(
            self._normalized(
                '<mmultiscripts><mi>E</mi><mi>F</mi><mrow/><mrow/>'
                '<mrow><mn>3</mn><mo>/</mo><mn>2</mn></mrow></mmultiscripts>'
            ),
            ('math', [('msup', [('msub', ['mi:E', 'mi:F']), ('mrow', ['mn:3', 'mo:/', 'mn:2'])])]),
        )

    def test_tensor_indices_are_not_aligned(self):
        self.assertEqual(
            self._normalized(
                '<mmultiscripts><mi>T</mi><mi>i</mi><none/><none/><mi>j</mi></mmultiscripts>'
            ),
            ('math', [('msup', [('msub', ['mi:T', 'mi:i']), 'mi:j'])]),
        )

    def test_full_postscript_pair_becomes_msubsup(self):
        self.assertEqual(
            self._normalized('<mmultiscripts><mi>T</mi><mi>i</mi><mi>j</mi></mmultiscripts>'),
            ('math', [('msubsup', ['mi:T', 'mi:i', 'mi:j'])]),
        )

    def test_prescript_pairs_keep_their_columns(self):
        self.assertEqual(
            self._normalized(
                '<mmultiscripts><mi>T</mi><mprescripts/>'
                '<none/><mi>j</mi><mi>i</mi><none/></mmultiscripts>'
            ),
            ('math', [('mmultiscripts', [
                ('mmultiscripts', ['mi:T', 'mprescripts', 'mi:i', 'mtext']),
                'mprescripts', 'mtext', 'mi:j',
            ])]),
        )

    def test_only_subscript_becomes_msub(self):
        self.assertEqual(
            self._normalized('<mmultiscripts><mi>a</mi><mi>i</mi><none/></mmultiscripts>'),
            ('math', [('msub', ['mi:a', 'mi:i'])]),
        )

    def test_empty_prescript_slot_gets_empty_text(self):
        # ¹⁵C: <none/> virava uma caixa à esquerda do C (ni-24-02-e250114)
        self.assertEqual(
            self._normalized('<mmultiscripts><mi>C</mi><mprescripts/><none/><mn>15</mn></mmultiscripts>'),
            ('math', [('mmultiscripts', ['mi:C', 'mprescripts', 'mtext', 'mn:15'])]),
        )

    def test_full_prescripts_are_kept(self):
        self.assertEqual(
            self._normalized('<mmultiscripts><mi>X</mi><mprescripts/><mi>c</mi><mi>i</mi></mmultiscripts>'),
            ('math', [('mmultiscripts', ['mi:X', 'mprescripts', 'mi:c', 'mi:i'])]),
        )

    def test_prescript_of_empty_base_goes_to_the_previous_element(self):
        # "p" seguido de base vazia com índice à esquerda "f" é p_f (lajss-23-9-e9098)
        self.assertEqual(
            self._normalized(
                '<mi>α</mi><mi>p</mi>'
                '<mmultiscripts><mrow/><mprescripts/><mi>f</mi><none/></mmultiscripts>'
            ),
            ('math', ['mi:α', ('msub', ['mi:p', 'mi:f'])]),
        )

    def test_converted_formula_keeps_the_postscripts(self):
        math = _mathml(
            '<msup><mi>k</mi><mn>2</mn></msup><mo>=</mo>'
            '<mmultiscripts><mi>k</mi><mi>x</mi><mrow/><mrow/><mn>2</mn></mmultiscripts>'
        )
        omml = formula.mathml_to_omml(math)
        m = formula._OMML_NS
        self.assertIsNone(omml.find(f'.//{{{m}}}sPre'))
        self.assertIsNotNone(omml.find(f'.//{{{m}}}sSup/{{{m}}}e/{{{m}}}sSub'))
        self.assertEqual(''.join(omml.itertext()), 'k2=kx2')


class TestMathmlToOmml(unittest.TestCase):

    def test_converts_simple_expression_to_omath(self):
        math = _mathml('<mi>Y</mi><mo>=</mo><mn>1</mn>')
        omml = formula.mathml_to_omml(math)
        self.assertIsNotNone(omml)
        self.assertEqual(etree.QName(omml).localname, 'oMath')
        text = ''.join(omml.itertext())
        self.assertIn('Y', text)
        self.assertIn('1', text)

    def test_applies_empty_base_superscript_normalization(self):
        math = _mathml(
            '<msub><mi>x</mi><mn>1</mn></msub>'
            '<msup><mrow/><mrow><mn>0.5</mn></mrow></msup>'
        )
        omml = formula.mathml_to_omml(math)
        self.assertIsNotNone(omml)
        omml_str = etree.tostring(omml, encoding='unicode')
        # A leftover empty base would show up as an <m:e/> with no
        # children right before the superscript's own <m:sup> - assert
        # there's no completely empty <m:e></m:e> anywhere in the output.
        self.assertNotIn('<m:e></m:e>', omml_str)
        self.assertNotIn('<m:e/>', omml_str)

    def test_returns_none_for_unsupported_construct(self):
        # mathml2omml raises NotImplementedError para tag desconhecida; deve virar None, não propagar
        math = _mathml('<not-a-real-mathml-tag/>')
        self.assertIsNone(formula.mathml_to_omml(math))

    def test_logs_the_formula_that_falls_back_to_text(self):
        disp = etree.fromstring(
            f'<disp-formula id="e7"><math xmlns="{_MML_NS}"><not-a-real-mathml-tag/></math></disp-formula>'
        )
        with self.assertLogs(formula.logger, level='WARNING') as logs:
            self.assertIsNone(formula.mathml_to_omml(disp[0]))
        self.assertIn('e7', logs.output[0])
        self.assertIn('NotImplementedError', logs.output[0])

    def test_logs_invalid_omml_from_the_converter(self):
        math = _mathml('<mi>Y</mi>')
        with mock.patch.object(formula.mathml2omml, 'convert', return_value='<m:oMath><m:r></m:oMath>'):
            with self.assertLogs(formula.logger, level='WARNING') as logs:
                self.assertIsNone(formula.mathml_to_omml(math))
        self.assertIn('OMML inválido', logs.output[0])
        self.assertIn('sem id', logs.output[0])

    def test_does_not_abort_when_the_tree_contains_a_comment_node(self):
        math = _mathml('<mi>Y</mi><mo>=</mo><mn>1</mn><!-- nota -->')
        omml = formula.mathml_to_omml(math)
        self.assertIsNotNone(omml)

    def test_ignores_the_math_elements_own_tail_text(self):
        # texto após </math> no XML original vira .tail; não pode entrar na conversão
        container = etree.fromstring(
            f'<container xmlns="{_MML_NS}"><math><mi>Y</mi></math>, resto do texto</container>'
        )
        math = container[0]
        omml = formula.mathml_to_omml(math)
        self.assertIsNotNone(omml)

    def test_normalizes_plain_style_runs_from_mo_operators_in_table_rows(self):
        # <mo>+</mo> como último filho de <mtd> gera m:sty val="p"; o
        # LibreOffice não quebra a linha entre linhas de m:m/m:eqArr quando
        # o último run da linha tem esse estilo (glyph corrompido, linha
        # seguinte gruda na mesma linha e estoura a coluna)
        math = _mathml(
            '<mtable>'
            '<mtr><mtd><mi>a</mi><mo>+</mo></mtd></mtr>'
            '<mtr><mtd><mi>b</mi></mtd></mtr>'
            '</mtable>'
        )
        omml = formula.mathml_to_omml(math)
        self.assertIsNotNone(omml)
        omml_str = etree.tostring(omml, encoding='unicode')
        self.assertNotIn('m:val="p"', omml_str)


class TestFillEmptyMatrixCells(unittest.TestCase):
    """Célula vazia de matriz: o LibreOffice a descartava e a matriz saía com "¿"."""

    _M = f'{{{formula._OMML_NS}}}'

    def _cells(self, omml):
        return [
            [''.join(e.itertext()) for e in mr.findall(f'{self._M}e')]
            for mr in omml.iter(f'{self._M}mr')
        ]

    def test_empty_cell_gets_zero_width_space_in_nor_run(self):
        math = _mathml(
            '<mtable>'
            '<mtr><mtd><mi>a</mi><mo>=</mo></mtd><mtd><mi>b</mi></mtd></mtr>'
            '<mtr><mtd/><mtd><mo>+</mo><mi>c</mi></mtd></mtr>'
            '</mtable>'
        )
        omml = formula.mathml_to_omml(math)
        self.assertEqual(self._cells(omml), [['a=', 'b'], ['​', '+c']])
        run = next(r for r in omml.iter(f'{self._M}r') if r.findtext(f'{self._M}t') == '​')
        self.assertIsNotNone(run.find(f'{self._M}rPr/{self._M}nor'))

    def test_cell_with_only_mspace_is_filled(self):
        """<mspace> não gera texto: a célula também seria descartada."""
        math = _mathml(
            '<mtable>'
            '<mtr><mtd><mi>a</mi></mtd><mtd><mi>b</mi></mtd></mtr>'
            '<mtr><mtd><mspace width="1em"/></mtd><mtd><mi>c</mi></mtd></mtr>'
            '</mtable>'
        )
        omml = formula.mathml_to_omml(math)
        self.assertEqual(self._cells(omml)[1][0].strip(), '​')

    def test_cells_with_text_are_untouched(self):
        math = _mathml('<mtable><mtr><mtd><mi>a</mi></mtd><mtd><mi>b</mi></mtd></mtr></mtable>')
        omml = formula.mathml_to_omml(math)
        self.assertEqual(self._cells(omml), [['a', 'b']])


class TestHideEmptyNaryLimits(unittest.TestCase):
    """Operador n-ário com um só limite: o LibreOffice desenhava "❑" no lugar do outro (#1490)."""

    _M = f'{{{formula._OMML_NS}}}'

    def _hidden(self, body):
        nary_pr = formula.mathml_to_omml(_mathml(body)).find(f'.//{self._M}naryPr')
        return [
            etree.QName(flag).localname
            for flag in nary_pr
            if etree.QName(flag).localname in ('subHide', 'supHide')
            and flag.get(f'{self._M}val') == '1'
        ]

    def test_hides_the_missing_limit(self):
        cases = {
            '<munder><mo>∑</mo><mi>i</mi></munder><mi>x</mi>': ['supHide'],
            '<mover><mo>∑</mo><mi>n</mi></mover><mi>x</mi>': ['subHide'],
            '<msub><mo>∫</mo><mi>Ω</mi></msub><mi>f</mi>': ['supHide'],
            '<msup><mo>∫</mo><mi>b</mi></msup><mi>f</mi>': ['subHide'],
        }
        for body, expected in cases.items():
            with self.subTest(body=body):
                self.assertEqual(self._hidden(body), expected)

    def test_keeps_both_limits_when_present(self):
        for body in (
            '<munderover><mo>∑</mo><mi>i</mi><mi>n</mi></munderover><mi>x</mi>',
            '<msubsup><mo>∫</mo><mi>a</mi><mi>b</mi></msubsup><mi>f</mi>',
        ):
            with self.subTest(body=body):
                self.assertEqual(self._hidden(body), [])

    def test_keeps_limit_without_text_that_draws_something(self):
        # <mfenced/> vira <m:d> sem texto: o LibreOffice desenha os parênteses
        self.assertEqual(
            self._hidden('<munder><mo>∑</mo><mfenced/></munder><mi>x</mi>'),
            ['supHide'],
        )

    def test_hide_flags_follow_schema_order_before_ctrl_pr(self):
        omml = etree.fromstring(
            f'<m:oMath xmlns:m="{formula._OMML_NS}"><m:nary>'
            '<m:naryPr><m:chr m:val="∑"/><m:ctrlPr/></m:naryPr>'
            '<m:sub/><m:sup/><m:e><m:r><m:t>x</m:t></m:r></m:e>'
            '</m:nary></m:oMath>'
        )
        nary_pr = formula._hide_empty_nary_limits(omml).find(f'.//{self._M}naryPr')
        self.assertEqual(
            [etree.QName(child).localname for child in nary_pr],
            ['chr', 'subHide', 'supHide', 'ctrlPr'],
        )

    def test_does_not_duplicate_an_existing_flag(self):
        omml = etree.fromstring(
            f'<m:oMath xmlns:m="{formula._OMML_NS}"><m:nary>'
            '<m:naryPr><m:supHide m:val="1"/></m:naryPr>'
            '<m:sub><m:r><m:t>i</m:t></m:r></m:sub><m:sup/><m:e><m:r><m:t>x</m:t></m:r></m:e>'
            '</m:nary></m:oMath>'
        )
        nary_pr = formula._hide_empty_nary_limits(omml).find(f'.//{self._M}naryPr')
        self.assertEqual(len(nary_pr.findall(f'{self._M}supHide')), 1)


class TestGroupChars(unittest.TestCase):
    """
    <mover>/<munder> com acento esticável: o mathml2omml gera <m:groupChr>
    com <m:groupChrPr> fechado por </m:groupChr>, e a fórmula caía para
    texto (a24.xml, Eq. 4 e 5: "P R t ¯").
    """

    def _over(self, char):
        return _mathml(
            '<mover accent="true">'
            '<mrow><mi>P</mi><msup><mi>R</mi><mi>t</mi></msup></mrow>'
            f'<mo stretchy="true">{char}</mo>'
            '</mover>'
        )

    def _tags(self, omml):
        return {etree.QName(e).localname for e in omml.iter() if isinstance(e.tag, str)}

    def test_closes_the_group_chr_properties(self):
        broken = (
            '<m:groupChr><m:groupChrPr><m:chr m:val="⏞"/><m:pos m:val="top"/>'
            '</m:groupChr><m:e><m:r><m:t>x</m:t></m:r></m:e></m:groupChr>'
        )
        self.assertEqual(
            formula._close_group_chr_pr(broken),
            '<m:groupChr><m:groupChrPr><m:chr m:val="⏞"/><m:pos m:val="top"/>'
            '</m:groupChrPr><m:e><m:r><m:t>x</m:t></m:r></m:e></m:groupChr>',
        )

    def test_overbar_becomes_bar_over_the_whole_base(self):
        omml = formula.mathml_to_omml(self._over('¯'))
        self.assertIsNotNone(omml)
        tags = self._tags(omml)
        self.assertIn('bar', tags)
        self.assertNotIn('groupChr', tags)
        bar = omml.find(f'.//{{{formula._OMML_NS}}}bar')
        self.assertEqual(''.join(bar.itertext()), 'PRt')

    def test_arrow_becomes_accent(self):
        omml = formula.mathml_to_omml(self._over('→'))
        self.assertIsNotNone(omml)
        char = omml.find(f'.//{{{formula._OMML_NS}}}acc/{{{formula._OMML_NS}}}accPr/{{{formula._OMML_NS}}}chr')
        self.assertEqual(char.get(f'{{{formula._OMML_NS}}}val'), '→')

    def test_small_tilde_becomes_accent_with_tilde(self):
        # com "˜" (U+02DC) o LibreOffice desenha um apóstrofo sobre a base
        omml = formula.mathml_to_omml(self._over('˜'))
        char = omml.find(f'.//{{{formula._OMML_NS}}}acc/{{{formula._OMML_NS}}}accPr/{{{formula._OMML_NS}}}chr')
        self.assertEqual(char.get(f'{{{formula._OMML_NS}}}val'), '~')

    def test_overbrace_stays_group_chr(self):
        omml = formula.mathml_to_omml(self._over('⏞'))
        self.assertIsNotNone(omml)
        tags = self._tags(omml)
        self.assertIn('groupChr', tags)
        self.assertNotIn('acc', tags)

    def test_non_stretchy_accent_becomes_accent_over_the_base(self):
        # o "̃" combinante em <m:limUpp> saía sobre um círculo pontilhado (aabc-98-02-e20250518)
        m = formula._OMML_NS
        for char, expected in (
            ('̃', 'acc'), ('^', 'acc'), ('̇', 'acc'), ('∼', 'acc'),
            ('―', 'bar'), ('-', 'bar'), ('−', 'bar'),
        ):
            with self.subTest(char=char):
                math = _mathml(
                    '<mover><msub><mi>F</mi><mi>j</mi></msub>'
                    f'<mo accent="true">{char}</mo></mover>'
                )
                omml = formula.mathml_to_omml(math)
                tags = self._tags(omml)
                self.assertIn(expected, tags)
                self.assertNotIn('limUpp', tags)

    def test_keeps_limupp_with_more_than_an_accent(self):
        math = _mathml('<mover><mo>→</mo><mtext>def</mtext></mover>')
        omml = formula.mathml_to_omml(math)
        self.assertIn('limUpp', self._tags(omml))

    def test_annotation_is_not_turned_into_accent(self):
        for body in (
            '<mover accent="false"><mi>x</mi><mo stretchy="false">−</mo></mover>',
            '<mover><mi>x</mi><mtext>−</mtext></mover>',
            '<mover accent="false"><mi>x</mi><mo stretchy="true">¯</mo></mover>',
            '<mover><mi>x</mi><mo accent="false">^</mo></mover>',
            '<mover><mi>x</mi><mo>−</mo></mover>',
            '<mover><mi>x</mi><mo>∼</mo></mover>',
            '<mover><mi>x</mi><mo>·</mo></mover>',
            '<mover><mi>x</mi><mo form="infix">^</mo></mover>',
        ):
            with self.subTest(body=body):
                tags = self._tags(formula.mathml_to_omml(_mathml(body)))
                self.assertIn('limUpp', tags)
                self.assertNotIn('bar', tags)
                self.assertNotIn('acc', tags)

    def test_dictionary_accent_without_attributes(self):
        for char, expected in (('¯', 'bar'), ('^', 'acc'), ('~', 'acc'), ('→', 'acc')):
            with self.subTest(char=char):
                math = _mathml(f'<mover><mi>x</mi><mo>{char}</mo></mover>')
                self.assertIn(expected, self._tags(formula.mathml_to_omml(math)))

    def test_mover_accent_attribute_wins_over_the_script(self):
        math = _mathml('<mover accent="true"><mi>x</mi><mtext>~</mtext></mover>')
        self.assertIn('acc', self._tags(formula.mathml_to_omml(math)))

    def test_underscript_accent_converts(self):
        math = _mathml(
            '<munder><mrow><mi>a</mi><mo>+</mo><mi>b</mi></mrow>'
            '<mo stretchy="true" accent="true">⏟</mo></munder>'
        )
        omml = formula.mathml_to_omml(math)
        self.assertIsNotNone(omml)
        pos = omml.find(f'.//{{{formula._OMML_NS}}}groupChrPr/{{{formula._OMML_NS}}}pos')
        self.assertEqual(pos.get(f'{{{formula._OMML_NS}}}val'), 'bot')


class TestNormalizePlainStyleRuns(unittest.TestCase):

    def _run_with_style(self, style_xml, text='+'):
        return etree.fromstring(
            f'<m:oMath xmlns:m="{formula._OMML_NS}">'
            f'<m:r><m:rPr>{style_xml}</m:rPr><m:t>{text}</m:t></m:r>'
            f'</m:oMath>'
        )

    def test_keeps_plain_style_on_parentheses_and_braces(self):
        # com m:nor o LibreOffice escreve "\(" e "\{" (rbp-48-e20254146: "ln \( P R R \)")
        for text in ('(', ')', '{', '}'):
            with self.subTest(text=text):
                omml = self._run_with_style('<m:sty m:val="p"/>', text)
                result_str = etree.tostring(formula._normalize_plain_style_runs(omml), encoding='unicode')
                self.assertIn('m:val="p"', result_str)
                self.assertNotIn('<m:nor/>', result_str)

    def test_still_replaces_other_brackets_and_bars(self):
        # com m:sty p o LibreOffice troca "[", "]" e "|" por um glyph inválido
        for text in ('[', ']', '|', '-'):
            with self.subTest(text=text):
                omml = self._run_with_style('<m:sty m:val="p"/>', text)
                result_str = etree.tostring(formula._normalize_plain_style_runs(omml), encoding='unicode')
                self.assertIn('<m:nor/>', result_str)

    def test_splits_text_run_around_parentheses(self):
        # <mtext> já sai do mathml2omml com m:nor (aabc-98-01-e20250190: "concentration \(mg/L\)")
        math = _mathml('<mi>C</mi><mtext> is concentration (mg/L), </mtext><mi>A</mi>')
        omml = formula.mathml_to_omml(math)
        m = formula._OMML_NS
        runs = [
            (''.join(r.itertext()), r.find(f'{{{m}}}rPr/{{{m}}}nor') is not None)
            for r in omml.iter(f'{{{m}}}r')
        ]
        self.assertEqual(
            runs,
            [
                ('C', False),
                (' is concentration ', True),
                ('(', False),
                ('mg/L', True),
                (')', False),
                (', ', True),
                ('A', False),
            ],
        )

    def test_stretchy_false_parentheses_keep_plain_style(self):
        math = _mathml(
            '<mi>ln</mi><mo stretchy="false">(</mo><mi>R</mi>'
            '<mo stretchy="false">)</mo><mo>±</mo><mn>1.96</mn>'
        )
        omml = formula.mathml_to_omml(math)
        m = formula._OMML_NS
        for run in omml.iter(f'{{{m}}}r'):
            text = ''.join(run.itertext())
            nor = run.find(f'{{{m}}}rPr/{{{m}}}nor')
            if text in ('(', ')'):
                self.assertIsNone(nor, text)
            elif text in ('ln', '±'):
                self.assertIsNotNone(nor, text)

    def test_replaces_plain_style_with_nor(self):
        omml = self._run_with_style('<m:sty m:val="p"/>')
        result = formula._normalize_plain_style_runs(omml)
        result_str = etree.tostring(result, encoding='unicode')
        self.assertNotIn('m:val="p"', result_str)
        self.assertIn('<m:nor/>', result_str)

    def test_keeps_plain_style_on_numbers(self):
        # com m:nor o LibreOffice alinha à esquerda o denominador "2" de (x+y)/2 (#1489)
        for text in ('2', '25', '1.96', '1,5', '1.000.000'):
            with self.subTest(text=text):
                omml = self._run_with_style('<m:sty m:val="p"/>', text)
                result_str = etree.tostring(formula._normalize_plain_style_runs(omml), encoding='unicode')
                self.assertIn('m:val="p"', result_str)
                self.assertNotIn('<m:nor/>', result_str)

    def test_replaces_plain_style_on_separators_without_digits(self):
        for text in ('.', ',', '2-1', '2x'):
            with self.subTest(text=text):
                omml = self._run_with_style('<m:sty m:val="p"/>', text)
                result_str = etree.tostring(formula._normalize_plain_style_runs(omml), encoding='unicode')
                self.assertIn('<m:nor/>', result_str)

    def test_fraction_denominator_number_keeps_plain_style(self):
        math = _mathml(
            '<mfrac><mrow><mi>x</mi><mo>+</mo><mi>y</mi></mrow><mn>2</mn></mfrac>'
        )
        omml = formula.mathml_to_omml(math)
        m = formula._OMML_NS
        run = omml.find(f'.//{{{m}}}den/{{{m}}}r')
        self.assertEqual(run.find(f'{{{m}}}rPr/{{{m}}}sty').get(f'{{{m}}}val'), 'p')
        self.assertIsNone(run.find(f'{{{m}}}rPr/{{{m}}}nor'))

    def test_leaves_other_styles_untouched(self):
        omml = self._run_with_style('<m:sty m:val="i"/>')
        result = formula._normalize_plain_style_runs(omml)
        result_str = etree.tostring(result, encoding='unicode')
        self.assertIn('m:val="i"', result_str)


class TestMatchParagraphFont(unittest.TestCase):

    def test_sets_size_and_font_on_every_run(self):
        math = _mathml('<mi>Y</mi><mo>=</mo><mn>1</mn>')
        omml = formula.mathml_to_omml(math)
        formula.match_paragraph_font(omml, 8.0, 'Noto Serif')

        w_ns = formula._W_NS
        runs = omml.findall(f'.//{{{formula._OMML_NS}}}r')
        self.assertGreater(len(runs), 0)
        for run in runs:
            # w:rPr é irmão de m:rPr dentro de m:r (schema CT_R), não filho dele
            w_rpr = run.find(f'{{{w_ns}}}rPr')
            self.assertIsNotNone(w_rpr)
            sz = w_rpr.find(f'{{{w_ns}}}sz')
            self.assertEqual(sz.get(f'{{{w_ns}}}val'), '16')
            rfonts = w_rpr.find(f'{{{w_ns}}}rFonts')
            self.assertEqual(rfonts.get(f'{{{w_ns}}}ascii'), 'Noto Serif')

    def test_rounds_half_point_size(self):
        omml = etree.fromstring(f'<m:oMath xmlns:m="{formula._OMML_NS}"><m:r><m:rPr/><m:t>x</m:t></m:r></m:oMath>')
        formula.match_paragraph_font(omml, 8.3, 'Arial')
        w_ns = formula._W_NS
        sz = omml.find(f'.//{{{w_ns}}}sz')
        self.assertEqual(sz.get(f'{{{w_ns}}}val'), '17')
