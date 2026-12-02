import unittest

from packtools.sps.validation.media import MediaValidation
from packtools.sps.validation.xml_validator_rules import get_default_rules


class MediaValidationTest(unittest.TestCase):

    def setUp(self):
        self.params = {
            "media_attributes_error_level": "CRITICAL",
            "xlink_href_error_level": "CRITICAL",
            "valid_extension": ["mp3", "mp4", "zip", "pdf", "xlsx", "docx", "pptx"],
            "mime_types_and_subtypes": [
                {"mimetype": "video", "mime-subtype": "mp4"},
                {"mimetype": "audio", "mime-subtype": "mp3"},
                {"mimetype": "application", "mime-subtype": "zip"},
                {"mimetype": "application", "mime-subtype": "pdf"},
                {"mimetype": "application", "mime-subtype": "xlsx"},
                {"mimetype": "application", "mime-subtype": "docx"},
                {"mimetype": "application", "mime-subtype": "pptx"},
            ],
            "mime_type_error_level": "CRITICAL",
        }

    def test_validate_id_failure(self):
        """Fails when @id attribute is missing."""
        data = {
            "tag": "media",
            "xml": "<media></media>",
            "id": None,
            "xlink_href": "video.mp4",
            "mimetype": "video",
            "mime_subtype": "mp4",
        }
        validator = MediaValidation(data, self.params)
        result = validator.validate_id()
        self.assertEqual(result["response"], "CRITICAL")
        self.assertIsNone(result["got_value"])

    def test_validate_id_success(self):
        """Passes when @id attribute is present."""
        data = {
            "tag": "media",
            "xml": "<media></media>",
            "id": "m1",
            "xlink_href": "video.mp4",
            "mimetype": "video",
            "mime_subtype": "mp4",
        }
        validator = MediaValidation(data, self.params)
        result = validator.validate_id()
        self.assertEqual(result["response"], "OK")

    def test_validate_mime_type_and_subtype_failure(self):
        """Fails when mime-type/mime-subtype combination is invalid."""
        data = {
            "tag": "media",
            "xml": "<media></media>",
            "id": "m1",
            "xlink_href": "video.mp4",
            "mimetype": "invalid",
            "mime_subtype": "mp4",
        }
        validator = MediaValidation(data, self.params)
        result = validator.validate_mime_type_and_subtype()
        self.assertEqual(result["response"], "CRITICAL")
        self.assertIsNotNone(result["advice"])
        self.assertEqual(
            result["adv_text"].format(**result["adv_params"]),
            result["advice"],
        )

    def test_validate_mime_type_and_subtype_success(self):
        """Passes when mime-type/mime-subtype combination is valid."""
        data = {
            "tag": "media",
            "xml": "<media></media>",
            "id": "m1",
            "xlink_href": "video.mp4",
            "mimetype": "video",
            "mime_subtype": "mp4",
        }
        validator = MediaValidation(data, self.params)
        result = validator.validate_mime_type_and_subtype()
        self.assertEqual(result["response"], "OK")

    def test_validate_mime_type_and_subtype_audio_failure(self):
        """Fails when audio has wrong mime-subtype."""
        data = {
            "tag": "media",
            "xml": "<media></media>",
            "id": "m1",
            "xlink_href": "audio.wav",
            "mimetype": "audio",
            "mime_subtype": "wav",
        }
        validator = MediaValidation(data, self.params)
        result = validator.validate_mime_type_and_subtype()
        self.assertEqual(result["response"], "CRITICAL")

    def test_validate_xlink_href_failure(self):
        """Fails when @xlink:href has invalid extension."""
        data = {
            "tag": "media",
            "xml": "<media></media>",
            "id": "m1",
            "xlink_href": "invalid_file",
            "mimetype": "video",
            "mime_subtype": "mp4",
        }
        validator = MediaValidation(data, self.params)
        result = validator.validate_xlink_href()
        self.assertEqual(result["response"], "CRITICAL")
        self.assertIsNotNone(result["advice"])

    def test_validate_xlink_href_success(self):
        """Passes when @xlink:href has valid extension."""
        data = {
            "tag": "media",
            "xml": "<media></media>",
            "id": "m1",
            "xlink_href": "video.mp4",
            "mimetype": "video",
            "mime_subtype": "mp4",
        }
        validator = MediaValidation(data, self.params)
        result = validator.validate_xlink_href()
        self.assertEqual(result["response"], "OK")

    def test_validate_integration_yields_only_mime_id_and_xlink_href(self):
        """Tests full validate() flow ensures accessibility is NOT duplicated.

        Accessibility validation is performed separately by the orchestrator
        through ``XMLAccessibilityDataValidation``, so ``MediaValidation``
        must not yield accessibility entries to avoid duplicated rows in the
        validation report. VisualResourceBaseValidation no longer holds an
        AccessibilityDataValidation instance, so no patching is required.
        """
        data = {
            "tag": "media",
            "xml": "<media></media>",
            "id": "m1",
            "xlink_href": "video.mp4",
            "mimetype": "video",
            "mime_subtype": "mp4",
        }

        validator = MediaValidation(data, self.params)
        results = list(validator.validate())
        # 1 (mime_type_and_subtype) + 1 (id) + 1 (xlink_href);
        # accessibility entries must NOT be present here.
        self.assertEqual(len(results), 3)

    def test_validate_xlink_href_missing_attribute(self):
        """Missing @xlink:href must produce an error entry, not be swallowed.

        Regression test: previously ``os.path.splitext(None)`` raised a
        ``TypeError`` inside the generator, which silently halted the
        validation flow and produced no entry for the missing attribute.
        """
        data = {
            "tag": "media",
            "xml": '<media id="m01" mimetype="video" mime-subtype="mp4"/>',
            "id": "m01",
            "xlink_href": None,
            "mimetype": "video",
            "mime_subtype": "mp4",
        }
        validator = MediaValidation(data, self.params)
        result = validator.validate_xlink_href()
        self.assertEqual(result["response"], self.params["xlink_href_error_level"])
        self.assertIsNone(result["got_value"])

    def test_validate_inline_media_id_not_required(self):
        """For inline-media, @id is not required."""
        data = {
            "tag": "inline-media",
            "xml": "<inline-media></inline-media>",
            "id": None,
            "xlink_href": "document.pdf",
            "mimetype": "application",
            "mime_subtype": "pdf",
        }
        validator = MediaValidation(data, self.params)
        result = validator.validate_id()
        self.assertEqual(result["response"], "OK")


