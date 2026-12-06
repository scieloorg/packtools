from unittest import TestCase
from lxml import etree

from packtools.sps.models.v2.abstract import XMLAbstracts, abstract_data


class AbstractTextWithSectionsTest(TestCase):
    """Test the text property when abstract has sections"""

    def setUp(self):
        xml = """
        <abstract xml:lang="en">
            <title>Abstract</title>
            <sec>
                <title>Objective</title>
                <p>To examine the effectiveness of day hospital attendance in prolonging independent living for elderly people.</p>
            </sec>
            <sec>
                <title>Design</title>
                <p>Systematic review of 12 controlled clinical trials (available by January 1997) comparing day hospital care with comprehensive care (five trials), domiciliary care (four trials), or no comprehensive care (three trials).</p>
            </sec>
        </abstract>
        """
        self.node = etree.fromstring(xml)
        self.abstract = abstract_data(self.node, "en")

    def test_text_property_with_sections(self):
        """Test that text property includes title and p from each section"""
        expected = "Objective To examine the effectiveness of day hospital attendance in prolonging independent living for elderly people. Design Systematic review of 12 controlled clinical trials (available by January 1997) comparing day hospital care with comprehensive care (five trials), domiciliary care (four trials), or no comprehensive care (three trials)."
        self.assertEqual(self.abstract["text"], expected)

    def test_data_contains_text_key(self):
        """Test that data dictionary contains the text key"""
        data = self.abstract
        self.assertIn("text", data)
        self.assertIsInstance(data["text"], str)

    def test_data_text_value_with_sections(self):
        """Test that data['text'] has correct value for abstract with sections"""
        expected = "Objective To examine the effectiveness of day hospital attendance in prolonging independent living for elderly people. Design Systematic review of 12 controlled clinical trials (available by January 1997) comparing day hospital care with comprehensive care (five trials), domiciliary care (four trials), or no comprehensive care (three trials)."
        self.assertEqual(self.abstract["text"], expected)


class AbstractTextWithoutSectionsTest(TestCase):
    """Test the text property when abstract has no sections"""

    def setUp(self):
        xml = """
        <abstract xml:lang="en">
            <title>Abstract</title>
            <p>To examine the effectiveness of day hospital attendance in prolonging independent living for elderly people.</p>
            <p>Systematic review of 12 controlled clinical trials (available by January 1997) comparing day hospital care with comprehensive care (five trials), domiciliary care (four trials), or no comprehensive care (three trials).</p>
        </abstract>
        """
        self.node = etree.fromstring(xml)
        self.abstract = abstract_data(self.node, "en")

    def test_text_property_without_sections(self):
        """Test that text property includes only p elements when no sections"""
        expected = "To examine the effectiveness of day hospital attendance in prolonging independent living for elderly people. Systematic review of 12 controlled clinical trials (available by January 1997) comparing day hospital care with comprehensive care (five trials), domiciliary care (four trials), or no comprehensive care (three trials)."
        self.assertEqual(self.abstract["text"], expected)

    def test_data_text_value_without_sections(self):
        """Test that data['text'] has correct value for abstract without sections"""
        expected = "To examine the effectiveness of day hospital attendance in prolonging independent living for elderly people. Systematic review of 12 controlled clinical trials (available by January 1997) comparing day hospital care with comprehensive care (five trials), domiciliary care (four trials), or no comprehensive care (three trials)."
        self.assertEqual(self.abstract["text"], expected)


class AbstractTextWithInlineTagsTest(TestCase):
    """Test the text property handles inline formatting tags correctly"""

    def setUp(self):
        xml = """
        <abstract xml:lang="en">
            <sec>
                <title>Objective</title>
                <p>To examine the <italic>effectiveness</italic> of day hospital attendance.</p>
            </sec>
            <sec>
                <title>Design</title>
                <p>Systematic review of <bold>12 controlled</bold> clinical trials.</p>
            </sec>
        </abstract>
        """
        self.node = etree.fromstring(xml)
        self.abstract = abstract_data(self.node, "en")

    def test_text_property_strips_inline_formatting(self):
        """Test that inline formatting tags are removed but text is preserved"""
        expected = "Objective To examine the effectiveness of day hospital attendance. Design Systematic review of 12 controlled clinical trials."
        self.assertEqual(self.abstract["text"], expected)


