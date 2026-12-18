"""
Chave ``guide`` dos resultados e formato das regras com texto
(``validation_rules/*_rules.json``, ``packtools.sps.validation_guide.rendering``).
"""

import io
import re
import unittest
from contextvars import Context
from importlib.resources import files
from pathlib import Path

from babel.messages.pofile import read_po
from lxml import etree

from packtools.sps import i18n
from packtools.sps.validation_guide import rendering as validation_guide
from packtools.sps.validation import checks, xml_validator
from packtools.sps.validation.article_doi import ArticleDoiValidation
from packtools.sps.validation.permissions import PermissionsValidation
from packtools.sps.validation.xml_validator_rules import (
    flatten_rule_group,
    flatten_rules,
    get_group_rules,
    get_group_rules_source,
)
from packtools.sps.validation_guide.extract import extract_guide
from tests.sps.validation.rules_for_tests import permissions_rules, rules

RULES_DIR = files("packtools.sps.validation_rules")
VALIDATION_DIR = Path(__file__).resolve().parents[3] / "packtools" / "sps" / "validation"
GUIDE_LOCALE_DIR = Path(validation_guide.LOCALE_DIR)
LANGS = ("pt_BR", "es")


def in_locale(lang, function, *args):
    """Executa ``function`` com ``lang`` ativo, sem afetar os outros testes."""

    def run():
        i18n.set_locale(lang)
        return function(*args)

    return Context().run(run)


def rule_objects():
    """``(arquivo, chave, regra, dados)`` de cada regra com ``error_level`` em objeto."""
    for entry in sorted(RULES_DIR.iterdir(), key=lambda e: e.name):
        if not entry.name.endswith("_rules.json"):
            continue
        group = entry.name[: -len("_rules.json")]
        for key, group_rules in get_group_rules_source(group).items():
            if not isinstance(group_rules, dict):
                continue
            for rule, value in group_rules.items():
                if isinstance(value, dict) and "error_level" in value:
                    yield group, key, rule, value


def extracted_messages():
    """``{(msgctxt, msgid)}`` que o extrator tira dos JSON e de ``sources.json``."""
    messages = set()
    paths = [
        *(entry for entry in RULES_DIR.iterdir() if entry.name.endswith("_rules.json")),
        files("packtools.sps.validation_guide").joinpath("sources.json"),
    ]
    for path in paths:
        fileobj = io.BytesIO(path.read_bytes())
        for _lineno, _function, (context, msgid), _comments in extract_guide(
            fileobj, [], [], {}
        ):
            messages.add((context, msgid))
    return messages


def read_catalog(path):
    with open(path, "rb") as fp:
        return read_po(fp)


XML_WITHOUT_LICENSE = """<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">
<front>
<article-meta>
<article-id pub-id-type="doi">10.1590/1234-5678.2025.1</article-id>
<permissions/>
</article-meta>
</front>
</article>
"""

XML_TRANSLATION_SAME_DOI = """<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">
<front>
<article-meta>
<article-id pub-id-type="doi">10.1590/1234-5678.2025.1</article-id>
</article-meta>
</front>
<sub-article article-type="translation" id="s1" xml:lang="en">
<front-stub>
<article-id pub-id-type="doi">10.1590/1234-5678.2025.1</article-id>
</front-stub>
</sub-article>
</article>
"""

XML_TWO_TRANSLATIONS_SAME_DOI = """<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">
<front>
<article-meta>
<article-id pub-id-type="doi">10.1590/1234-5678.2025.1</article-id>
</article-meta>
</front>
<sub-article article-type="translation" id="s1" xml:lang="en">
<front-stub>
<article-id pub-id-type="doi">10.1590/1234-5678.2025.1.en</article-id>
</front-stub>
</sub-article>
<sub-article article-type="translation" id="s2" xml:lang="es">
<front-stub>
<article-id pub-id-type="doi">10.1590/1234-5678.2025.1.en</article-id>
</front-stub>
</sub-article>
</article>
"""