class MediaDefaultRulesTest(unittest.TestCase):
    """Formatos aceitos pelas regras padrão (scieloorg/spsvalidator#71)."""

    def setUp(self):
        self.params = get_default_rules()["visual_resource_base_rules"]

    def _media(self, mimetype, mime_subtype, xlink_href):
        return {
            "tag": "media",
            "xml": "<media></media>",
            "id": "m1",
            "xlink_href": xlink_href,
            "mimetype": mimetype,
            "mime_subtype": mime_subtype,
        }

    def test_accepts_text_and_data_formats(self):
        cases = [
            ("text", "csv", "dados.csv"),
            ("text", "plain", "dados.txt"),
            ("text", "tab-separated-values", "dados.tsv"),
            ("text", "html", "pagina.html"),
            ("application", "xml", "dados.xml"),
            ("application", "json", "dados.json"),
            ("application", "rtf", "texto.rtf"),
        ]
        for mimetype, mime_subtype, xlink_href in cases:
            with self.subTest(mimetype=mimetype, mime_subtype=mime_subtype):
                validator = MediaValidation(
                    self._media(mimetype, mime_subtype, xlink_href), self.params
                )
                self.assertEqual(
                    validator.validate_mime_type_and_subtype()["response"], "OK"
                )
                self.assertEqual(validator.validate_xlink_href()["response"], "OK")

    def test_format_outside_the_list_is_still_reported(self):
        validator = MediaValidation(
            self._media("application", "x-rar-compressed", "dados.rar"), self.params
        )
        self.assertEqual(
            validator.validate_mime_type_and_subtype()["response"], "CRITICAL"
        )
        self.assertEqual(validator.validate_xlink_href()["response"], "CRITICAL")


if __name__ == "__main__":
    unittest.main()
