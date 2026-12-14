import unittest

from lxml import etree

from packtools.sps.validation.media import XMLMediaValidation
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("visual_resource_base")


def validate(body, rules=None):
    xml = (
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="en">\n'
        f"<body>\n{body}</body></article>"
    )
    return list(XMLMediaValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate())


def by_title(results):
    return {r["title"]: r for r in results}


VIDEO = 'mimetype="video" mime-subtype="mp4" xlink:href="video.mp4"'


class MediaTest(unittest.TestCase):
    def test_valid(self):
        results = validate(f'<media id="m1" {VIDEO}/>')
        self.assertEqual(["OK"] * 3, [r["response"] for r in results])
        self.assertEqual(
            ["@id", "@xlink:href", "mime type and subtype"], [r["title"] for r in results]
        )

    def test_missing_id(self):
        result = by_title(validate(f"<media {VIDEO}/>"))["@id"]
        self.assertEqual(RULES["media_attributes_error_level"], result["response"])
        self.assertEqual(3, result["line"])
        self.assertTrue(result["message"].endswith("does not have the attribute @id"))
        self.assertTrue(result["advice"].endswith('Example: <media id="m1">'))

    def test_id_not_required_in_inline_media_and_supplementary_material(self):
        for body in (
            f"<p><inline-media {VIDEO}/></p>",
            f'<supplementary-material id="s1"><media {VIDEO}/></supplementary-material>',
        ):
            with self.subTest(body=body):
                self.assertNotIn("@id", by_title(validate(body)))

    def test_xlink_href(self):
        result = by_title(validate('<media id="m1" mimetype="video" mime-subtype="mp4"/>'))["@xlink:href"]
        self.assertEqual(RULES["xlink_href_error_level"], result["response"])
        result = by_title(validate('<media id="m1" mimetype="video" mime-subtype="mp4" xlink:href="v.MP4"/>'))["@xlink:href"]
        self.assertEqual("OK", result["response"])
        result = by_title(validate('<media id="m1" mimetype="video" mime-subtype="mp4" xlink:href="v.avi"/>'))["@xlink:href"]
        self.assertEqual(RULES["xlink_href_error_level"], result["response"])

    def test_xlink_href_with_no_value(self):
        result = by_title(
            validate('<media id="m1" mimetype="video" mime-subtype="mp4" xlink:href=""/>')
        )["@xlink:href"]
        self.assertEqual(RULES["xlink_href_error_level"], result["response"])
        self.assertEqual(
            'Line 3: <media id="m1" mimetype="video" mime-subtype="mp4" xlink:href=""> '
            "has the attribute @xlink:href with no value",
            result["message"],
        )
        self.assertTrue(result["advice"].startswith("Fill in the value of @xlink:href in <media"))

    def test_text_and_data_formats(self):
        for ext, mimetype, subtype in (
            ("csv", "text", "csv"), ("txt", "text", "plain"),
            ("tsv", "text", "tab-separated-values"), ("json", "application", "json"),
        ):
            with self.subTest(ext=ext):
                results = validate(
                    f'<media id="m1" mimetype="{mimetype}" mime-subtype="{subtype}" xlink:href="d.{ext}"/>'
                )
                self.assertEqual(["OK"] * 3, [r["response"] for r in results])

    def test_mime_type_not_accepted(self):
        result = by_title(
            validate('<media id="m1" mimetype="audio" mime-subtype="mp4" xlink:href="a.mp3"/>')
        )["mime type and subtype"]
        self.assertEqual(RULES["mime_type_error_level"], result["response"])
        self.assertEqual("audio/mp4", result["got_value"])
        self.assertEqual(
            'Line 3: In <media id="m1" mimetype="audio" mime-subtype="mp4" xlink:href="a.mp3">, '
            'the file type mimetype="audio" mime-subtype="mp4" is not accepted',
            result["message"],
        )
        self.assertIn("video/mp4, audio/mp3, application/zip", result["advice"])
        self.assertNotIn("{", result["advice"])

    def test_mime_type_missing(self):
        result = by_title(validate('<media id="m1" xlink:href="a.mp3"/>'))["mime type and subtype"]
        self.assertEqual(RULES["mime_type_error_level"], result["response"])
        self.assertIn('mimetype="" mime-subtype=""', result["message"])


if __name__ == "__main__":
    unittest.main()
