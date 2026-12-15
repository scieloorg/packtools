import unittest
from contextvars import Context

from lxml import etree

from packtools.sps import i18n
from packtools.sps.validation.aff import FulltextAffiliationsValidation
from packtools.sps.validation.article_contribs import XMLContribsValidation
from packtools.sps.validation.ext_link import ExtLinkValidation
from packtools.sps.validation.fig import ArticleFigValidation
from packtools.sps.validation.references import ReferencesValidation
from packtools.sps.validation.sec import XMLSecValidation
from packtools.sps.validation.supplementary_material import (
    XmlSupplementaryMaterialValidation,
)
from tests.sps.validation.rules_for_tests import rules as rules_for


def render_message(result):
    # resultados de result() já trazem message traduzida; os antigos, o modelo
    if "msg_text" not in result:
        return result["message"]
    return result["msg_text"].format(**result["msg_params"])


class I18nMessageRenderingTest(unittest.TestCase):
    def test_editorial_translations_from_multilingual_csv(self):
        cases = [
            (
                "Unable to check if issue is registered",
                {},
                "Não é possível verificar se o fascículo está cadastrado",
                "No se puede comprobar si el fascículo está registrado",
            ),
            (
                "The DOI (<article-id pub-id-type=\"doi\">{xml_doi}</article-id>) "
                "is not registered for {expected}. It is registered for {registered}",
                {
                    "xml_doi": "10.1234/example",
                    "expected": "article A",
                    "registered": "article B",
                },
                "O DOI (<article-id pub-id-type=\"doi\">10.1234/example"
                "</article-id>) não está registrado para article A. Ele está "
                "registrado para article B",
                "El DOI (<article-id pub-id-type=\"doi\">10.1234/example"
                "</article-id>) no está registrado para article A. Está "
                "registrado para article B",
            ),
            (
                "Unable to check whether {subject} (<subj-group "
                "subj-group-type=\"heading\"><subject>{subject}</subject>"
                "</subj-group>) is a valid table of contents section "
                "because no sections were provided for the journal {journal}",
                {"subject": "Article", "journal": "Biota Neotropica"},
                "Não foi possível verificar se Article (<subj-group "
                "subj-group-type=\"heading\"><subject>Article</subject>"
                "</subj-group>) é uma seção de sumário válida porque não "
                "foram informadas seções para o periódico Biota Neotropica",
                "No se puede comprobar si Article (<subj-group "
                "subj-group-type=\"heading\"><subject>Article</subject>"
                "</subj-group>) es una sección válida de la tabla de "
                "contenido porque no se informaron secciones para la revista "
                "Biota Neotropica",
            ),
            (
                "{info}: {key} was not marked. Check whether {key} appears "
                "in {original}",
                {
                    "info": "(article - aff2)",
                    "key": "orgdiv1",
                    "original": "Universidade, Brasil.",
                },
                "(article - aff2): orgdiv1 não foi marcado. Verifique se "
                "orgdiv1 aparece em Universidade, Brasil.",
                "(article - aff2): orgdiv1 no fue marcado. Compruebe si "
                "orgdiv1 aparece en Universidade, Brasil.",
            ),
            (
                "Mark the reference year ({year}) with <year>; it must be "
                "earlier than or equal to {end_year}",
                {"year": "2013a", "end_year": "2026"},
                "Marque o ano da referência (2013a) com <year>; ele deve ser "
                "anterior ou igual a 2026",
                "Marque el año de la referencia (2013a) con <year>; debe ser "
                "anterior o igual a 2026",
            ),
            (
                "Got {obtained}, expected one of {expected}",
                {
                    "obtained": "translation",
                    "expected": "['research-article', 'review-article']",
                },
                "Obtido translation, esperado um dos seguintes valores: "
                "['research-article', 'review-article']",
                "Se obtuvo translation, se esperaba uno de los siguientes "
                "valores: ['research-article', 'review-article']",
            ),
            (
                "Missing <alt-text>. Provide a concise textual description "
                "of the visual element content.",
                {},
                "Falta o elemento <alt-text>. Forneça uma descrição textual "
                "concisa do conteúdo do elemento visual.",
                "Falta <alt-text>. Proporcione una descripción textual "
                "concisa del contenido del elemento visual.",
            ),
            (
                'Complete  specific-use="" in {xml} with valid value: '
                "{valid_values}",
                {
                    "xml": "<article>",
                    "valid_values": ["data-available"],
                },
                'Preencha specific-use="" em <article> com um valor válido: '
                "['data-available']",
                'Complete specific-use="" en <article> con un valor válido: '
                "['data-available']",
            ),
        ]

        for template, params, portuguese, spanish in cases:
            for locale, expected in (
                ("pt_BR", portuguese),
                ("es", spanish),
            ):
                with self.subTest(locale=locale, template=template):
                    def translate():
                        i18n.set_locale(locale)
                        return i18n._(template).format(**params)

                    self.assertEqual(expected, Context().run(translate))

    def test_reference_is_identified_in_message(self):
        xmltree = etree.fromstring(
            '<article article-type="research-article"><back><ref-list>'
            '<ref id="B2"><label>2</label><mixed-citation>2. Title.</mixed-citation>'
            '<element-citation publication-type="other"><year>2020</year>'
            "</element-citation></ref></ref-list></back></article>"
        )
        expected = {
            "en": 'Line 1: Reference B2 (2): <element-citation publication-type="other"> does not have <source>',
            "pt_BR": 'Linha 1: Referência B2 (2): <element-citation publication-type="other"> não tem <source>',
            "es": 'Línea 1: Referencia B2 (2): <element-citation publication-type="other"> no tiene <source>',
        }
        params = {"publication_type_requires": {"other": ["source"]}}

        for locale, message in expected.items():
            with self.subTest(locale=locale):
                def validate():
                    i18n.set_locale(locale)
                    return [
                        item
                        for item in ReferencesValidation(xmltree, params).validate()
                        if item["title"] == "reference source"
                    ][0]

                self.assertEqual(message, Context().run(validate)["message"])

    def test_default_reference_advice_is_localized(self):
        xmltree = etree.fromstring(
            '<article article-type="research-article"><back><ref-list>'
            '<ref id="B1"><mixed-citation>Title. 2020.</mixed-citation>'
            '<element-citation publication-type="other"><year>2020</year>'
            "</element-citation></ref></ref-list></back></article>"
        )
        expected = {
            "pt_BR": (
                'Linha 1: Referência B1: <element-citation publication-type="other"> não tem <source>',
                'Acrescente <source>Cadernos de Saúde Pública</source> dentro de <element-citation publication-type="other">',
            ),
            "es": (
                'Línea 1: Referencia B1: <element-citation publication-type="other"> no tiene <source>',
                'Agregue <source>Cadernos de Saúde Pública</source> dentro de <element-citation publication-type="other">',
            ),
        }
        params = {"publication_type_requires": {"other": ["source"]}}

        for locale, (translated_message, translated_advice) in expected.items():
            with self.subTest(locale=locale):
                def validate():
                    i18n.set_locale(locale)
                    return [
                        item
                        for item in ReferencesValidation(xmltree, params).validate()
                        if item["title"] == "reference source"
                    ][0]

                result = Context().run(validate)

                # message e advice já vêm no idioma ativo
                self.assertEqual(translated_message, result["message"])
                self.assertEqual(translated_advice, result["advice"])

    def test_missing_sec_title_message_is_localized(self):
        xmltree = etree.fromstring(
            '<article article-type="research-article" xml:lang="en">\n'
            "<body>\n"
            '<sec sec-type="methods"><p>Content.</p></sec>\n'
            "</body>\n"
            "</article>"
        )
        expected = {
            "pt_BR": (
                'Linha 3: <sec sec-type="methods"> não tem título, que é '
                "obrigatório para a acessibilidade",
                'Acrescente o título da seção dentro de <sec sec-type="methods">. '
                "Exemplo: <title>Methods</title>",
            ),
            "es": (
                'Línea 3: <sec sec-type="methods"> no tiene título, que es '
                "obligatorio para la accesibilidad",
                'Agregue el título de la sección dentro de <sec sec-type="methods">. '
                "Ejemplo: <title>Methods</title>",
            ),
        }

        for locale, (translated_message, translated_advice) in expected.items():
            with self.subTest(locale=locale):
                def validate():
                    i18n.set_locale(locale)
                    return next(XMLSecValidation(xmltree, {}).validate())

                result = Context().run(validate)

                # message e advice já vêm no idioma ativo
                self.assertEqual(translated_message, result["message"])
                self.assertEqual(translated_advice, result["advice"])

    def test_fallback_normalizes_nested_display_values_only(self):
        from packtools.sps.validation.utils import build_response

        obtained = {
            "funding-source": [
                "Institute affiliated\\n\\twith the Ministry",
            ],
            "award-id": [],
        }
        result = build_response(
            title="funding",
            parent={"parent": "article"},
            item="funding-group",
            sub_item=None,
            validation_type="exist",
            is_valid=False,
            expected="award-id and funding-source in award-group",
            obtained=obtained,
            advice="Review funding",
            advice_text="Review {funding}",
            advice_params={"funding": obtained},
            data=obtained,
            error_level="ERROR",
        )

        self.assertNotIn("\\n", result["msg_params"]["obtained"])
        self.assertNotIn("\\t", result["msg_params"]["obtained"])
        self.assertEqual(
            "Institute affiliated with the Ministry",
            result["adv_params"]["funding"]["funding-source"][0],
        )
        self.assertEqual(
            "Institute affiliated\\n\\twith the Ministry",
            result["got_value"]["funding-source"][0],
        )

    def test_affiliation_normalizes_values_and_localizes_prose(self):
        xmltree = etree.fromstring(
            '<article><front><article-meta><aff id="aff1">'
            '<institution content-type="original">Universidade Federal Rural da \n\t Amazônia, Belém</institution>'
            '<institution content-type="orgname">UFRA</institution>'
            "</aff></article-meta></front></article>"
        )
        expected_messages = {
            "pt_BR": (
                'Linha 2: <institution content-type="orgname"> tem "UFRA", '
                "que não está na afiliação original: "
                '"Universidade Federal Rural da Amazônia, Belém"'
            ),
            "es": (
                'Línea 2: <institution content-type="orgname"> tiene "UFRA", '
                "que no está en la afiliación original: "
                '"Universidade Federal Rural da Amazônia, Belém"'
            ),
        }

        for locale, expected_message in expected_messages.items():
            with self.subTest(locale=locale):
                def validate():
                    i18n.set_locale(locale)
                    return [
                        item
                        for item in FulltextAffiliationsValidation(
                            xmltree, {"country_codes_list": ["BR"]}
                        ).validate()
                        if item["title"] == "aff component in original"
                        and item["response"] != "OK"
                    ][0]

                result = Context().run(validate)

                self.assertEqual("UFRA", result["got_value"])
                self.assertEqual(expected_message, render_message(result))

    def test_missing_affiliation_component_does_not_render_none(self):
        xmltree = etree.fromstring(
            '<article><front><article-meta><aff id="aff1">'
            '<institution content-type="original">Universidade Federal Rural da Amazônia</institution>'
            "</aff></article-meta></front></article>"
        )

        def validate():
            i18n.set_locale("pt_BR")
            return next(
                item
                for item in FulltextAffiliationsValidation(
                    xmltree, {"country_codes_list": ["BR"]}
                ).validate()
                if item["title"] == "orgdiv1"
            )

        result = Context().run(validate)

        self.assertIsNone(result["got_value"])
        self.assertNotIn("None", render_message(result))
        self.assertEqual(
            'Linha 1: <aff id="aff1"> não tem <institution content-type="orgdiv1">',
            render_message(result),
        )

    def test_observed_messages_are_localized_and_keep_technical_tokens(self):
        expectations = {
            "pt_BR": {
                "fig": 'Linha 1: <fig id="f1"> não tem <graphic>',
                "url": (
                    'Linha 6: Em <ext-link ext-link-type="uri" '
                    'xlink:href="ftp://example.org/file">, a URL '
                    '"ftp://example.org/file" não começa por http:// ou https://'
                ),
                "title": (
                    'Linha 6: O texto "Leia mais" de <ext-link ext-link-type="uri" '
                    'xlink:href="ftp://example.org/file"> é genérico e não diz '
                    "para onde o link leva"
                ),
                "inline": "Linha 4: <inline-supplementary-material> não é permitido",
            },
            "es": {
                "fig": 'Línea 1: <fig id="f1"> no tiene <graphic>',
                "url": (
                    'Línea 6: En <ext-link ext-link-type="uri" '
                    'xlink:href="ftp://example.org/file">, la URL '
                    '"ftp://example.org/file" no comienza con http:// o https://'
                ),
                "title": (
                    'Línea 6: El texto "Leia mais" de <ext-link ext-link-type="uri" '
                    'xlink:href="ftp://example.org/file"> es genérico y no dice '
                    "adónde lleva el enlace"
                ),
                "inline": "Línea 4: <inline-supplementary-material> no está permitido",
            },
        }
        fig_xml = etree.fromstring('<article><body><fig id="f1"/></body></article>')
        ext_link_xml = etree.fromstring(
            """
            <article xmlns:xlink="http://www.w3.org/1999/xlink">
              <body>
                <p>
                  <ext-link ext-link-type="uri"
                            xlink:href="ftp://example.org/file">Leia mais</ext-link>
                </p>
              </body>
            </article>
            """
        )
        inline_xml = etree.fromstring(
            """
            <article>
              <body>
                <inline-supplementary-material>Figure S1</inline-supplementary-material>
              </body>
            </article>
            """
        )

        for locale, expected in expectations.items():
            with self.subTest(locale=locale):
                def validate():
                    i18n.set_locale(locale)
                    ext_links = {
                        r["title"]: r
                        for r in ExtLinkValidation(ext_link_xml, rules_for("ext_link")).validate()
                    }
                    return {
                        "fig": [
                            item
                            for item in ArticleFigValidation(fig_xml).validate()
                            if item["title"] == "<graphic>"
                        ][0],
                        "url": ext_links["@xlink:href URL format"],
                        "title": ext_links["descriptive link text"],
                        "inline": next(
                            XmlSupplementaryMaterialValidation(
                                inline_xml,
                                rules_for("supplementary_material", "supplementary_materials_rules"),
                            ).validate_prohibited_inline()
                        ),
                    }

                results = Context().run(validate)

                for key, result in results.items():
                    self.assertEqual(expected[key], render_message(result))
                    self.assertNotIn("None", render_message(result))

                self.assertEqual(
                    "<graphic>",
                    results["fig"]["expected_value"],
                )
                self.assertEqual(
                    "URL starting with http:// or https://",
                    results["url"]["expected_value"],
                )
                self.assertEqual(
                    "descriptive text or @xlink:title",
                    results["title"]["expected_value"],
                )
                self.assertEqual(
                    "No <inline-supplementary-material>",
                    results["inline"]["expected_value"],
                )


    def test_translation_credit_consistency_is_localized(self):
        # revisão do #1596: CRediT só na tradução
        xmltree = etree.fromstring(
            '<article article-type="research-article" xml:lang="pt">'
            "<front><article-meta><contrib-group><contrib contrib-type=\"author\">"
            "<name><surname>Silva</surname></name><role>conceituação</role>"
            "</contrib></contrib-group></article-meta></front>"
            '<sub-article article-type="translation" id="s1" xml:lang="en">'
            "<front-stub><contrib-group><contrib contrib-type=\"author\">"
            "<name><surname>Silva</surname></name>"
            '<role content-type="https://credit.niso.org/contributor-roles/conceptualization/">'
            "conceptualization</role></contrib></contrib-group></front-stub></sub-article>"
            "</article>"
        )
        example = (
            '<role content-type="https://credit.niso.org/contributor-roles/conceptualization/">'
            "Conceptualization</role>"
        )
        expected = {
            "pt_BR": (
                "Linha 1: Os contribuidores do original (pt) não usam a taxonomia CRediT em "
                "<role>, mas os da tradução (en) usam (linha 1)",
                "Use a taxonomia CRediT no original (pt) como na tradução (en): acrescente a "
                "cada <role> do original o @content-type com a URI do termo CRediT "
                f"correspondente. Exemplo: {example}",
            ),
            "es": (
                "Línea 1: Los contribuyentes del original (pt) no usan la taxonomía CRediT en "
                "<role>, pero los de la traducción (en) sí la usan (línea 1)",
                "Use la taxonomía CRediT en el original (pt) como en la traducción (en): "
                "agregue a cada <role> del original el @content-type con la URI del término "
                f"CRediT correspondiente. Ejemplo: {example}",
            ),
        }
        rules = rules_for("article_contribs")
        for locale, (message, advice) in expected.items():
            with self.subTest(locale=locale):

                def validate():
                    i18n.set_locale(locale)
                    return [
                        item
                        for item in XMLContribsValidation(xmltree, rules).validate()
                        if item["title"] == "CRediT taxonomy consistency - translation"
                    ]

                results = Context().run(validate)
                self.assertEqual([rules["credit_consistency_error_level"]], [r["response"] for r in results])
                self.assertEqual(message, results[0]["message"])
                self.assertEqual(advice, results[0]["advice"])

if __name__ == "__main__":
    unittest.main()
