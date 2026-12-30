"""
pdf.generate: PDF de cada idioma, com segunda tentativa (espaços
compactos de tabelas e figuras) quando a conversão estoura o tempo.
"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

from packtools.sps.formats.pdf import convert, generate
from packtools.sps.formats.pdf.config import customization

from tests.sps.formats.pdf.helpers import DATA, NS, xml

_TABLE = ('<table-wrap id="t1"><label>Tabela 1</label><caption><title>T</title></caption>'
          '<table><tbody><tr><td>1</td></tr></tbody></table></table-wrap>')


def _article():
    """Artigo pt com tradução en; tabela depois de um parágrafo nos dois."""
    body = f'<sec><title>Intro</title><p>Texto.</p>{_TABLE}</sec>'
    return xml(
        f'<article {NS} xml:lang="pt" article-type="research-article"><front><article-meta/></front>'
        f'<body>{body}</body>'
        f'<sub-article article-type="translation" id="s1" xml:lang="en"><front-stub/>'
        f'<body>{body}</body></sub-article></article>'
    )


# Tabela no fluxo do texto: o espaço antes da legenda é o de block_gap.
INLINE = {'tables': {'placement': 'inline'}}


def _caption_space(docx_path, label='Tabela 1'):
    """space_before da legenda da tabela no DOCX salvo."""
    paragraph = [p for p in Document(docx_path).paragraphs if p.text.startswith(label)][0]
    return paragraph.paragraph_format.space_before


class _FakeConvert:
    """convert_docx_to_pdf falso: estoura o tempo nas chamadas pedidas e registra as chamadas."""

    def __init__(self, timeouts=()):
        self.timeouts = set(timeouts)
        self.calls = []

    def __call__(self, docx_path, binary=None, timeout=None):
        self.calls.append((docx_path, _caption_space(docx_path)))
        if len(self.calls) in self.timeouts:
            raise convert.ConversionTimeoutError(docx_path)
        pdf = str(Path(docx_path).with_suffix('.pdf'))
        Path(pdf).write_bytes(b'%PDF')
        return pdf


class TestGeneratePdfs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def _run(self, fake, custom=INLINE):
        data = {**DATA, 'customization': custom}
        with patch.object(convert, 'convert_docx_to_pdf', fake):
            return list(generate.generate_pdfs(_article(), data, self.tmp, 'artigo'))

    def test_one_pdf_per_language(self):
        results = self._run(_FakeConvert())
        self.assertEqual([r['lang'] for r in results], ['pt', 'en'])
        self.assertEqual([Path(r['pdf']).name for r in results], ['artigo.pdf', 'artigo.en.pdf'])
        self.assertFalse(any(r['compact_spacing'] for r in results))

    def test_timeout_retries_with_compact_spacing(self):
        """A 1ª conversão do principal trava: o DOCX é refeito com 8,5pt antes da tabela, e o PDF sai."""
        fake = _FakeConvert(timeouts={1})
        with self.assertLogs('packtools.sps.formats.pdf.generate', 'WARNING'):
            results = self._run(fake)
        self.assertEqual([c[1] for c in fake.calls], [Pt(14), Pt(8.5), Pt(14)])
        self.assertEqual([r['compact_spacing'] for r in results], [True, False])
        self.assertTrue(Path(results[0]['pdf']).exists())

    def test_translation_retry_keeps_its_language(self):
        """A tradução refeita continua sendo a tradução (lang en), não o principal."""
        fake = _FakeConvert(timeouts={2})
        with self.assertLogs('packtools.sps.formats.pdf.generate', 'WARNING'):
            results = self._run(fake)
        self.assertTrue(results[1]['compact_spacing'])
        self.assertEqual(fake.calls[2][0], fake.calls[1][0])
        self.assertTrue(Document(results[1]['docx']).paragraphs)
        en = Document(results[1]['docx']).core_properties.language
        self.assertTrue(en.startswith('en'), en)

    def test_second_timeout_raises(self):
        fake = _FakeConvert(timeouts={1, 2})
        with self.assertLogs('packtools.sps.formats.pdf.generate', 'WARNING'), \
                self.assertRaises(convert.ConversionTimeoutError):
            self._run(fake)

    def test_compact_spacing_overrides_customization(self):
        """Na segunda tentativa, os espaços compactos valem mesmo com outro valor na customização."""
        fake = _FakeConvert(timeouts={1})
        with self.assertLogs('packtools.sps.formats.pdf.generate', 'WARNING'):
            self._run(fake, {**INLINE, 'spacing': {'before_table_pt': 18}})
        self.assertEqual([c[1] for c in fake.calls[:2]], [Pt(18), Pt(customization.COMPACT_SPACING['before_table_pt'])])

    def test_compact_spacing_in_framed_table(self):
        """
        Tabela em quadro (placement bottom, o padrão): o afastamento do quadro
        (w:framePr/@w:vSpace, o maior entre antes e depois) também fica compacto.
        """
        spaces = []

        def fake(docx_path, binary=None, timeout=None):
            frame = Document(docx_path).element.body.find('.//' + qn('w:framePr'))
            spaces.append(int(frame.get(qn('w:vSpace'))))
            if len(spaces) == 1:
                raise convert.ConversionTimeoutError(docx_path)
            pdf = str(Path(docx_path).with_suffix('.pdf'))
            Path(pdf).write_bytes(b'%PDF')
            return pdf

        with self.assertLogs('packtools.sps.formats.pdf.generate', 'WARNING'):
            self._run(fake, custom=None)
        # twips (1/20 pt): 14pt -> 280; compactos, max(8,5; 8,5) -> 170
        self.assertEqual(spaces[:2], [280, 170])

    def test_compact_spacing_inside_ranges(self):
        for key, value in customization.COMPACT_SPACING.items():
            rule = customization.SPEC['spacing'][key]
            self.assertTrue(rule.low <= value <= rule.high, key)


if __name__ == '__main__':
    unittest.main()
