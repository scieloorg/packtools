import unittest

from lxml import etree

from packtools.sps.validation.accessibility_data import XMLAccessibilityDataValidation
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("accessibility_data")


def validate(body, sub_articles="", rules=None):
    xml = (
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="en">\n'
        f"<body>{body}</body>\n"
        f"{sub_articles}"
        "</article>"
    )
    rules = {**RULES, **(rules or {})}
    return list(XMLAccessibilityDataValidation(etree.fromstring(xml), rules).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


def titled(results, title):
    return [r for r in results if r["title"] == title]


LONG = "A detailed description of the chart, " * 5


class AltTextPresenceTest(unittest.TestCase):
    def test_graphic_with_alt_text(self):
        results = validate('<fig id="f1"><graphic xlink:href="a.jpg"><alt-text>Rainfall chart</alt-text></graphic></fig>')
        self.assertEqual([], problems(results))
        self.assertEqual(["<alt-text>", "<alt-text> length"], [r["title"] for r in results])

    def test_graphic_without_alt_text(self):
        results = problems(validate('<fig id="f1"><graphic xlink:href="a.jpg"/></fig>'))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["alt_text_exist_error_level"], result["response"])
        self.assertEqual("/article/body/fig/graphic", result["xpath"])
        self.assertEqual(2, result["line"])
        self.assertEqual(
            'Line 2: <graphic xlink:href="a.jpg"> does not have <alt-text>, '
            "a short description of the image for people who cannot see it",
            result["message"],
        )
        self.assertEqual(
            'Add inside <graphic xlink:href="a.jpg"> a short description of the image '
            "(up to 120 characters). Example: <alt-text>Bar chart of rainfall by month in 2020</alt-text>. "
            "If the image is only decorative, use <alt-text>null</alt-text>",
            result["advice"],
        )

    def test_long_desc_is_enough(self):
        results = validate(f'<graphic xlink:href="a.jpg"><long-desc>{LONG}</long-desc></graphic>')
        self.assertEqual([], problems(results))

    def test_inline_graphic_without_alt_text(self):
        results = problems(validate('<p><inline-graphic xlink:href="a.jpg"/></p>'))
        self.assertEqual(["<alt-text>"], [r["title"] for r in results])

    def test_media_does_not_require_alt_text(self):
        results = validate(
            '<media mimetype="application" mime-subtype="pdf" xlink:href="a.pdf"/>'
        )
        self.assertEqual([], results)


