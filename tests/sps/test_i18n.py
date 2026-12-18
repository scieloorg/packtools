import ast
import gettext
import re
import unittest
from contextvars import Context
from pathlib import Path
from unittest.mock import call, patch

from babel.messages.pofile import read_po
from lxml import etree

from packtools.sps import i18n
from packtools.sps.validation_guide import rendering as validation_guide
from packtools.sps.validation.journal_meta import XMLJournalMetaValidation
from packtools.sps.validation.permissions import validate_license_code_is_checked_against_journal
from packtools.sps.validation.funding_group import FundingGroupValidation
from packtools.sps.validation.product import ArticleProductValidation
from packtools.sps.validation.utils import build_response, format_response
from tests.sps.validation.rules_for_tests import permissions_rules, rules as rules_for


class PrefixTranslations(gettext.NullTranslations):
    def __init__(self, prefix):
        super().__init__()
        self.prefix = prefix

    def gettext(self, message):
        return f"{self.prefix}:{message}"


class I18nTest(unittest.TestCase):
    def test_catalogs_preserve_xml_tags_and_attribute_names(self):
        token_patterns = {
            "tags": re.compile(r"</?([A-Za-z_][\w:.-]*)"),
            "attributes": re.compile(
                r"(?<![\w:-])([A-Za-z_][\w:.-]*)\s*="
            ),
            "at_attributes": re.compile(
                r"@([A-Za-z_](?:[\w:.-]*[\w:-])?)"
            ),
        }
        mismatches = []

        for locale in ("pt_BR", "es"):
            po_path = (
                i18n.LOCALE_DIR
                / locale
                / "LC_MESSAGES"
                / f"{i18n.DOMAIN}.po"
            )
            with po_path.open(encoding="utf-8") as stream:
                catalog = read_po(stream)

            for message in catalog:
                if (
                    not message.id
                    or not message.string
                    or not isinstance(message.id, str)
                    or not isinstance(message.string, str)
                ):
                    continue

                for token_type, pattern in token_patterns.items():
                    source_tokens = sorted(pattern.findall(message.id))
                    translated_tokens = sorted(
                        pattern.findall(message.string)
                    )
                    if source_tokens != translated_tokens:
                        mismatches.append(
                            (
                                locale,
                                token_type,
                                message.id,
                                source_tokens,
                                translated_tokens,
                            )
                        )

        self.assertEqual([], mismatches)

    def test_validation_result_dicts_include_i18n_contract(self):
        validation_dir = (
            Path(__file__).resolve().parents[2]
            / "packtools"
            / "sps"
            / "validation"
        )
        required_fields = {
            "msg_text",
            "msg_params",
            "adv_text",
            "adv_params",
        }
        incomplete = []

        for path in validation_dir.glob("*.py"):
            if path.name == "result.py":
                # result() entrega message/advice já traduzidos e formatados,
                # sem os modelos (ver tests/sps/validation/test_checks.py)
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Dict):
                    continue

                keys = {
                    key.value
                    for key in node.keys
                    if isinstance(key, ast.Constant)
                    and isinstance(key.value, str)
                }
                if "message" not in keys:
                    continue

                missing = required_fields - keys
                if missing:
                    incomplete.append(
                        f"{path.name}:{node.lineno}: "
                        f"{', '.join(sorted(missing))}"
                    )

        self.assertEqual([], incomplete)

    def test_uses_null_translation_before_locale_is_set(self):
        translated = Context().run(
            i18n._,
            "Got {obtained}, expected {expected}",
        )

        self.assertEqual("Got {obtained}, expected {expected}", translated)

    def test_set_locale_loads_expected_domain_and_directory(self):
        translation = PrefixTranslations("pt_BR")

        with patch(
            "packtools.sps.i18n.gettext.translation",
            return_value=translation,
        ) as load_translation:
            context = Context()
            context.run(i18n.set_locale, "pt_BR")

            self.assertEqual(
                "pt_BR:Message",
                context.run(i18n._, "Message"),
            )

        # mensagens e textos de "guide", cada um no seu domínio
        self.assertEqual(
            [
                call(
                    i18n.DOMAIN,
                    localedir=str(i18n.LOCALE_DIR),
                    languages=["pt_BR"],
                    fallback=True,
                ),
                call(
                    validation_guide.DOMAIN,
                    localedir=str(validation_guide.LOCALE_DIR),
                    languages=["pt_BR"],
                    fallback=True,
                ),
            ],
            load_translation.call_args_list,
        )

    def test_set_locale_defaults_to_english_with_catalog_fallback(self):
        context = Context()

        context.run(i18n.set_locale)

        self.assertEqual("Message", context.run(i18n._, "Message"))

    def test_locales_are_isolated_between_contexts(self):
        translations = {
            "pt_BR": PrefixTranslations("pt_BR"),
            "es": PrefixTranslations("es"),
        }

        def load_translation(domain, localedir, languages, fallback):
            return translations[languages[0]]

        with patch(
            "packtools.sps.i18n.gettext.translation",
            side_effect=load_translation,
        ):
            portuguese_context = Context()
            spanish_context = Context()
            portuguese_context.run(i18n.set_locale, "pt_BR")
            spanish_context.run(i18n.set_locale, "es")

            self.assertEqual(
                "pt_BR:Message",
                portuguese_context.run(i18n._, "Message"),
            )
            self.assertEqual(
                "es:Message",
                spanish_context.run(i18n._, "Message"),
            )

    def test_build_response_uses_active_translation(self):
        translation = PrefixTranslations("pt_BR")
        context = Context()

        with patch(
            "packtools.sps.i18n.gettext.translation",
            return_value=translation,
        ):
            def validate():
                i18n.set_locale("pt_BR")
                return build_response(
                    title="article title",
                    parent={
                        "parent": "article",
                        "parent_id": None,
                        "parent_article_type": "research-article",
                        "parent_lang": "pt",
                    },
                    item="article-title",
                    sub_item=None,
                    validation_type="value",
                    is_valid=False,
                    expected="present",
                    obtained="missing",
                    advice="Mark article title for pt language",
                    data=None,
                    error_level="ERROR",
                    advice_text=i18n._(
                        "Mark {element} for {language} language"
                    ),
                    advice_params={
                        "element": "article title",
                        "language": "pt",
                    },
                )

            result = context.run(validate)

        self.assertEqual(
            "Got missing, expected present",
            result["message"],
        )
        self.assertEqual(
            "pt_BR:Got {obtained}, expected {expected}",
            result["msg_text"],
        )
        self.assertEqual(
            "Mark article title for pt language",
            result["advice"],
        )
        self.assertEqual(
            "pt_BR:Mark {element} for {language} language",
            result["adv_text"],
        )

    def test_value_in_list_uses_localized_fallback_without_legacy_prefix(self):
        translation = PrefixTranslations("pt_BR")

        with patch(
            "packtools.sps.i18n.gettext.translation",
            return_value=translation,
        ):
            def validate():
                i18n.set_locale("pt_BR")
                return build_response(
                    title="article type",
                    parent={"parent": "article"},
                    item="article",
                    sub_item="@article-type",
                    validation_type="value in list",
                    is_valid=False,
                    expected=["research-article", "review-article"],
                    obtained="translation",
                    advice="Use a valid article type",
                    data=None,
                    error_level="CRITICAL",
                )

            result = Context().run(validate)

        self.assertEqual(
            "one of ['research-article', 'review-article']",
            result["expected_value"],
        )
        self.assertEqual(
            "Got translation, expected one of "
            "['research-article', 'review-article']",
            result["message"],
        )
        self.assertEqual(
            "pt_BR:Got {obtained}, expected one of {expected}",
            result["msg_text"],
        )
        self.assertEqual(
            {
                "obtained": "translation",
                "expected": "['research-article', 'review-article']",
            },
            result["msg_params"],
        )

    def test_format_response_uses_explicit_advice_template(self):
        translation = PrefixTranslations("es")
        context = Context()

        with patch(
            "packtools.sps.i18n.gettext.translation",
            return_value=translation,
        ):
            def validate():
                i18n.set_locale("es")
                return format_response(
                    title="journal meta presence",
                    parent="article",
                    parent_id=None,
                    parent_article_type="research-article",
                    parent_lang="pt",
                    item="journal-meta",
                    sub_item=None,
                    validation_type="exist",
                    is_valid=False,
                    expected="present",
                    obtained=None,
                    advice="Add <journal-meta> inside <front>",
                    data=None,
                    error_level="ERROR",
                    advice_text=i18n._(
                        "Add <{element}> inside <{parent}>"
                    ),
                    advice_params={
                        "element": "journal-meta",
                        "parent": "front",
                    },
                )

            result = context.run(validate)

        self.assertEqual(
            "Add <journal-meta> inside <front>",
            result["advice"],
        )
        self.assertEqual(
            "es:Add <{element}> inside <{parent}>",
            result["adv_text"],
        )
        self.assertEqual(
            {
                "element": "journal-meta",
                "parent": "front",
            },
            result["adv_params"],
        )

    def test_explicit_message_template_is_not_translated_twice(self):
        translation = PrefixTranslations("pt_BR")

        with patch(
            "packtools.sps.i18n.gettext.translation",
            return_value=translation,
        ):
            def validate():
                i18n.set_locale("pt_BR")
                translated = i18n._(
                    "The required <date date-type=\"{date_type}\"> is missing"
                )
                return build_response(
                    title="history date",
                    parent={"parent": "article"},
                    item="date",
                    sub_item=None,
                    validation_type="exist",
                    is_valid=False,
                    expected='<date date-type="accepted"> present',
                    obtained="missing",
                    advice="Add the date",
                    data=None,
                    error_level="ERROR",
                    message_text=translated,
                    message_params={"date_type": "accepted"},
                )

            result = Context().run(validate)

        self.assertEqual(
            'pt_BR:The required <date date-type="{date_type}"> is missing',
            result["msg_text"],
        )
        self.assertEqual({"date_type": "accepted"}, result["msg_params"])
        self.assertNotIn("pt_BR:pt_BR:", result["msg_text"])
        self.assertEqual(
            'Got missing, expected <date date-type="accepted"> present',
            result["message"],
        )

    def test_empty_message_template_uses_central_fallback(self):
        translation = PrefixTranslations("es")

        with patch(
            "packtools.sps.i18n.gettext.translation",
            return_value=translation,
        ):
            def validate():
                i18n.set_locale("es")
                return format_response(
                    title="title",
                    parent="article",
                    parent_id=None,
                    parent_article_type=None,
                    parent_lang=None,
                    item="item",
                    sub_item=None,
                    validation_type="exist",
                    is_valid=False,
                    expected="present",
                    obtained="missing",
                    advice=None,
                    data=None,
                    error_level="ERROR",
                    message_text="",
                    message_params={"unused": "value"},
                )

            result = Context().run(validate)

        self.assertEqual(
            "es:Got {obtained}, expected {expected}",
            result["msg_text"],
        )
        self.assertEqual(
            {"obtained": "missing", "expected": "present"},
            result["msg_params"],
        )

    def test_explicit_message_without_params_uses_empty_params(self):
        result = build_response(
            title="title",
            parent={"parent": "article"},
            item="item",
            sub_item=None,
            validation_type="exist",
            is_valid=False,
            expected="present",
            obtained="missing",
            advice=None,
            data=None,
            error_level="ERROR",
            message_text="Required element is missing",
        )

        self.assertEqual("Required element is missing", result["msg_text"])
        self.assertEqual({}, result["msg_params"])

    def test_invalid_response_with_advice_uses_it_as_adv_text_fallback(self):
        result = format_response(
            title="article title",
            parent="article",
            parent_id=None,
            parent_article_type="research-article",
            parent_lang="pt",
            item="article-title",
            sub_item=None,
            validation_type="exist",
            is_valid=False,
            expected="present",
            obtained=None,
            advice=None,
            data=None,
            error_level="ERROR",
            element_name="article-title",
        )

        self.assertEqual(
            "Mark article title with <article-title>",
            result["advice"],
        )
        self.assertEqual(result["advice"], result["adv_text"])
        self.assertEqual({}, result["adv_params"])

    def test_invalid_build_response_with_advice_uses_fallback(self):
        translation = PrefixTranslations("pt_BR")

        with patch(
            "packtools.sps.i18n.gettext.translation",
            return_value=translation,
        ):
            def validate():
                i18n.set_locale("pt_BR")
                return build_response(
                    title="history date",
                    parent={
                        "parent": "article",
                        "parent_id": None,
                        "parent_article_type": "research-article",
                        "parent_lang": "pt",
                    },
                    item="date",
                    sub_item=None,
                    validation_type="exist",
                    is_valid=False,
                    expected="present",
                    obtained=None,
                    advice="Add <date> to <history>",
                    data=None,
                    error_level="ERROR",
                )

            result = Context().run(validate)

        self.assertEqual("Add <date> to <history>", result["advice"])
        self.assertEqual(
            "pt_BR:Add <date> to <history>",
            result["adv_text"],
        )
        self.assertEqual({}, result["adv_params"])

    def test_portuguese_catalog_translates_validator_templates(self):
        xmltree = etree.fromstring("<article><front/></article>")

        def validate():
            i18n.set_locale("pt_BR")

            return next(XMLJournalMetaValidation(xmltree).validate())

        result = Context().run(validate)

        # message e advice já vêm no idioma ativo
        self.assertEqual("Linha 1: <front> não tem <journal-meta>", result["message"])
        self.assertEqual("Acrescente <journal-meta> dentro de <front>", result["advice"])

    def test_catalogs_translate_earlier_sps_version_advice(self):
        from packtools.sps.validation.article_and_subarticles import (
            JATSAndDTDVersionValidation,
        )

        xmltree = etree.fromstring(
            '<article dtd-version="1.1" specific-use="sps-1.9" xml:lang="en"/>'
        )
        expected = {
            "pt_BR": "{declared} é uma versão anterior do SPS. O XML foi validado pelas regras da versão atual, {current}. Atualize a marcação para {current} e substitua <article specific-use=\"{declared}\"> por <article specific-use=\"{current}\">",
            "es": "{declared} es una versión anterior del SPS. El XML fue validado según las reglas de la versión actual, {current}. Actualice el marcado a {current} y sustituya <article specific-use=\"{declared}\"> por <article specific-use=\"{current}\">",
        }
        for locale, adv_text in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return next(
                        JATSAndDTDVersionValidation(
                            xmltree, None
                        ).validate_sps_version_is_current()
                    )

                result = Context().run(validate)
                self.assertEqual(
                    adv_text.format(
                        line=1,
                        element='<article dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">',
                        declared="sps-1.9",
                        current="sps-1.10",
                    ),
                    result["advice"],
                )

    def test_catalogs_translate_nested_subsection_advice(self):
        from packtools.sps.validation.article_toc_sections import (
            XMLTocSectionsValidation,
        )

        xmltree = etree.fromstring(
            '<article xml:lang="en"><front><article-meta><article-categories>'
            '<subj-group subj-group-type="heading"><subject>ORIGINAL ARTICLE</subject>'
            "<subj-group><subject>Forest Management</subject></subj-group>"
            "</subj-group></article-categories></article-meta></front></article>"
        )
        expected = {
            "pt_BR": "A partir da SPS 1.10, a subseção fica no mesmo <subject> da seção, separada por dois pontos, traço ou similar; na SPS 1.9, ela era marcada com um <subj-group> aninhado. Escreva <subj-group subj-group-type=\"heading\"><subject>{subject}: {subsection}</subject></subj-group> e remova <subj-group><subject>{subsection}</subject></subj-group>",
            "es": "A partir de SPS 1.10, la subsección va en el mismo <subject> que la sección, separada por dos puntos, guion o similar; en SPS 1.9, se marcaba con un <subj-group> anidado. Escriba <subj-group subj-group-type=\"heading\"><subject>{subject}: {subsection}</subject></subj-group> y elimine <subj-group><subject>{subsection}</subject></subj-group>",
        }
        for locale, adv_text in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return [
                        item
                        for item in XMLTocSectionsValidation(xmltree).validate()
                        if item["title"] == "table of contents section with subsection"
                    ][0]

                result = Context().run(validate)
                self.assertEqual(
                    adv_text.format(
                        subject="ORIGINAL ARTICLE", subsection="Forest Management"
                    ),
                    result["advice"],
                )

    def test_catalogs_translate_unchecked_license_code(self):
        xmltree = etree.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink"><front><article-meta><permissions>'
            '<license xlink:href="http://creativecommons.org/licenses/by/4.0/" xml:lang="en">'
            "<license-p>Open access.</license-p></license>"
            "</permissions></article-meta></front></article>"
        )
        expected = {
            "pt_BR": (
                'Linha {line}: {element} indica a licença "{code}", que não foi comparada com a licença do periódico porque o código de licença do periódico não foi informado',
                'Verifique se "{code}" é a licença adotada pelo periódico',
            ),
            "es": (
                'Línea {line}: {element} indica la licencia "{code}", que no se comparó con la licencia de la revista porque no se informó el código de licencia de la revista',
                'Verifique si "{code}" es la licencia adoptada por la revista',
            ),
        }
        for locale, (msg_text, adv_text) in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return next(validate_license_code_is_checked_against_journal(xmltree, permissions_rules()))

                result = Context().run(validate)
                params = {"line": result["line"], "element": result["xml"], "code": "by"}
                self.assertEqual(msg_text.format(**params), result["message"])
                self.assertEqual(adv_text.format(**params), result["advice"])

    def test_catalogs_translate_file_name_message_and_advice(self):
        from packtools.sps.validation.file_name import (
            XMLFileNameValidation,
            validate_package_file_names,
        )

        xmltree = etree.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" xml:lang="en">'
            '<body><graphic xlink:href="pasta.errada/gf_1.jpg"/></body></article>'
        )
        element = '<graphic xlink:href="pasta.errada/gf_1.jpg">'
        expected = {
            "pt_BR": (
                'Linha 1: O nome de pasta "pasta.errada" não segue o SPS: é proibido o uso de underline, ponto, en dash, em dash, acentuação, espaço ou caracteres especiais',
                f'Renomeie "pasta.errada" usando apenas letras sem acento, números e hífen, no pacote e em @xlink:href de {element}. Não permitidos: "."',
                'Linha 1: O nome de arquivo "gf_1.jpg" não segue o SPS: é proibido o uso de underline, ponto, en dash, em dash, acentuação, espaço ou caracteres especiais',
                f'Renomeie "gf_1.jpg" usando apenas letras sem acento, números e hífen, no pacote e em @xlink:href de {element}. Não permitidos: "_"',
                'O nome de arquivo "a_b.zip" não segue o SPS: é proibido o uso de underline, ponto, en dash, em dash, acentuação, espaço ou caracteres especiais',
                'Renomeie "a_b.zip" usando apenas letras sem acento, números e hífen. Não permitidos: "_"',
            ),
            "es": (
                'Línea 1: El nombre de carpeta "pasta.errada" no sigue el SPS: está prohibido el uso de guion bajo, punto, semirraya (en dash), raya (em dash), tildes, espacios o caracteres especiales',
                f'Cambie el nombre de "pasta.errada" usando solo letras sin tilde, números y guion, en el paquete y en @xlink:href de {element}. No permitidos: "."',
                'Línea 1: El nombre de archivo "gf_1.jpg" no sigue el SPS: está prohibido el uso de guion bajo, punto, semirraya (en dash), raya (em dash), tildes, espacios o caracteres especiales',
                f'Cambie el nombre de "gf_1.jpg" usando solo letras sin tilde, números y guion, en el paquete y en @xlink:href de {element}. No permitidos: "_"',
                'El nombre de archivo "a_b.zip" no sigue el SPS: está prohibido el uso de guion bajo, punto, semirraya (en dash), raya (em dash), tildes, espacios o caracteres especiales',
                'Cambie el nombre de "a_b.zip" usando solo letras sin tilde, números y guion. No permitidos: "_"',
            ),
        }
        for locale, texts in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    folder, file = XMLFileNameValidation(xmltree).validate()
                    package = next(validate_package_file_names(["a_b.zip"]))
                    return (
                        folder["message"],
                        folder["advice"],
                        file["message"],
                        file["advice"],
                        package["message"],
                        package["advice"],
                    )

                self.assertEqual(texts, Context().run(validate))

    def test_catalogs_translate_crossref_messages_and_advice(self):
        from packtools.sps.validation.crossref import XMLCrossrefValidation

        xmltree = etree.fromstring(
            '<article article-type="research-article" xml:lang="en">'
            '<front><article-meta><contrib-group><contrib contrib-type="author">'
            "<name><surname>?</surname></name></contrib></contrib-group>"
            "</article-meta></front><back><ref-list><ref id=\"B1\">"
            "<element-citation><edition>5. ed. rev. ampl</edition>"
            "<issn>ISSN 0001-3765</issn></element-citation></ref></ref-list></back></article>"
        )
        expected = {
            "pt_BR": (
                'Linha 1: O nome "?" em <surname> não é aceito pelo Crossref em <surname>: tem pontos de interrogação ou números em uma posição que o formato não permite',
                'Mantenha em <surname> somente o nome, sem pontos de interrogação, números, titulações ou notas. Obtido: "?"',
                "Linha 1: O conteúdo de <edition> tem 16 caracteres, mais do que os 15 aceitos pelo Crossref em <edition_number>",
                'Reduza "5. ed. rev. ampl" para no máximo 15 caracteres, mantendo em <edition> somente o dado que ele identifica. Exemplo: 2',
                'Linha 1: O conteúdo "ISSN 0001-3765" de <issn> não segue o formato aceito pelo Crossref em <issn> (NNNN-NNNN, NNNN-NNNX)',
                'Corrija "ISSN 0001-3765" seguindo o formato NNNN-NNNN, NNNN-NNNX. Exemplo: 0001-3765',
            ),
            "es": (
                'Línea 1: El nombre "?" en <surname> no es aceptado por Crossref en <surname>: tiene signos de interrogación o números en una posición que el formato no permite',
                'Mantenga en <surname> solo el nombre, sin signos de interrogación, números, títulos académicos ni notas. Obtenido: "?"',
                "Línea 1: El contenido de <edition> tiene 16 caracteres, más que los 15 aceptados por Crossref en <edition_number>",
                'Reduzca "5. ed. rev. ampl" a un máximo de 15 caracteres, manteniendo en <edition> solo el dato que identifica. Ejemplo: 2',
                'Línea 1: El contenido "ISSN 0001-3765" de <issn> no sigue el formato aceptado por Crossref en <issn> (NNNN-NNNN, NNNN-NNNX)',
                'Corrija "ISSN 0001-3765" siguiendo el formato NNNN-NNNN, NNNN-NNNX. Ejemplo: 0001-3765',
            ),
        }
        for locale, texts in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    items = [
                        item
                        for item in XMLCrossrefValidation(xmltree).validate()
                        if item["response"] != "OK"
                    ]
                    return tuple(
                        text for item in items for text in (item["message"], item["advice"])
                    )

                self.assertEqual(texts, Context().run(validate))

    def test_catalogs_translate_repeated_contrib_id_in_sub_article(self):
        """#1515: @id/@rid de <contrib> do subartigo que repete o do artigo."""
        from packtools.sps.validation.article_contribs import (
            validate_sub_article_contrib_ids_are_unique,
        )

        xmltree = etree.fromstring(
            '<article article-type="research-article">'
            "<front><article-meta><contrib-group>"
            '<contrib id="c1" rid="x1"><name><surname>Silva</surname></name></contrib>'
            "</contrib-group></article-meta></front>"
            '<sub-article article-type="reviewer-report" id="s1"><front-stub><contrib-group>'
            '<contrib id="c1" rid="x1"><name><surname>Souza</surname></name></contrib>'
            "</contrib-group></front-stub></sub-article>"
            "</article>"
        )
        expected = {
            "pt_BR": (
                (
                    'Linha 1: O @id de <contrib id="c1" rid="x1"> em <sub-article article-type="reviewer-report" id="s1"> repete um valor já usado no artigo principal (linha 1): c1',
                    'Cada @id deve ser único no XML. Use outro valor, por exemplo "c1-s1"',
                ),
                (
                    'Linha 1: O @rid de <contrib id="c1" rid="x1"> em <sub-article article-type="reviewer-report" id="s1"> repete um valor já usado no artigo principal (linha 1): x1',
                    'Use outro valor, por exemplo "x1-s1"',
                ),
            ),
            "es": (
                (
                    'Línea 1: El @id de <contrib id="c1" rid="x1"> en <sub-article article-type="reviewer-report" id="s1"> repite un valor ya usado en el artículo principal (línea 1): c1',
                    'Cada @id debe ser único en el XML. Use otro valor, por ejemplo "c1-s1"',
                ),
                (
                    'Línea 1: El @rid de <contrib id="c1" rid="x1"> en <sub-article article-type="reviewer-report" id="s1"> repite un valor ya usado en el artículo principal (línea 1): x1',
                    'Use otro valor, por ejemplo "x1-s1"',
                ),
            ),
        }
        for locale, texts in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return list(
                        validate_sub_article_contrib_ids_are_unique(
                            xmltree, {"subarticle_collab_id_error_level": "ERROR"}
                        )
                    )

                results = Context().run(validate)
                self.assertEqual(
                    texts,
                    tuple((r["message"], r["advice"]) for r in results),
                )

    def test_catalogs_translate_reference_source_and_title_advice(self):
        # #1519 / #1512: sem partes em inglês interpoladas na orientação
        from packtools.sps.validation.references import ReferencesValidation

        xmltree = etree.fromstring(
            '<article article-type="research-article"><back><ref-list>\n'
            '<ref id="B12"><mixed-citation>Silva J. 2010.</mixed-citation>\n'
            '<element-citation publication-type="journal"><year>2010</year>'
            "</element-citation></ref></ref-list></back></article>"
        )
        rules = rules_for("references")
        params = {**rules, "publication_type_requires": {"journal": ["source", "article-title"]}}
        ec = '<element-citation publication-type="journal">'
        levels = {
            "reference source": rules["source_error_level"],
            "reference article-title": rules["article_title_error_level"],
        }
        expected = {
            ("pt_BR", "reference source"): (
                f"Linha 3: Referência B12: {ec} não tem <source>",
                f"Acrescente <source>Cadernos de Saúde Pública</source> dentro de {ec}",
            ),
            ("pt_BR", "reference article-title"): (
                f"Linha 3: Referência B12: {ec} não tem <article-title>",
                f"Acrescente <article-title> dentro de {ec}",
            ),
            ("es", "reference source"): (
                f"Línea 3: Referencia B12: {ec} no tiene <source>",
                f"Agregue <source>Cadernos de Saúde Pública</source> dentro de {ec}",
            ),
            ("es", "reference article-title"): (
                f"Línea 3: Referencia B12: {ec} no tiene <article-title>",
                f"Agregue <article-title> dentro de {ec}",
            ),
        }
        for (locale, title), (message, advice) in expected.items():
            with self.subTest(locale=locale, title=title):

                def validate():
                    i18n.set_locale(locale)
                    return [
                        item
                        for item in ReferencesValidation(xmltree, params).validate()
                        if item["title"] == title
                    ]

                results = Context().run(validate)
                self.assertEqual(1, len(results))
                self.assertEqual(levels[title], results[0]["response"])
                self.assertEqual(3, results[0]["line"])
                self.assertEqual(message, results[0]["message"])
                self.assertEqual(advice, results[0]["advice"])

    def test_catalogs_translate_reference_publisher_name_advice(self):
        # revisão do #1597: <publisher-name> exigido em referências de livro
        from packtools.sps.validation.references import ReferencesValidation

        xmltree = etree.fromstring(
            '<article article-type="research-article"><back><ref-list>\n'
            '<ref id="B1"><mixed-citation>Silva J. Saúde. 2010.</mixed-citation>\n'
            '<element-citation publication-type="book"><person-group>'
            "<collab>OMS</collab></person-group><source>Saúde</source>"
            "<year>2010</year></element-citation></ref></ref-list></back></article>"
        )
        rules = rules_for("references")
        ec = '<element-citation publication-type="book">'
        example = "<publisher-name>Editora Fiocruz</publisher-name>"
        expected = {
            "pt_BR": (
                f"Linha 3: Referência B1: {ec} não tem <publisher-name>",
                f"Acrescente {example} dentro de {ec}",
            ),
            "es": (
                f"Línea 3: Referencia B1: {ec} no tiene <publisher-name>",
                f"Agregue {example} dentro de {ec}",
            ),
        }
        for locale, (message, advice) in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return [
                        item
                        for item in ReferencesValidation(xmltree, rules).validate()
                        if item["title"] == "reference publisher-name"
                    ]

                results = Context().run(validate)
                self.assertEqual(1, len(results))
                self.assertEqual(rules["publisher_name_error_level"], results[0]["response"])
                self.assertEqual(message, results[0]["message"])
                self.assertEqual(advice, results[0]["advice"])

    def test_catalogs_translate_funding_statement_mismatch(self):
        xmltree = etree.fromstring(
            '<article article-type="research-article" xml:lang="en">'
            "<front><article-meta><funding-group>"
            "<award-group><funding-source>FAPESP</funding-source></award-group>"
            "<funding-statement>Texto diferente</funding-statement>"
            "</funding-group></article-meta></front>"
            "<back><ack><p>Supported by FAPESP.</p></ack></back></article>"
        )
        expected = {
            "pt_BR": (
                "Linha 1: <funding-statement> não corresponde aos textos de financiamento do documento",
                "O texto originalmente marcado em nota ou agradecimento que contenha a informação de apoio, "
                "financiamento ou declaração negativa de financiamento deve ser replicado em "
                '<funding-statement>. Textos encontrados: <ack>: "Supported by FAPESP."',
            ),
            "es": (
                "Línea 1: <funding-statement> no corresponde a los textos de financiamiento del documento",
                "El texto originalmente marcado en nota o agradecimiento que contenga la información de apoyo, "
                "financiamiento o declaración negativa de financiamiento debe replicarse en "
                '<funding-statement>. Textos encontrados: <ack>: "Supported by FAPESP."',
            ),
        }
        for locale, (message, advice) in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return [
                        r
                        for r in FundingGroupValidation(xmltree).validate()
                        if r["title"] == "<funding-statement> matches ack or funding note"
                    ][0]

                result = Context().run(validate)
                self.assertEqual(message, result["message"])
                self.assertEqual(advice, result["advice"])

    def test_catalogs_translate_missing_funding_statement_with_texts(self):
        xmltree = etree.fromstring(
            '<article article-type="research-article" xml:lang="en">'
            "<front><article-meta><funding-group>"
            "<award-group><funding-source>FAPESP</funding-source></award-group>"
            "</funding-group></article-meta></front>"
            "<back><ack><p>Supported by FAPESP.</p></ack></back></article>"
        )
        expected = {
            "pt_BR": "Adicione <funding-statement> dentro de <funding-group>. O texto originalmente marcado em "
            "nota ou agradecimento que contenha a informação de apoio, financiamento ou declaração negativa "
            'de financiamento deve ser replicado em <funding-statement>. Textos encontrados: <ack>: "Supported by FAPESP."',
            "es": "Agregue <funding-statement> dentro de <funding-group>. El texto originalmente marcado en "
            "nota o agradecimiento que contenga la información de apoyo, financiamiento o declaración negativa "
            'de financiamiento debe replicarse en <funding-statement>. Textos encontrados: <ack>: "Supported by FAPESP."',
        }
        for locale, advice in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return [
                        r
                        for r in FundingGroupValidation(xmltree).validate()
                        if r["title"] == "<funding-statement>"
                    ][0]

                result = Context().run(validate)
                self.assertEqual(advice, result["advice"])

    def test_catalogs_translate_award_id_content(self):
        xmltree = etree.fromstring(
            '<article article-type="research-article" xml:lang="en">'
            "<front><article-meta><funding-group><award-group>"
            "<funding-source>FAPESP</funding-source>"
            "<award-id>2012/50157-0; 2018/13076-9</award-id><award-id/>"
            "</award-group></funding-group></article-meta></front></article>"
        )
        expected = {
            "pt_BR": (
                "Linha 1: <award-id> tem 2 números de contrato: 2012/50157-0, 2018/13076-9",
                "Marque cada número de contrato em um <award-id> próprio: 2012/50157-0, 2018/13076-9",
                "Marque o número de contrato em <award-id> ou remova o elemento",
            ),
            "es": (
                "Línea 1: <award-id> tiene 2 números de contrato: 2012/50157-0, 2018/13076-9",
                "Marque cada número de contrato en su propio <award-id>: 2012/50157-0, 2018/13076-9",
                "Marque el número de contrato en <award-id> o elimine el elemento",
            ),
        }
        for locale, (message, advice, empty_advice) in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return [
                        r
                        for r in FundingGroupValidation(xmltree).validate()
                        if r["title"] == "award-id content"
                    ]

                many, empty = Context().run(validate)
                self.assertEqual(message, many["message"])
                self.assertEqual(advice, many["advice"])
                self.assertEqual(empty_advice, empty["advice"])

    def test_catalogs_translate_contract_number_different_from_award_id(self):
        xmltree = etree.fromstring(
            '<article article-type="research-article" xml:lang="en">'
            "<front><article-meta><funding-group><award-group>"
            "<funding-source>FAPESP</funding-source>"
            "<award-id>2023/12231–90</award-id>"
            "</award-group></funding-group></article-meta></front>"
            "<back><ack><p>FAPESP 2023/12231-90.</p></ack></back></article>"
        )
        expected = {
            "pt_BR": (
                'Linha 1: <p> cita "2023/12231-90", mas <award-id> tem "2023/12231–90". '
                'Caracteres diferentes (texto × <award-id>): "-" (U+002D) × "–" (U+2013)',
                "Escreva o número de contrato com exatamente os mesmos caracteres no texto e em <award-id>, "
                'inclusive traços e maiúsculas/minúsculas. Se "2023/12231-90" está correto, use '
                '<award-id>2023/12231-90</award-id>; senão, escreva "2023/12231–90" no texto',
            ),
            "es": (
                'Línea 1: <p> menciona "2023/12231-90", pero <award-id> tiene "2023/12231–90". '
                'Caracteres diferentes (texto × <award-id>): "-" (U+002D) × "–" (U+2013)',
                "Escriba el número de contrato con exactamente los mismos caracteres en el texto y en <award-id>, "
                'incluidos guiones y mayúsculas/minúsculas. Si "2023/12231-90" es correcto, use '
                '<award-id>2023/12231-90</award-id>; si no, escriba "2023/12231–90" en el texto',
            ),
        }
        for locale, (message, advice) in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return [
                        r
                        for r in FundingGroupValidation(xmltree).validate()
                        if r["title"] == "contract number in <award-id>"
                    ]

                (result,) = Context().run(validate)
                self.assertEqual(message, result["message"])
                self.assertEqual(advice, result["advice"])

    def test_catalogs_translate_sec_content_message_and_advice(self):
        from packtools.sps.validation.sec import XMLSecValidation

        xmltree = etree.fromstring(
            "<article><body>\n"
            "<sec><title>Results</title></sec>\n"
            "</body><back>\n"
            '<sec sec-type="supplementary-material"><title>Supplementary</title></sec>\n'
            "</back></article>"
        )
        expected = {
            "pt_BR": [
                (
                    "Linha 2: A seção <sec> tem 0 parágrafos <p> e 0 subseções <sec>; esperado pelo menos um parágrafo ou uma subseção",
                    "Marque o texto da seção com parágrafos <p> ou divida a seção em subseções <sec>",
                ),
                (
                    'Linha 4: A seção de material suplementar <sec sec-type="supplementary-material"> tem 0 <supplementary-material>; esperado um para cada item suplementar',
                    "Marque cada item suplementar com <supplementary-material> dentro desta seção",
                ),
            ],
            "es": [
                (
                    "Línea 2: La sección <sec> tiene 0 párrafos <p> y 0 subsecciones <sec>; se esperaba al menos un párrafo o una subsección",
                    "Marque el texto de la sección con párrafos <p> o divida la sección en subsecciones <sec>",
                ),
                (
                    'Línea 4: La sección de material suplementario <sec sec-type="supplementary-material"> tiene 0 <supplementary-material>; se esperaba uno por cada ítem suplementario',
                    "Marque cada ítem suplementario con <supplementary-material> dentro de esta sección",
                ),
            ],
        }
        for locale, texts in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return [
                        (item["message"], item["advice"])
                        for item in XMLSecValidation(xmltree).validate()
                        if item["title"] in ("sec content", "supplementary material sec content")
                    ]

                self.assertEqual(texts, Context().run(validate))

    def test_catalogs_translate_corresp_bold_advice(self):
        from packtools.sps.validation.author_notes import XMLAuthorNotesValidation

        xmltree = etree.fromstring(
            "<article><front><article-meta><author-notes>"
            '<corresp id="c1"><bold>Correspondence:</bold> a@b.org</corresp>'
            "</author-notes></article-meta></front></article>"
        )
        expected = {
            "pt_BR": 'Se o <bold> marca o rótulo de <corresp>, como "Autor correspondente:", substitua <corresp><bold> por <corresp><label>. A SPS 1.10 não permite <bold> para identificar rótulos de notas',
            "es": 'Si el <bold> marca la etiqueta de <corresp>, como "Autor de correspondencia:", reemplace <corresp><bold> con <corresp><label>. SPS 1.10 no permite <bold> para identificar etiquetas de notas',
        }
        for locale, adv_text in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return next(XMLAuthorNotesValidation(xmltree).validate())

                result = Context().run(validate)
                self.assertEqual(adv_text, result["advice"])

    def test_catalogs_translate_date_format_advice(self):
        # #1511: a quantidade de dígitos vem antes da palavra "dígitos"
        expected = {
            "pt_BR": 'Complete <{tag} date-type="{date_type}"><{label}> com {number} dígitos',
            "es": 'Complete <{tag} date-type="{date_type}"><{label}> con {number} dígitos',
        }
        msgid = 'Complete <{tag} date-type="{date_type}"><{label}> with {number}-digits'
        for locale, msgstr in expected.items():
            with self.subTest(locale=locale):
                translation = gettext.translation(
                    i18n.DOMAIN, i18n.LOCALE_DIR, languages=[locale]
                )
                self.assertEqual(msgstr, translation.gettext(msgid))

    def test_catalogs_translate_date_part_format(self):
        from packtools.sps.validation.dates import validate_date_parts_format_and_value

        rules = rules_for("article_dates")

        xmltree = etree.fromstring(
            '<article>\n<pub-date date-type="pub">'
            "<day>5</day><month>01</month><year>2024</year></pub-date></article>"
        )
        expected = {
            "pt_BR": (
                'Linha 2: O conteúdo "5" de <day> não segue o formato DD',
                'Corrija "5" seguindo o formato DD. Exemplo: 15',
            ),
            "es": (
                'Línea 2: El contenido "5" de <day> no sigue el formato DD',
                'Corrija "5" siguiendo el formato DD. Ejemplo: 15',
            ),
        }
        for locale, (message, advice) in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return list(
                        validate_date_parts_format_and_value(
                            xmltree.find("pub-date"), rules
                        )
                    )

                results = Context().run(validate)
                self.assertEqual(
                    ["year format", "month format", "day format"],
                    [item["title"] for item in results],
                )
                day = results[2]
                self.assertEqual(rules["day_format_error_level"], day["response"])
                self.assertEqual(message, day["message"])
                self.assertEqual(advice, day["advice"])
                self.assertEqual(2, day["line"])

    def test_spanish_catalog_translates_parameterized_validator_template(self):
        xmltree = etree.fromstring(
            """
            <article>
                <front>
                    <journal-meta>
                        <issn pub-type="epub">invalid</issn>
                    </journal-meta>
                </front>
            </article>
            """
        )

        def validate():
            i18n.set_locale("es")

            return [
                item
                for item in XMLJournalMetaValidation(xmltree).validate()
                if item["title"] == "ISSN format"
            ][0]

        result = Context().run(validate)

        self.assertTrue(result["message"].startswith("Línea "))
        self.assertIn('El contenido "invalid" de', result["message"])
        self.assertEqual(
            'Corrija "invalid": el ISSN tiene 4 dígitos, un guion y 4 '
            "caracteres más (dígitos, o X como el último), por ejemplo 1234-567X",
            result["advice"],
        )

    def test_product_and_parameterized_advice_contract_in_supported_locales(self):
        product_xml = etree.fromstring(
            '<article article-type="book-review" xml:lang="en"><front>'
            "<article-meta><product><source>Book</source></product>"
            "</article-meta></front></article>"
        )
        issn_xml = etree.fromstring(
            """
            <article>
                <front>
                    <journal-meta>
                        <issn pub-type="epub">invalid</issn>
                    </journal-meta>
                </front>
            </article>
            """
        )
        expectations = {
            "pt_BR": {
                "product": "Acrescente o atributo {attribute} em {element}. Exemplo: {example}",
                "issn": (
                    'Corrija "{value}": o ISSN tem 4 dígitos, um hífen e mais'
                    " 4 caracteres (dígitos, ou X como o último), por exemplo 1234-567X"
                ),
            },
            "es": {
                "product": "Agregue el atributo {attribute} a {element}. Ejemplo: {example}",
                "issn": (
                    'Corrija "{value}": el ISSN tiene 4 dígitos, un guion y 4'
                    " caracteres más (dígitos, o X como el último), por ejemplo 1234-567X"
                ),
            },
        }

        for locale, translated in expectations.items():
            with self.subTest(locale=locale):
                def validate():
                    i18n.set_locale(locale)
                    product = next(
                        ArticleProductValidation(
                            product_xml,
                            rules_for("product"),
                        ).validate()
                    )
                    issn = [
                        item
                        for item in XMLJournalMetaValidation(issn_xml).validate()
                        if item["title"] == "ISSN format"
                    ][0]
                    return product, issn

                product, issn = Context().run(validate)

                # resultados de result(): advice já vem no idioma ativo
                self.assertEqual(
                    translated["product"].format(
                        attribute="@product-type",
                        element="<product>",
                        example='<product product-type="book">',
                    ),
                    product["advice"],
                )
                self.assertEqual(
                    translated["issn"].format(value="invalid"), issn["advice"]
                )

    def test_message_params_preserve_controlled_values_in_all_locales(self):
        for locale in ("pt_BR", "es"):
            with self.subTest(locale=locale):
                def validate():
                    i18n.set_locale(locale)
                    return build_response(
                        title="CRediT taxonomy term",
                        parent={"parent": "article"},
                        item="role",
                        sub_item=None,
                        validation_type="exist",
                        is_valid=False,
                        expected="contributor role",
                        obtained="study design",
                        advice="Check the contributor role",
                        data=None,
                        error_level="CRITICAL",
                    )

                result = Context().run(validate)
                rendered = result["msg_text"].format(
                    **result["msg_params"]
                )

                self.assertEqual(
                    {
                        "obtained": "study design",
                        "expected": "contributor role",
                    },
                    result["msg_params"],
                )
                self.assertIn("study design", rendered)
                self.assertIn("contributor role", rendered)


if __name__ == "__main__":
    unittest.main()