class AbstractTextEmptyTest(TestCase):
    """Test the text property with edge cases"""

    def test_empty_abstract_with_sections(self):
        """Test abstract with sections but no content"""
        xml = """
        <abstract xml:lang="en">
            <sec>
                <title></title>
                <p></p>
            </sec>
        </abstract>
        """
        node = etree.fromstring(xml)
        abstract = abstract_data(node, "en")
        self.assertEqual(abstract["text"], "")

    def test_empty_abstract_without_sections(self):
        """Test abstract without sections and no content"""
        xml = """
        <abstract xml:lang="en">
            <p></p>
        </abstract>
        """
        node = etree.fromstring(xml)
        abstract = abstract_data(node, "en")
        self.assertEqual(abstract["text"], "")

    def test_abstract_with_only_title_no_sections(self):
        """Test abstract with only title, no sections or paragraphs"""
        xml = """
        <abstract xml:lang="en">
            <title>Abstract</title>
        </abstract>
        """
        node = etree.fromstring(xml)
        abstract = abstract_data(node, "en")
        self.assertEqual(abstract["text"], "")


class AbstractTextMultipleParagraphsTest(TestCase):
    """Test the text property with multiple paragraphs in sections"""

    def test_single_paragraph_per_section(self):
        """Test with one paragraph per section (standard case)"""
        xml = """
        <abstract xml:lang="en">
            <sec>
                <title>First</title>
                <p>First paragraph.</p>
            </sec>
            <sec>
                <title>Second</title>
                <p>Second paragraph.</p>
            </sec>
        </abstract>
        """
        node = etree.fromstring(xml)
        abstract = abstract_data(node, "en")
        expected = "First First paragraph. Second Second paragraph."
        self.assertEqual(abstract["text"], expected)

    def test_section_without_title(self):
        """Test section without title but with paragraph"""
        xml = """
        <abstract xml:lang="en">
            <sec>
                <p>Only paragraph.</p>
            </sec>
        </abstract>
        """
        node = etree.fromstring(xml)
        abstract = abstract_data(node, "en")
        expected = "Only paragraph."
        self.assertEqual(abstract["text"], expected)

    def test_section_without_paragraph(self):
        """Test section with title but no paragraph"""
        xml = """
        <abstract xml:lang="en">
            <sec>
                <title>Only Title</title>
            </sec>
        </abstract>
        """
        node = etree.fromstring(xml)
        abstract = abstract_data(node, "en")
        expected = "Only Title"
        self.assertEqual(abstract["text"], expected)


class AbstractTextWithoutPWrapperTest(TestCase):
    """Regression test for scieloorg/scms-upload#1031: some legacy migrated
    XML (e.g. URY collection) has abstract text sitting directly under
    <abstract>/<trans-abstract>, not wrapped in <p> or <sec>. packtools
    never read this text, so it was silently dropped."""

    def test_text_without_p_wrapper(self):
        xml = """
        <abstract xml:lang="es">
            <title>Resumen:</title> Texto do resumo sem tag p.
        </abstract>
        """
        node = etree.fromstring(xml)
        abstract = abstract_data(node, "es")
        self.assertEqual(abstract["text"], "Texto do resumo sem tag p.")

    def test_data_text_value_without_p_wrapper(self):
        xml = """
        <trans-abstract xml:lang="en">
            <title>Abstract:</title> Abstract text without a p tag.
        </trans-abstract>
        """
        node = etree.fromstring(xml)
        abstract = abstract_data(node, "en")
        self.assertEqual(abstract["text"], "Abstract text without a p tag.")

    def test_without_p_wrapper_and_without_title(self):
        """No title to strip, entire node text is the abstract."""
        xml = """
        <abstract xml:lang="en"> Just loose text, no title, no p.</abstract>
        """
        node = etree.fromstring(xml)
        abstract = abstract_data(node, "en")
        self.assertEqual(abstract["text"], "Just loose text, no title, no p.")

    def test_only_title_still_returns_empty(self):
        """Existing behavior must be preserved: a title with no further
        loose text still yields an empty abstract text."""
        xml = """
        <abstract xml:lang="en">
            <title>Abstract</title>
        </abstract>
        """
        node = etree.fromstring(xml)
        abstract = abstract_data(node, "en")
        self.assertEqual(abstract["text"], "")