class CodedAlternativesTest(unittest.TestCase):
    """O <graphic> de <alternatives> de tabela/fórmula não é validado aqui."""

    def test_table_wrap_alternatives(self):
        results = validate(
            '<table-wrap id="t1"><alternatives>'
            '<graphic xlink:href="t1.svg"><alt-text>Table 1</alt-text></graphic>'
            "<table/></alternatives></table-wrap>"
        )
        self.assertEqual([], results)

    def test_formula_alternatives(self):
        for tag in ("disp-formula", "inline-formula"):
            with self.subTest(tag=tag):
                results = validate(
                    f'<p><{tag} id="e1"><alternatives>'
                    '<graphic xlink:href="e1.svg"/><tex-math>x</tex-math>'
                    f"</alternatives></{tag}></p>"
                )
                self.assertEqual([], results)

    def test_fig_alternatives_is_validated(self):
        results = problems(
            validate(
                '<fig id="f1"><alternatives><graphic xlink:href="a.svg"/>'
                '<graphic xlink:href="a.png"/></alternatives></fig>'
            )
        )
        self.assertEqual(2, len(results))

    def test_table_wrap_alternatives_without_table(self):
        # XML da revisão do #1574: sem <table>, a imagem é a única versão
        results = problems(
            validate(
                '\n<table-wrap id="t1">\n'
                " <alternatives>\n"
                '  <graphic xlink:href="table.svg"/>\n'
                " </alternatives>\n"
                "</table-wrap>\n"
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("<alt-text>", result["title"])
        self.assertEqual(RULES["alt_text_exist_error_level"], result["response"])
        self.assertEqual(5, result["line"])
        self.assertEqual("/article/body/table-wrap/alternatives/graphic", result["xpath"])
        self.assertEqual(
            'Line 5: <graphic xlink:href="table.svg"> does not have <alt-text>, '
            "a short description of the image for people who cannot see it",
            result["message"],
        )
        self.assertEqual(
            'Add inside <graphic xlink:href="table.svg"> a short description of the image '
            "(up to 120 characters). Example: <alt-text>Bar chart of rainfall by month in 2020</alt-text>. "
            "If the image is only decorative, use <alt-text>null</alt-text>",
            result["advice"],
        )

    def test_formula_alternatives_with_two_graphics(self):
        results = problems(
            validate(
                '<p><disp-formula id="e1"><alternatives>'
                '<graphic xlink:href="e1.svg"/><graphic xlink:href="e1.png"/>'
                "</alternatives></disp-formula></p>"
            )
        )
        self.assertEqual(["<alt-text>", "<alt-text>"], [r["title"] for r in results])

    def test_formula_alternatives_with_mathml(self):
        xml = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'xmlns:mml="http://www.w3.org/1998/Math/MathML" '
            'article-type="research-article" xml:lang="en"><body><p>'
            '<inline-formula><alternatives><mml:math/><graphic xlink:href="e1.svg"/>'
            "</alternatives></inline-formula></p></body></article>"
        )
        results = list(XMLAccessibilityDataValidation(etree.fromstring(xml), RULES).validate())
        self.assertEqual([], results)

    def test_graphic_of_table_wrap_without_alternatives(self):
        results = problems(validate('<table-wrap id="t1"><graphic xlink:href="t1.jpg"/></table-wrap>'))
        self.assertEqual(["<alt-text>"], [r["title"] for r in results])


class AltTextLengthTest(unittest.TestCase):
    def test_too_long(self):
        text = "x" * 121
        results = problems(validate(f'<graphic xlink:href="a.jpg"><alt-text>{text}</alt-text></graphic>'))
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["alt_text_content_error_level"], results[0]["response"])
        self.assertEqual("/article/body/graphic/alt-text", results[0]["xpath"])
        self.assertEqual(
            "Line 2: <alt-text> has 121 characters, more than the 120 allowed",
            results[0]["message"],
        )
        self.assertEqual(
            "Shorten the text of <alt-text> to up to 120 characters. If a longer description "
            "is needed, keep the short one in <alt-text> and put the detailed one in <long-desc>",
            results[0]["advice"],
        )

    def test_mixed_content_is_counted(self):
        text = "<italic>" + "x" * 100 + "</italic>" + "y" * 21
        results = problems(validate(f'<graphic xlink:href="a.jpg"><alt-text>{text}</alt-text></graphic>'))
        self.assertEqual(["<alt-text> length"], [r["title"] for r in results])
        self.assertEqual("121 characters", results[0]["got_value"])

    def test_empty(self):
        results = problems(validate('<graphic xlink:href="a.jpg"><alt-text/></graphic>'))
        self.assertEqual(1, len(results))
        self.assertEqual("Line 2: <alt-text> is empty", results[0]["message"])

    def test_max_length_from_rules(self):
        results = problems(
            validate(
                '<graphic xlink:href="a.jpg"><alt-text>Rainfall chart</alt-text></graphic>',
                rules={"alt_text_max_length": 10},
            )
        )
        self.assertEqual(1, len(results))

    def test_null_is_valid(self):
        results = validate('<graphic xlink:href="a.jpg"><alt-text>null</alt-text></graphic>')
        self.assertEqual([], problems(results))


