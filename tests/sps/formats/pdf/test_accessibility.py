"""PDF acessível: o que o DOCX leva para o LibreOffice exportar o PDF com tags (render/accessibility.py)."""

import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from docx.oxml.ns import qn

from packtools.sps.formats.pdf.render import accessibility

from .helpers import article, article_xml, docx

W_LANG = qn('w:lang')
FRONT = (
    '<title-group><article-title>Título</article-title></title-group>'
    '<contrib-group>'
    '<contrib contrib-type="author"><name><surname>Silva</surname><given-names>Ana</given-names></name></contrib>'
    '<contrib contrib-type="editor"><name><surname>Lima</surname><given-names>Rui</given-names></name></contrib>'
    '<contrib contrib-type="author"><name><surname>Souza</surname><given-names>Eva</given-names></name></contrib>'
    '</contrib-group>'
    '<abstract><title>Resumo</title><p>resumo pt</p></abstract>'
    '<trans-abstract xml:lang="en"><title>Abstract</title><p>abstract en</p></trans-abstract>'
    '<kwd-group xml:lang="pt"><kwd>Acesso Aberto</kwd><kwd>China</kwd></kwd-group>'
    '<kwd-group xml:lang="en"><kwd>Open Access</kwd></kwd-group>'
)
BODY = (
    '<sec><title>Introdução</title><p>texto</p>'
    '<sec><title>Contexto</title><p>mais texto</p></sec></sec>'
    '<list list-type="bullet"><list-item><p>um</p></list-item>'
    '<list-item><p>dois</p><list list-type="order"><list-item><p>dois.um</p></list-item></list></list-item></list>'
    '<table-wrap id="t1"><label>Tabela 1</label><table>'
    '<thead><tr><th>a</th><th>b</th></tr></thead>'
    '<tbody><tr><td>1</td><td>2</td></tr></tbody></table></table-wrap>'
)


def _png(path):
    """PNG 2x2 válido."""
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    raw = b''.join(b'\x00' + b'\xff\x00\x00' * 2 for _ in range(2))
    Path(path).write_bytes(
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', struct.pack('>IIBBBBB', 2, 2, 8, 2, 0, 0, 0))
        + chunk(b'IDAT', zlib.compress(raw))
        + chunk(b'IEND', b'')
    )


def _outline_levels(document):
    """(texto, nível H) dos parágrafos com w:outlineLvl."""
    found = []
    for paragraph in document.paragraphs:
        p_pr = paragraph._p.pPr
        level = p_pr.find(qn('w:outlineLvl')) if p_pr is not None else None
        if level is not None:
            found.append((paragraph.text, int(level.get(qn('w:val'))) + 1))
    return found


def _paragraph(document, text):
    return next(p for p in document.paragraphs if p.text == text)


def _list_levels(document):
    """(texto, nível da lista) dos parágrafos com w:numPr."""
    found = []
    for paragraph in document.paragraphs:
        num_pr = paragraph._p.pPr.find(qn('w:numPr')) if paragraph._p.pPr is not None else None
        if num_pr is not None:
            ilvl = num_pr.find(qn('w:ilvl')).get(qn('w:val'))
            num_id = num_pr.find(qn('w:numId')).get(qn('w:val'))
            found.append((paragraph.text, int(ilvl) + 1, num_id))
    return found