class FlattenRulesTest(unittest.TestCase):
    def test_rule_object_becomes_error_level_key(self):
        self.assertEqual(
            {"license_presence_error_level": "CRITICAL", "expected_license_type": "open-access"},
            flatten_rule_group(
                {
                    "license_presence": {
                        "error_level": "CRITICAL",
                        "guide": "text",
                        "sources": [],
                    },
                    "expected_license_type": "open-access",
                }
            ),
        )

    def test_legacy_key(self):
        self.assertEqual(
            {"error_level": "CRITICAL"},
            flatten_rule_group(
                {"doi_presence": {"error_level": "CRITICAL", "legacy_key": "error_level"}}
            ),
        )

    def test_old_format_is_kept(self):
        data = {"license_presence_error_level": "ERROR", "lang_to_deed": {"pt": "deed.pt"}}
        self.assertEqual(data, flatten_rule_group(data))

    def test_only_rule_groups_are_flattened(self):
        journal_data = {"x": {"error_level": "CRITICAL"}}
        self.assertEqual(
            {
                "permissions_rules": {"x_error_level": "CRITICAL"},
                "journal_data": journal_data,
            },
            flatten_rules(
                {"permissions_rules": {"x": {"error_level": "CRITICAL"}}, "journal_data": journal_data}
            ),
        )

    def test_group_rules_keep_the_keys_read_by_the_modules(self):
        data = get_group_rules("article_doi")["article_doi_rules"]
        self.assertEqual(data["error_level"], get_group_rules_source("article_doi")["article_doi_rules"]["doi_presence"]["error_level"])
        self.assertIn("translation_doi_presence_error_level", data)
        self.assertNotIn("doi_presence", data)
        self.assertIs(True, data["skip_doi_check"])

    def test_validate_xml_content_accepts_rules_with_guide(self):
        xmltree = etree.fromstring(XML_WITHOUT_LICENSE.encode()).getroottree()
        app_rules = get_group_rules_source("permissions")
        app_rules["permissions_rules"]["license_presence"]["error_level"] = "WARNING"
        items = [
            item
            for group in xml_validator.validate_xml_content(xmltree, app_rules)
            for item in group["items"]
            if item and item["title"] == "<license>"
        ]
        self.assertEqual(["WARNING"], [item["response"] for item in items])