class AbstractTextLanguageTest(TestCase):
    """Test the text property with different languages"""

    def test_portuguese_abstract_with_sections(self):
        """Test Portuguese abstract with sections"""
        xml = """
        <abstract xml:lang="pt">
            <sec>
                <title>Objetivo</title>
                <p>Avaliar o efeito de intervenção educativa domiciliar.</p>
            </sec>
            <sec>
                <title>Método</title>
                <p>Ensaio Clínico Randomizado.</p>
            </sec>
        </abstract>
        """
        node = etree.fromstring(xml)
        abstract = abstract_data(node, "pt")
        expected = "Objetivo Avaliar o efeito de intervenção educativa domiciliar. Método Ensaio Clínico Randomizado."
        self.assertEqual(abstract["text"], expected)

    def test_spanish_abstract_without_sections(self):
        """Test Spanish abstract without sections"""
        xml = """
        <abstract xml:lang="es">
            <p>Evaluar el efecto de intervenciones de atención domiciliaria.</p>
            <p>Ensayo Clínico Aleatorizado.</p>
        </abstract>
        """
        node = etree.fromstring(xml)
        abstract = abstract_data(node, "es")
        expected = "Evaluar el efecto de intervenciones de atención domiciliaria. Ensayo Clínico Aleatorizado."
        self.assertEqual(abstract["text"], expected)


class XMLAbstractsTest(TestCase):
    """Contrato do scms-upload: XMLAbstracts(xmltree).get_abstracts() -> text, lang"""

    def setUp(self):
        self.xmltree = etree.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="en"><front><article-meta>'
            "<abstract><title>Abstract</title><p>Main text.</p></abstract>"
            '<trans-abstract xml:lang="es"><title>Resumen</title><p>Texto.</p></trans-abstract>'
            '<abstract abstract-type="key-points"><title>Highlights</title><p>H1</p><p>H2</p></abstract>'
            '<abstract abstract-type="graphical"><title>VA</title><p><fig id="f1"><graphic xlink:href="va.jpg"/></fig></p></abstract>'
            '<kwd-group xml:lang="en"><kwd>k1</kwd></kwd-group>'
            "</article-meta></front>"
            '<sub-article article-type="translation" xml:lang="pt"><front-stub>'
            "<abstract><title>Resumo</title><p>Texto pt.</p></abstract>"
            "</front-stub></sub-article></article>"
        )

    def test_get_abstracts_text_and_lang(self):
        items = list(XMLAbstracts(self.xmltree).get_abstracts())
        self.assertEqual(
            [(i["lang"], i["text"]) for i in items],
            [("en", "Main text."), ("es", "Texto."), ("pt", "Texto pt.")],
        )

    def test_get_abstracts_by_type(self):
        items = list(XMLAbstracts(self.xmltree).get_abstracts("key-points"))
        self.assertEqual(1, len(items))
        self.assertEqual(["H1", "H2"], [p["plain_text"] for p in items[0]["p"]])
        self.assertEqual("key-points", items[0]["abstract_type"])

        visual = list(XMLAbstracts(self.xmltree).get_abstracts("graphical"))
        self.assertEqual("va.jpg", visual[0]["graphic_href"])

    def test_data(self):
        item = next(XMLAbstracts(self.xmltree).get_abstracts())
        self.assertEqual(
            {
                "xml": '<abstract xml:lang="en">',
                "abstract_type": None,
                "lang": "en",
                "title": {"html_text": "Abstract", "plain_text": "Abstract"},
                "p": [{"lang": "en", "plain_text": "Main text.", "html_text": "Main text."}],
                "list_items": [],
                "kwds": [{"lang": "en", "plain_text": "k1", "html_text": "k1"}],
                "text": "Main text.",
                "graphic_href": None,
            },
            item,
        )