class DocumentPropertiesTest(unittest.TestCase):
    def setUp(self):
        self.document = docx(article_xml(front=FRONT, body=BODY))

    def test_title_authors_subject_keywords_and_language(self):
        properties = self.document.core_properties
        self.assertEqual(properties.title, 'Título')
        # só autores; o editor não entra
        self.assertEqual(properties.author, 'Ana Silva; Eva Souza')
        self.assertEqual(properties.subject, 'Revista')
        # o LibreOffice separa nos espaços: dentro da palavra-chave, espaço não separável
        self.assertEqual(properties.keywords, 'Acesso Aberto, China')
        self.assertEqual(properties.language, 'pt')
        self.assertEqual(properties.comments, '')

    def test_long_values_are_kept_whole(self):
        # revisão do #1684: o python-docx recusa mais de 255 caracteres, e o PDF não era gerado
        contribs = ''.join(
            f'<contrib contrib-type="author"><name><surname>Sobrenome{i}</surname>'
            f'<given-names>Nome Composto</given-names></name></contrib>'
            for i in range(30)
        )
        keywords = ''.join(f'<kwd>palavra-chave número {i}</kwd>' for i in range(20))
        front = (
            f'<title-group><article-title>{"Título longo " * 30}</article-title></title-group>'
            f'<contrib-group>{contribs}</contrib-group><kwd-group xml:lang="pt">{keywords}</kwd-group>'
        )
        properties = docx(article_xml(front=front, body=BODY)).core_properties
        self.assertEqual(len(properties.author.split('; ')), 30)
        self.assertGreater(len(properties.author), 255)
        self.assertTrue(properties.author.endswith('Nome Composto Sobrenome29'))
        self.assertEqual(len(properties.keywords.split(', ')), 20)
        self.assertGreater(len(properties.title), 255)

    def test_document_language_is_the_default_of_the_styles(self):
        defaults = self.document.styles.element.find(qn('w:docDefaults'))
        lang = defaults.find(f"{qn('w:rPrDefault')}/{qn('w:rPr')}/{W_LANG}")
        self.assertEqual(lang.get(qn('w:val')), 'pt')

    def test_meta_keywords_follow_document_language(self):
        root = article_xml(front=FRONT, body=BODY, extra=(
            '<sub-article article-type="translation" xml:lang="en"><front-stub>'
            '<title-group><article-title>Title</article-title></title-group>'
            '</front-stub><body><p>body</p></body></sub-article>'
        ))
        self.assertEqual(article(root)['meta']['keywords'], ['Acesso Aberto', 'China'])
        self.assertEqual(article(root, 'en')['meta']['keywords'], ['Open Access'])


class HeadingLevelsTest(unittest.TestCase):
    def test_title_h1_sections_follow_hierarchy_without_skipping(self):
        document = docx(article_xml(front=FRONT, body=BODY))
        self.assertEqual(_outline_levels(document), [
            ('Título', 1),
            ('Resumo', 2),
            ('Abstract', 2),
            ('Introdução', 2),
            ('Contexto', 3),
        ])


class LanguageTest(unittest.TestCase):
    def test_abstract_in_other_language_is_marked(self):
        document = docx(article_xml(front=FRONT, body=BODY))
        paragraph = _paragraph(document, 'abstract en')
        self.assertEqual({r.get(qn('w:val')) for r in paragraph._p.iter(W_LANG)}, {'en'})
        self.assertEqual(_paragraph(document, 'Abstract')._p.find(f".//{W_LANG}").get(qn('w:val')), 'en')

    def test_body_takes_document_language(self):
        document = docx(article_xml(front=FRONT, body=BODY))
        self.assertIsNone(_paragraph(document, 'texto')._p.find(f'.//{W_LANG}'))


class SubArticleLanguageTest(unittest.TestCase):
    def test_review_in_other_language_is_marked(self):
        root = article_xml(front=FRONT, body=BODY, extra=(
            '<sub-article article-type="reviewer-report" xml:lang="en"><front-stub><title-group>'
            '<article-title>Review</article-title></title-group></front-stub>'
            '<body><p>review text</p></body></sub-article>'
            '<sub-article article-type="reviewer-report" xml:lang="pt"><front-stub><title-group>'
            '<article-title>Parecer</article-title></title-group></front-stub>'
            '<body><p>texto do parecer</p></body></sub-article>'
        ))
        langs = {b['runs'][0]['text']: b.get('lang') for b in article(root)['main'] if b.get('runs')}
        self.assertEqual((langs['Review'], langs['review text']), ('en', 'en'))
        self.assertEqual((langs['Parecer'], langs['texto do parecer']), (None, None))
        document = docx(root)
        self.assertEqual(_paragraph(document, 'review text')._p.find(f'.//{W_LANG}').get(qn('w:val')), 'en')