class ResultGuideTest(unittest.TestCase):
    def setUp(self):
        self.root = etree.fromstring(XML_WITHOUT_LICENSE.encode())
        self.permissions = self.root.find(".//permissions")

    def validate(self):
        return checks.required_element(
            self.permissions,
            "license",
            "CRITICAL",
            rule=("permissions", "license_presence"),
        )

    def test_guide_in_english_by_default(self):
        response = in_locale("en", self.validate)
        self.assertEqual(
            "The Creative Commons license in <license> is mandatory. It is what "
            "makes the document truly open access, as the SciELO Brasil "
            "Criteria require. Without it, the document cannot be recognized as open "
            "access by DOAJ or by indexes, and the journal fails one of the open "
            "science conformities. (SciELO Publishing Schema 1.10: "
            "<permissions>; SciELO Brazil Criteria 2024-09: 2.3, 5.2.9.1, "
            "5.2.10.1)",
            response["guide"],
        )

    def test_guide_in_pt_br(self):
        response = in_locale("pt_BR", self.validate)
        self.assertTrue(
            response["guide"].startswith(
                "A licença Creative Commons em <license> é obrigatória."
            )
        )
        self.assertTrue(
            response["guide"].endswith(
                "(SciELO Publishing Schema 1.10: <permissions>; Critérios "
                "SciELO Brasil 2024-09: 2.3, 5.2.9.1, 5.2.10.1)"
            )
        )

    def test_guide_in_es(self):
        response = in_locale("es", self.validate)
        self.assertTrue(
            response["guide"].startswith(
                "La licencia Creative Commons en <license> es obligatoria."
            )
        )
        self.assertIn("Criterios SciELO Brasil 2024-09", response["guide"])

    def test_ok_result_has_no_guide(self):
        root = etree.fromstring(
            b'<article><front><article-meta><permissions><license/></permissions>'
            b"</article-meta></front></article>"
        )
        response = checks.required_element(
            root.find(".//permissions"),
            "license",
            "CRITICAL",
            rule=("permissions", "license_presence"),
        )
        self.assertEqual("OK", response["response"])
        self.assertIsNone(response["guide"])

    def test_without_rule_guide_is_none(self):
        response = checks.required_element(self.permissions, "license", "CRITICAL")
        self.assertIn("guide", response)
        self.assertIsNone(response["guide"])

    def test_sources_with_url_in_the_active_language(self):
        items = in_locale("pt_BR", validation_guide.sources, "permissions", "license_presence")
        self.assertEqual(
            [
                {
                    "name": "sps",
                    "version": "1.10",
                    "label": "SciELO Publishing Schema",
                    "reference": ["<permissions>"],
                    "url": "https://docs.google.com/document/d/1GTv4Inc2LS_AXY-ToHT3HmO66UT0VAHWJNOIqzBNSgA/edit",
                },
                {
                    "name": "criteria",
                    "version": "2024-09",
                    "label": "Critérios SciELO Brasil",
                    "reference": ["2.3", "5.2.9.1", "5.2.10.1"],
                    "url": "https://www.scielo.br/media/files/20240900-Criterios-SciELO-Brasil.pdf",
                },
            ],
            items,
        )

    def test_sources_url_falls_back_to_another_language(self):
        items = in_locale("es", validation_guide.sources, "permissions", "license_presence")
        self.assertEqual(
            "https://docs.google.com/document/d/1Kvu2-t83u1DRkEw8yu6XnOVNydmuWAsYf7gKdMs8sUY/edit",
            items[0]["url"],
        )
        # os Critérios só têm a versão em português
        self.assertEqual(
            "https://www.scielo.br/media/files/20240900-Criterios-SciELO-Brasil.pdf",
            items[1]["url"],
        )
        self.assertEqual("Criterios SciELO Brasil", items[1]["label"])

    def test_rule_without_sources(self):
        self.assertEqual([], validation_guide.sources("permissions", "does_not_exist"))

    def test_rule_without_text(self):
        self.assertIsNone(validation_guide.guide("permissions", "does_not_exist"))
        self.assertIsNone(validation_guide.guide("fig", "id"))