class LongDescTest(unittest.TestCase):
    def test_too_short(self):
        results = problems(
            validate(
                '<graphic xlink:href="a.jpg"><alt-text>Chart</alt-text>'
                "<long-desc>Short</long-desc></graphic>"
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["long_desc_minimum_length_error_level"], results[0]["response"])
        self.assertEqual("/article/body/graphic/long-desc", results[0]["xpath"])
        self.assertEqual(
            "Line 2: <long-desc> has only 5 characters, but <long-desc> is for "
            "descriptions longer than 120 characters",
            results[0]["message"],
        )
        self.assertEqual(
            "Put this short description in <alt-text>, or complete <long-desc> with more details",
            results[0]["advice"],
        )

    def test_exactly_120_is_invalid_and_121_is_valid(self):
        for length, expected in ((120, 1), (121, 0)):
            with self.subTest(length=length):
                text = "x" * length
                results = problems(
                    validate(f'<graphic xlink:href="a.jpg"><long-desc>{text}</long-desc></graphic>')
                )
                self.assertEqual(expected, len(results))

    def test_more_than_one(self):
        results = problems(
            validate(
                f'<graphic xlink:href="a.jpg"><long-desc>{LONG}</long-desc>'
                f"<long-desc>{LONG}</long-desc></graphic>"
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("/article/body/graphic/long-desc[2]", results[0]["xpath"])
        self.assertEqual("/article/body/graphic/long-desc[1]", results[0]["related"][0]["xpath"])

    def test_null_alt_text_with_long_desc(self):
        results = problems(
            validate(
                f'<graphic xlink:href="a.jpg"><alt-text>null</alt-text>'
                f"<long-desc>{LONG}</long-desc></graphic>"
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["long_desc_null_incompatibility_error_level"], results[0]["response"])
        self.assertEqual("/article/body/graphic/alt-text", results[0]["xpath"])
        self.assertEqual("/article/body/graphic/long-desc", results[0]["related"][0]["xpath"])
        self.assertEqual(
            "Line 2: <alt-text>null</alt-text> indicates a decorative image, but "
            '<graphic xlink:href="a.jpg"> also has <long-desc> (line 2), which describes important content',
            results[0]["message"],
        )


class ContentTypeTest(unittest.TestCase):
    def test_valid(self):
        results = validate(
            '<graphic xlink:href="a.jpg"><alt-text content-type="machine-generated">Chart</alt-text></graphic>'
        )
        self.assertEqual([], problems(results))
        self.assertIn("@content-type", [r["title"] for r in results])

    def test_invalid(self):
        results = problems(
            validate(
                f'<graphic xlink:href="a.jpg"><long-desc content-type="ai">{LONG}</long-desc></graphic>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["content_type_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 2: In <long-desc content-type="ai">, the value "ai" of @content-type is not allowed',
            results[0]["message"],
        )
        self.assertEqual(
            'Replace "ai" with one of the allowed values: machine-generated', results[0]["advice"]
        )


class DuplicationTest(unittest.TestCase):
    def test_alt_text_repeats_label(self):
        results = problems(
            validate(
                '<fig id="f1">\n<label>Figure 1</label>\n'
                '<graphic xlink:href="a.jpg"><alt-text>Figure  1</alt-text></graphic></fig>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["alt_text_duplication_error_level"], results[0]["response"])
        self.assertEqual("/article/body/fig/label", results[0]["related"][0]["xpath"])
        self.assertEqual(
            "Line 4: The text of <alt-text> is the same as <label> (line 3)",
            results[0]["message"],
        )
        self.assertEqual(
            "<alt-text> must not repeat <label>: describe what the image or file shows, "
            "for people who cannot see or hear it",
            results[0]["advice"],
        )

    def test_long_desc_repeats_caption_title(self):
        results = problems(
            validate(
                f'<fig id="f1"><caption><title>{LONG}</title></caption>'
                f'<graphic xlink:href="a.jpg"><long-desc>{LONG}</long-desc></graphic></fig>'
            )
        )
        self.assertEqual(["<long-desc> duplication"], [r["title"] for r in results])
        self.assertEqual("/article/body/fig/caption/title", results[0]["related"][0]["xpath"])

    def test_media_own_label(self):
        results = problems(
            validate(
                '<media id="m1" mimetype="video" mime-subtype="mp4" xlink:href="a.mp4">'
                '<label>Video 1</label><alt-text>Video 1</alt-text>'
                '<xref ref-type="sec" rid="TR1"/></media>'
                '<sec sec-type="transcript" id="TR1"><p>Text</p></sec>'
            )
        )
        self.assertEqual(["<alt-text> duplication"], [r["title"] for r in results])

    def test_different_text(self):
        results = validate(
            '<fig id="f1"><label>Figure 1</label>'
            '<graphic xlink:href="a.jpg"><alt-text>Rainfall chart</alt-text></graphic></fig>'
        )
        self.assertEqual([], problems(results))


class MediaRestrictionTest(unittest.TestCase):
    def test_alt_text_in_pdf(self):
        results = problems(
            validate(
                '<media mimetype="application" mime-subtype="pdf" xlink:href="a.pdf">'
                "<alt-text>Data</alt-text></media>"
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["alt_text_media_restriction_error_level"], results[0]["response"])
        self.assertEqual("/article/body/media/alt-text", results[0]["xpath"])
        self.assertEqual("/article/body/media", results[0]["related"][0]["xpath"])
        self.assertEqual(
            'Line 2: <alt-text> is used in <media mimetype="application" mime-subtype="pdf" '
            'xlink:href="a.pdf">, but <alt-text> and <long-desc> are only used in audio and '
            "video files (video/mp4, audio/mp3)",
            results[0]["message"],
        )
        self.assertEqual(
            'Remove <alt-text> from <media mimetype="application" mime-subtype="pdf" '
            'xlink:href="a.pdf">. To describe the file, use <label> and <caption>',
            results[0]["advice"],
        )

    def test_long_desc_in_xlsx(self):
        results = problems(
            validate(
                '<media mimetype="application" mime-subtype="xlsx" xlink:href="a.xlsx">'
                f"<long-desc>{LONG}</long-desc></media>"
            )
        )
        self.assertEqual(["<long-desc> restriction for media"], [r["title"] for r in results])

    def test_video_and_audio(self):
        for mime, subtype in (("video", "mp4"), ("audio", "mp3")):
            with self.subTest(mime=mime):
                results = validate(
                    f'<media mimetype="{mime}" mime-subtype="{subtype}" xlink:href="a.{subtype}">'
                    '<alt-text>Interview</alt-text><xref ref-type="sec" rid="TR1"/></media>'
                    '<sec sec-type="transcript" id="TR1"><p>Text</p></sec>'
                )
                self.assertEqual([], problems(results))
                self.assertIn("<alt-text> restriction for media", [r["title"] for r in results])


class LocationTest(unittest.TestCase):
    def test_alt_text_in_fig(self):
        results = problems(
            validate(
                '<fig id="f1"><alt-text>Chart</alt-text>'
                '<graphic xlink:href="a.jpg"><alt-text>Chart</alt-text></graphic></fig>'
            )
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("<alt-text> location", result["title"])
        self.assertEqual(RULES["structure_error_level"], result["response"])
        self.assertEqual("/article/body/fig/alt-text", result["xpath"])
        self.assertEqual("/article/body/fig", result["related"][0]["xpath"])
        self.assertEqual(
            'Line 2: <alt-text> is inside <fig id="f1">, but it is only allowed in '
            "<graphic>, <inline-graphic>, <media>, <inline-media>",
            result["message"],
        )
        self.assertEqual(
            "Move <alt-text> into the <graphic>, <inline-graphic>, <media> or <inline-media> "
            "that it describes",
            result["advice"],
        )

    def test_long_desc_in_table_wrap(self):
        results = problems(validate(f'<table-wrap id="t1"><long-desc>{LONG}</long-desc><table/></table-wrap>'))
        self.assertEqual(["<long-desc> location"], [r["title"] for r in results])


class TranscriptTest(unittest.TestCase):
    def test_video_without_transcript(self):
        results = problems(
            validate('<media id="m1" mimetype="video" mime-subtype="mp4" xlink:href="a.mp4"/>')
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("Transcript validation", result["title"])
        self.assertEqual(RULES["transcript_error_level"], result["response"])
        self.assertEqual("/article/body/media", result["xpath"])
        self.assertEqual(
            'Line 2: <media id="m1" mimetype="video" mime-subtype="mp4" xlink:href="a.mp4"> '
            "is an audio or video file and is not linked to a transcript",
            result["message"],
        )
        self.assertEqual(
            'Add the transcript of the audio or video in a section <sec sec-type="transcript" id="TR1"> '
            'and link it inside <media id="m1" mimetype="video" mime-subtype="mp4" xlink:href="a.mp4"> '
            'with <xref ref-type="sec" rid="TR1"/>',
            result["advice"],
        )

    def test_linked_transcript(self):
        results = validate(
            '<media mimetype="audio" mime-subtype="mp3" xlink:href="a.mp3">'
            '<xref ref-type="sec" rid="TR1"/></media>'
            '<sec sec-type="transcript" id="TR1"><p>Monologue without speech.</p></sec>'
        )
        self.assertEqual([], problems(results))
        self.assertEqual(1, len(results))
        self.assertEqual("/article/body/sec", results[0]["related"][0]["xpath"])

    def test_xref_to_missing_transcript(self):
        results = problems(
            validate(
                '<media mimetype="audio" mime-subtype="mp3" xlink:href="a.mp3">'
                '<xref ref-type="sec" rid="TR1"/></media>'
                '<sec id="TR1"><p>Not a transcript.</p></sec>'
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("/article/body/media/xref", results[0]["xpath"])
        self.assertEqual(
            'Line 2: <xref ref-type="sec" rid="TR1"> refers to "TR1", but there is no '
            'transcript section <sec sec-type="transcript"> with id="TR1"',
            results[0]["message"],
        )

    def test_not_for_pdf_or_graphic(self):
        results = validate(
            '<media mimetype="application" mime-subtype="pdf" xlink:href="a.pdf"/>'
            '<graphic xlink:href="a.jpg"><alt-text>Chart</alt-text></graphic>'
        )
        self.assertEqual([], titled(results, "Transcript validation"))

    def test_media_validated_when_transcript_exists(self):
        # antes, com transcrição, o <media> passava a ser tratado como <sec>
        results = problems(
            validate(
                '<media mimetype="video" mime-subtype="mp4" xlink:href="a.mp4">'
                f'<alt-text>{"x" * 130}</alt-text><xref ref-type="sec" rid="TR1"/></media>'
                '<sec sec-type="transcript" id="TR1"><p>Text</p></sec>'
            )
        )
        self.assertEqual(["<alt-text> length"], [r["title"] for r in results])


class SpeechTest(unittest.TestCase):
    def test_speech_without_speaker(self):
        results = problems(
            validate(
                '<sec sec-type="transcript" id="TR1">'
                "<speech><speaker>Ana</speaker><p>Hello.</p></speech>"
                "<speech><p>Hi.</p></speech></sec>"
            )
        )
        self.assertEqual(1, len(results))
        self.assertEqual("/article/body/sec/speech[2]", results[0]["xpath"])
        self.assertEqual("Line 2: <speech> does not have <speaker>", results[0]["message"])
        self.assertEqual(
            "Identify who speaks by adding <speaker>Name</speaker> at the beginning of <speech>",
            results[0]["advice"],
        )

    def test_monologue_without_speech(self):
        results = validate('<sec sec-type="transcript" id="TR1"><p>Text.</p></sec>')
        self.assertEqual([], results)


class ContextTest(unittest.TestCase):
    def test_sub_article_and_nested_counted_once(self):
        results = problems(
            validate(
                "<p/>",
                sub_articles=(
                    '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
                    '<body><graphic xlink:href="a.jpg"/></body>'
                    '<sub-article id="s2" xml:lang="en">'
                    '<body><graphic xlink:href="b.jpg"/></body>'
                    "</sub-article></sub-article>"
                ),
            )
        )
        self.assertEqual(2, len(results))
        self.assertEqual(
            [("sub-article", "s1", "reviewer-report"), ("sub-article", "s2", None)],
            [(r["parent"], r["parent_id"], r["parent_article_type"]) for r in results],
        )
        self.assertEqual(
            "/article/sub-article/sub-article/body/graphic", results[1]["xpath"]
        )

    def test_rules_are_not_changed(self):
        rules = {"alt_text_max_length": 10}
        validate('<graphic xlink:href="a.jpg"/>', rules=rules)
        self.assertEqual({"alt_text_max_length": 10}, rules)


if __name__ == "__main__":
    unittest.main()