class ListTest(unittest.TestCase):
    def test_list_item_keeps_the_indent_of_its_style(self):
        # revisão do #1684: a numeração impunha o recuo do nível (zero) no lugar do estilo
        document = docx(article_xml(front=FRONT, body=BODY))
        body = _paragraph(document, 'texto')
        style_first_line = body.style.paragraph_format.first_line_indent
        self.assertIsNotNone(style_first_line)
        for text, depth in (('• um', 0), ('• dois', 0), ('1. dois.um', 1)):
            paragraph_format = _paragraph(document, text).paragraph_format
            self.assertEqual(paragraph_format.first_line_indent, style_first_line)
            # a lista aninhada mantém o recuo de um nível
            self.assertEqual(bool(paragraph_format.left_indent), bool(depth))

    def test_first_paragraph_of_each_item_is_a_list_item_without_drawn_marker(self):
        document = docx(article_xml(front=FRONT, body=BODY))
        self.assertEqual(_list_levels(document), [
            ('• um', 1, accessibility.LIST_NUM_ID),
            ('• dois', 1, accessibility.LIST_NUM_ID),
            ('1. dois.um', 2, accessibility.LIST_NUM_ID),
        ])
        numbering = document.part.numbering_part.element
        level = numbering.find(
            f"{qn('w:abstractNum')}[@{qn('w:abstractNumId')}='{accessibility.LIST_NUM_ID}']/{qn('w:lvl')}"
        )
        values = {child.tag: child.get(qn('w:val')) for child in level}
        self.assertEqual(values[qn('w:numFmt')], 'none')
        self.assertEqual(values[qn('w:suff')], 'nothing')
        self.assertEqual(values[qn('w:lvlText')], '')
        # a numeração é criada uma vez só
        ours = f"{qn('w:num')}[@{qn('w:numId')}='{accessibility.LIST_NUM_ID}']"
        self.assertEqual(len(numbering.findall(ours)), 1)


class TableHeaderTest(unittest.TestCase):
    def test_thead_rows_are_header_rows(self):
        document = docx(article_xml(front=FRONT, body=BODY))
        rows = document.tables[-1].rows
        self.assertIsNotNone(rows[0]._tr.trPr.find(qn('w:tblHeader')))
        self.assertTrue(rows[1]._tr.trPr is None or rows[1]._tr.trPr.find(qn('w:tblHeader')) is None)

    def test_header_row_count(self):
        def grid(nrows, headers):
            return {'nrows': nrows, 'cells': [
                {'row': row, 'col': 0, 'rowspan': span, 'colspan': 1, 'header': header}
                for row, span, header in headers
            ]}
        self.assertEqual(accessibility.header_row_count(grid(3, [(0, 1, True), (1, 1, False), (2, 1, False)])), 1)
        # cabeçalho de duas linhas (rowspan conta para as duas)
        self.assertEqual(accessibility.header_row_count(grid(3, [(0, 2, True), (2, 1, False)])), 2)
        # <th> só na primeira coluna (cabeçalho de linha) não faz linha de cabeçalho
        self.assertEqual(accessibility.header_row_count(grid(2, [(0, 1, False), (1, 1, True)])), 0)
        # tabela só de cabeçalhos: nada se repete
        self.assertEqual(accessibility.header_row_count(grid(1, [(0, 1, True)])), 0)


class AltTextTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        _png(Path(self.tmp.name) / 'f1.png')

    def tearDown(self):
        self.tmp.cleanup()

    def _descriptions(self, fig):
        document = docx(article_xml(front=FRONT, body=f'<p>texto</p>{fig}'), assets_dir=self.tmp.name)
        return [d.get('descr') for d in document.element.body.iter(qn('wp:docPr'))]

    def test_alt_text_of_the_xml(self):
        fig = ('<fig id="f1"><label>Figura 1</label><caption><title>Legenda</title></caption>'
               '<graphic xlink:href="f1.png"><alt-text>Gráfico de barras</alt-text></graphic></fig>')
        self.assertEqual(self._descriptions(fig), ['Gráfico de barras'])

    def test_without_alt_text_the_caption_describes_every_image(self):
        fig = ('<fig id="f1"><label>Figura 1</label><caption><title>Legenda</title></caption>'
               '<graphic xlink:href="f1.png"/><graphic xlink:href="f1.png"/></fig>')
        self.assertEqual(self._descriptions(fig), ['Figura 1. Legenda'] * 2)

    def test_inline_image_without_alt_text_has_no_description(self):
        # revisão do #1684: o nome do arquivo não é texto alternativo
        body = '<p>ícone <inline-graphic xlink:href="f1.png"/></p>'
        document = docx(article_xml(front=FRONT, body=body), assets_dir=self.tmp.name)
        self.assertEqual([d.get('descr') for d in document.element.body.iter(qn('wp:docPr'))], [None])

    def test_inline_image_uses_its_alt_text(self):
        body = '<p>ícone <inline-graphic xlink:href="f1.png"><alt-text>seta</alt-text></inline-graphic></p>'
        document = docx(article_xml(front=FRONT, body=body), assets_dir=self.tmp.name)
        self.assertEqual([d.get('descr') for d in document.element.body.iter(qn('wp:docPr'))], ['seta'])