class ModulesGuideTest(unittest.TestCase):
    def test_permissions_without_license(self):
        xmltree = etree.fromstring(XML_WITHOUT_LICENSE.encode())
        validator = PermissionsValidation(xmltree, permissions_rules())
        responses = [r for r in validator.validate() if r["title"] == "<license>"]
        self.assertEqual(1, len(responses))
        self.assertEqual(
            validation_guide.guide("permissions", "license_presence"),
            responses[0]["guide"],
        )

    def test_unchecked_license_code_uses_license_rules(self):
        xmltree = etree.fromstring(
            b'<article xmlns:xlink="http://www.w3.org/1999/xlink"><front><article-meta>'
            b'<permissions><license license-type="open-access" '
            b'xlink:href="https://creativecommons.org/licenses/by/4.0/" xml:lang="en">'
            b"<license-p>CC-BY</license-p></license></permissions>"
            b"</article-meta></front></article>"
        )
        validator = PermissionsValidation(xmltree, permissions_rules())
        responses = [r for r in validator.validate() if r["response"] != "OK"]
        self.assertEqual(["license code"], [r["title"] for r in responses])
        self.assertEqual(
            validation_guide.guide("license", "unchecked_code"), responses[0]["guide"]
        )

    def test_repeated_doi_in_translation_uses_translation_doi_text(self):
        xmltree = etree.fromstring(XML_TRANSLATION_SAME_DOI.encode())
        validator = ArticleDoiValidation(xmltree, rules("article_doi"))
        responses = {
            r["parent"]: r for r in validator.validate() if r["title"] == "unique DOI"
        }
        self.assertEqual(
            validation_guide.guide("article_doi", "unique"), responses["article"]["guide"]
        )
        self.assertEqual(
            validation_guide.guide("article_doi", "translation_doi"),
            responses["sub-article"]["guide"],
        )

    def test_two_translations_with_the_same_doi(self):
        """O original tem outro DOI: o texto vale para qualquer par de versões."""
        xmltree = etree.fromstring(XML_TWO_TRANSLATIONS_SAME_DOI.encode())
        validator = ArticleDoiValidation(xmltree, rules("article_doi"))
        responses = [r for r in validator.validate() if r["title"] == "unique DOI"]
        self.assertEqual(["s1", "s2"], [r["parent_id"] for r in responses])
        for response in responses:
            self.assertEqual(
                validation_guide.guide("article_doi", "translation_doi"),
                response["guide"],
            )
        self.assertTrue(
            in_locale("en", validation_guide.guide, "article_doi", "translation_doi").startswith(
                "Each version of the article, including the original and the "
                "translations, must have a distinct DOI."
            )
        )
        self.assertTrue(
            in_locale("pt_BR", validation_guide.guide, "article_doi", "translation_doi").startswith(
                "Cada versão do artigo, incluindo o original e as traduções, deve "
                "ter um DOI distinto."
            )
        )


class ContractTest(unittest.TestCase):
    """Regras com texto, ``sources.json``, ``.pot`` e ``.po`` em dia."""

    def test_rule_objects_have_guide_and_valid_sources(self):
        catalog = validation_guide.sources_catalog()
        for group, key, rule, data in rule_objects():
            with self.subTest(rule=f"{key}.{rule}"):
                self.assertTrue(data.get("guide"))
                self.assertTrue(data.get("sources"))
                for source in data["sources"]:
                    self.assertIn((source["name"], source["version"]), catalog)
                    self.assertIsInstance(source.get("reference"), list)

    def test_every_rule_object_is_used_by_a_validation(self):
        code = "\n".join(
            path.read_text(encoding="utf-8") for path in VALIDATION_DIR.glob("*.py")
        )
        for group, key, rule, data in rule_objects():
            with self.subTest(rule=f"{key}.{rule}"):
                pattern = rf'\(\s*"{group}",\s*"{rule}"'
                self.assertRegex(code, pattern)

    def test_pot_is_up_to_date(self):
        pot = read_catalog(GUIDE_LOCALE_DIR / "packtools_sps_guide.pot")
        in_pot = {(message.context, message.id) for message in pot if message.id}
        self.assertEqual(
            extracted_messages(),
            in_pot,
            "rode: make guide_extract guide_update",
        )

    def test_po_files_are_translated(self):
        expected = extracted_messages()
        for lang in LANGS:
            path = GUIDE_LOCALE_DIR / lang / "LC_MESSAGES" / "packtools_sps_guide.po"
            catalog = read_catalog(path)
            translated = {
                (message.context, message.id)
                for message in catalog
                if message.id and message.string and not message.fuzzy
            }
            with self.subTest(lang=lang):
                self.assertEqual(set(), expected - translated)

    def test_translations_keep_element_names(self):
        """Nomes de elementos e atributos não se traduzem."""
        for lang in LANGS:
            path = GUIDE_LOCALE_DIR / lang / "LC_MESSAGES" / "packtools_sps_guide.po"
            for message in read_catalog(path):
                if not message.id:
                    continue
                with self.subTest(lang=lang, context=message.context):
                    tags = set(re.findall(r"<[a-z-]+>|@[a-z:-]+", message.id))
                    self.assertEqual(
                        tags, set(re.findall(r"<[a-z-]+>|@[a-z:-]+", message.string))
                    )


if __name__ == "__main__":
    unittest.main()
