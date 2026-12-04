import json
from unittest import TestCase
from lxml import etree

from packtools.sps.validation.article_license import ArticleLicenseValidation
from packtools.sps.validation.xml_validations import validate_open_science_actions
from packtools.sps.validation.xml_validator_rules import get_default_rules


class ArticleLicenseValidationTest(TestCase):
    def test_validate_license_3_expected_3_obtained_ok(self):
        self.maxDiff = None
        xmltree = etree.fromstring(
            """
            <article xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML" 
            dtd-version="1.0" article-type="research-article" xml:lang="pt">
            <front>
            <article-meta>
                <permissions>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="en">
                        <license-p>This is an article published in open access under a Creative Commons license.</license-p>
                    </license>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="pt">
                        <license-p>Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.</license-p>
                    </license>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="es">
                        <license-p>Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.</license-p>
                    </license>
                </permissions>
            </article-meta>
            </front>
            </article>
            """
        )
        self.article_license = ArticleLicenseValidation(xmltree)
        expected = [
            {
                'title': 'Article license validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'OK',
                'expected_value': {
                    'lang': 'en',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'This is an article published in open access under a Creative Commons license.'
                    },
                'got_value': {
                    'lang': 'en',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'This is an article published in open access under a Creative Commons license.'
                    },
                'message': "Got {"
                           "'lang': 'en', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'This is an article published in open access under a Creative Commons license.'"
                           "}, expected {"
                           "'lang': 'en', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'This is an article published in open access under a Creative Commons license.'"
                           "}",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': str({
                        'lang': 'en',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'This is an article published in open access under '
                            'a Creative Commons license.'
                        ),
                    }),
                    'expected': str({
                        'lang': 'en',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'This is an article published in open access under '
                            'a Creative Commons license.'
                        ),
                    }),
                },
                'advice': None,
                'adv_text': None,
                'adv_params': None,
                'data': {
                    'lang': 'en',
                    'license_p': 'This is an article published in open access under a Creative Commons license.',
                    'link': 'http://creativecommons.org/licenses/by/4.0/'
                },
            },
            {
                'title': 'Article license validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'OK',
                'expected_value': {
                    'lang': 'pt',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'
                },
                'got_value': {
                    'lang': 'pt',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'
                },
                'message': "Got {"
                           "'lang': 'pt', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'"
                           "}, expected {"
                           "'lang': 'pt', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'"
                           "}",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': str({
                        'lang': 'pt',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'Este é um artigo publicado em acesso aberto sob uma '
                            'licença Creative Commons.'
                        ),
                    }),
                    'expected': str({
                        'lang': 'pt',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'Este é um artigo publicado em acesso aberto sob uma '
                            'licença Creative Commons.'
                        ),
                    }),
                },
                'advice': None,
                'adv_text': None,
                'adv_params': None,
                'data': {
                    'lang': 'pt',
                    'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.',
                    'link': 'http://creativecommons.org/licenses/by/4.0/'
                },
            },
            {
                'title': 'Article license validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'OK',
                'expected_value': {
                    'lang': 'es',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'
                },
                'got_value': {
                    'lang': 'es',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'
                },
                'message': "Got {"
                           "'lang': 'es', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'"
                           "}, expected {"
                           "'lang': 'es', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'"
                           "}",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': str({
                        'lang': 'es',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'Este es un artículo publicado en acceso abierto bajo '
                            'una licencia Creative Commons.'
                        ),
                    }),
                    'expected': str({
                        'lang': 'es',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'Este es un artículo publicado en acceso abierto bajo '
                            'una licencia Creative Commons.'
                        ),
                    }),
                },
                'advice': None,
                'adv_text': None,
                'adv_params': None,
                'data': {
                    'lang': 'es',
                    'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.',
                    'link': 'http://creativecommons.org/licenses/by/4.0/'
                },
            },
        ]
        obtained = list(self.article_license.validate_license(
            {
                'en': {
                    'lang': 'en',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'This is an article published in open access under a Creative Commons license.'
                },
                'pt': {
                    'lang': 'pt',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'
                },
                'es': {
                    'lang': 'es',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'
                }
            }
        ))
        for i, item in enumerate(expected):
            with self.subTest(i):
                self.assertDictEqual(obtained[i], item)

    def test_validate_license_3_expected_1_obtained_ok(self):
        self.maxDiff = None
        xmltree = etree.fromstring(
            """
            <article xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML" 
            dtd-version="1.0" article-type="research-article" xml:lang="pt">
            <front>
            <article-meta>
                <permissions>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="en">
                        <license-p>This is an article published in open access under a Creative Commons license.</license-p>
                    </license>
                </permissions>
            </article-meta>
            </front>
            </article>
            """
        )
        self.article_license = ArticleLicenseValidation(xmltree)
        expected = [
            {
                'title': 'Article license validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'OK',
                'expected_value': {
                    'lang': 'en',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'This is an article published in open access under a Creative Commons license.'
                },
                'got_value': {
                    'lang': 'en',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'This is an article published in open access under a Creative Commons license.'
                },
                'message': "Got {"
                           "'lang': 'en', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'This is an article published in open access under a Creative Commons license.'"
                           "}, expected {"
                           "'lang': 'en', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'This is an article published in open access under a Creative Commons license.'"
                           "}",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': str({
                        'lang': 'en',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'This is an article published in open access under '
                            'a Creative Commons license.'
                        ),
                    }),
                    'expected': str({
                        'lang': 'en',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'This is an article published in open access under '
                            'a Creative Commons license.'
                        ),
                    }),
                },
                'advice': None,
                'adv_text': None,
                'adv_params': None,
                'data': {
                    'lang': 'en',
                    'license_p': 'This is an article published in open access under a Creative Commons license.',
                    'link': 'http://creativecommons.org/licenses/by/4.0/'
                },
            },
        ]
        obtained = list(self.article_license.validate_license(
            {
                'en': {
                    'lang': 'en',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'This is an article published in open access under a Creative Commons license.'
                },
                'pt': {
                    'lang': 'pt',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'
                },
                'es': {
                    'lang': 'es',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'
                }
            }
        ))
        for i, item in enumerate(expected):
            with self.subTest(i):
                self.assertDictEqual(obtained[i], item)

    def test_validate_license_3_expected_3_obtained_not_ok(self):
        self.maxDiff = None
        xmltree = etree.fromstring(
            """
            <article xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML" 
            dtd-version="1.0" article-type="research-article" xml:lang="pt">
            <front>
            <article-meta>
                <permissions>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="en">
                        <license-p>This is an article published in open access under a Creative Commons license.</license-p>
                    </license>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="pt">
                        <license-p>Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.</license-p>
                    </license>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="es">
                        <license-p>Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.</license-p>
                    </license>
                </permissions>
            </article-meta>
            </front>
            </article>
            """
        )
        self.article_license = ArticleLicenseValidation(xmltree)
        expected = [
            {
                'title': 'Article license validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'ERROR',
                'expected_value': 'License data that matches the language en',
                'got_value': {
                    'lang': 'en',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'This is an article published in open access under a Creative Commons license.'
                    },
                'message': "Got {"
                           "'lang': 'en', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'This is an article published in open access under a Creative Commons license.'"
                           "}, expected License data that matches the language en",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': str({
                        'lang': 'en',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'This is an article published in open access under '
                            'a Creative Commons license.'
                        ),
                    }),
                    'expected': 'License data that matches the language en',
                },
                'advice': 'Provide license data that is consistent with the language: en and standard adopted by the journal',
                'adv_text': (
                    'Provide license data that is consistent with the language: '
                    '{lang} and standard adopted by the journal'
                ),
                'adv_params': {'lang': 'en'},
                'data': {
                    'lang': 'en',
                    'license_p': 'This is an article published in open access under a Creative Commons license.',
                    'link': 'http://creativecommons.org/licenses/by/4.0/'
                },
            },
            {
                'title': 'Article license validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'OK',
                'expected_value': {
                    'lang': 'pt',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'
                },
                'got_value': {
                    'lang': 'pt',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'
                },
                'message': "Got {"
                           "'lang': 'pt', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'"
                           "}, expected {"
                           "'lang': 'pt', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'"
                           "}",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': str({
                        'lang': 'pt',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'Este é um artigo publicado em acesso aberto sob uma '
                            'licença Creative Commons.'
                        ),
                    }),
                    'expected': str({
                        'lang': 'pt',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'Este é um artigo publicado em acesso aberto sob uma '
                            'licença Creative Commons.'
                        ),
                    }),
                },
                'advice': None,
                'adv_text': None,
                'adv_params': None,
                'data': {
                    'lang': 'pt',
                    'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.',
                    'link': 'http://creativecommons.org/licenses/by/4.0/'
                },
            },
            {
                'title': 'Article license validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'OK',
                'expected_value': {
                    'lang': 'es',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'
                },
                'got_value': {
                    'lang': 'es',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'
                },
                'message': "Got {"
                           "'lang': 'es', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'"
                           "}, expected {"
                           "'lang': 'es', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'"
                           "}",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': str({
                        'lang': 'es',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'Este es un artículo publicado en acceso abierto bajo '
                            'una licencia Creative Commons.'
                        ),
                    }),
                    'expected': str({
                        'lang': 'es',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'Este es un artículo publicado en acceso abierto bajo '
                            'una licencia Creative Commons.'
                        ),
                    }),
                },
                'advice': None,
                'adv_text': None,
                'adv_params': None,
                'data': {
                    'lang': 'es',
                    'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.',
                    'link': 'http://creativecommons.org/licenses/by/4.0/'
                },
            },
        ]
        obtained = list(self.article_license.validate_license(
            {
                'pt': {
                    'lang': 'pt',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'
                },
                'es': {
                    'lang': 'es',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'
                }
            }
        ))
        for i, item in enumerate(expected):
            with self.subTest(i):
                self.assertDictEqual(obtained[i], item)

    def test_validate_license_3_expected_1_obtained_not_ok(self):
        self.maxDiff = None
        xmltree = etree.fromstring(
            """
            <article xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML" 
            dtd-version="1.0" article-type="research-article" xml:lang="pt">
            <front>
            <article-meta>
                <permissions>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="en">
                        <license-p>This is an article published in open access under a Creative Commons license.</license-p>
                    </license>
                </permissions>
            </article-meta>
            </front>
            </article>
            """
        )
        self.article_license = ArticleLicenseValidation(xmltree)
        expected = [
            {
                'title': 'Article license validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'ERROR',
                'expected_value': 'License data that matches the language en',
                'got_value': {
                    'lang': 'en',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'This is an article published in open access under a Creative Commons license.'
                    },
                'message': "Got {"
                           "'lang': 'en', "
                           "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                           "'license_p': 'This is an article published in open access under a Creative Commons license.'"
                           "}, expected License data that matches the language en",
                'advice': 'Provide license data that is consistent with the language: en and standard adopted by the journal',
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': str({
                        'lang': 'en',
                        'link': 'http://creativecommons.org/licenses/by/4.0/',
                        'license_p': (
                            'This is an article published in open access under '
                            'a Creative Commons license.'
                        ),
                    }),
                    'expected': 'License data that matches the language en',
                },
                'adv_text': (
                    'Provide license data that is consistent with the language: '
                    '{lang} and standard adopted by the journal'
                ),
                'adv_params': {'lang': 'en'},
                'data': {
                    'lang': 'en',
                    'license_p': 'This is an article published in open access under a Creative Commons license.',
                    'link': 'http://creativecommons.org/licenses/by/4.0/'
                },
            },
        ]
        obtained = list(self.article_license.validate_license(
            {
                'pt': {
                    'lang': 'pt',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'
                },
                'es': {
                    'lang': 'es',
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'license_p': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'
                }
            }
        ))
        for i, item in enumerate(expected):
            with self.subTest(i):
                self.assertDictEqual(obtained[i], item)

    def test_validate_license_code_ok(self):
        self.maxDiff = None
        xmltree = etree.fromstring(
            """
            <article xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML" 
            dtd-version="1.0" article-type="research-article" xml:lang="pt">
            <front>
            <article-meta>
                <permissions>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="en">
                        <license-p>This is an article published in open access under a Creative Commons license.</license-p>
                    </license>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="pt">
                        <license-p>Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.</license-p>
                    </license>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="es">
                        <license-p>Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.</license-p>
                    </license>
                </permissions>
            </article-meta>
            </front>
            </article>
            """
        )
        self.article_license = ArticleLicenseValidation(xmltree)
        expected = [
            {
                'title': 'Article license code validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'OK',
                'expected_value': 'by',
                'got_value': 'by',
                'message': "Got by, expected by",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': 'by',
                    'expected': 'by',
                },
                'advice': None,
                'adv_text': None,
                'adv_params': None,
                'data': {
                    'lang': 'en',
                    'license_p': {
                        'html_text': 'This is an article published in open access under a Creative Commons license.',
                        'plain_text': 'This is an article published in open access under a Creative Commons license.',
                        'text': 'This is an article published in open access under a Creative Commons license.'
                    },
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'parent': 'article',
                    'parent_article_type': "research-article",
                    'parent_id': None,
                    'parent_lang': "pt",
                    'type': 'open-access',
                    'code': 'by',
                    'original_article_type': 'research-article',
                }
            },
            {
                'title': 'Article license code validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'OK',
                'expected_value': 'by',
                'got_value': 'by',
                'message': "Got by, expected by",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': 'by',
                    'expected': 'by',
                },
                'advice': None,
                'adv_text': None,
                'adv_params': None,
                'data': {
                    'lang': 'pt',
                    'license_p': {
                        'html_text': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.',
                        'plain_text': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.',
                        'text': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'
                    },
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'parent': 'article',
                    'parent_article_type': "research-article",
                    'parent_id': None,
                    'parent_lang': "pt",
                    'type': 'open-access',
                    'code': 'by',
                    'original_article_type': 'research-article',
                }
            },
            {
                'title': 'Article license code validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'OK',
                'expected_value': 'by',
                'got_value': 'by',
                'message': "Got by, expected by",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': 'by',
                    'expected': 'by',
                },
                'advice': None,
                'adv_text': None,
                'adv_params': None,
                'data': {
                    'lang': 'es',
                    'license_p': {
                        'html_text': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.',
                        'plain_text': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.',
                        'text': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'
                    },
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'parent': 'article',
                    'parent_article_type': "research-article",
                    'parent_id': None,
                    'parent_lang': "pt",
                    'type': 'open-access',
                    'code': 'by',
                    'original_article_type': 'research-article',
                }
            },
            ]
        obtained = list(self.article_license.validate_license_code('by'))
        for i, item in enumerate(expected):
            with self.subTest(i):
                self.assertDictEqual(obtained[i], item)

    def test_validate_license_code_not_ok(self):
        self.maxDiff = None
        xmltree = etree.fromstring(
            """
            <article xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML" 
            dtd-version="1.0" article-type="research-article" xml:lang="pt">
            <front>
            <article-meta>
                <permissions>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="en">
                        <license-p>This is an article published in open access under a Creative Commons license.</license-p>
                    </license>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="pt">
                        <license-p>Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.</license-p>
                    </license>
                    <license license-type="open-access" 
                    xlink:href="http://creativecommons.org/licenses/by/4.0/" 
                    xml:lang="es">
                        <license-p>Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.</license-p>
                    </license>
                </permissions>
            </article-meta>
            </front>
            </article>
            """
        )
        self.article_license = ArticleLicenseValidation(xmltree)
        expected = [
            {
                'title': 'Article license code validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'ERROR',
                'expected_value': 'bye',
                'got_value': 'by',
                'message': "Got by, expected bye",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': 'by',
                    'expected': 'bye',
                },
                'advice': (
                    'add <permissions><license '
                    'xlink:href="http://creativecommons.org/licenses/VALUE/4.0/"> '
                    'and replace VALUE with bye'
                ),
                'adv_text': (
                    'add <permissions><license '
                    'xlink:href="http://creativecommons.org/licenses/VALUE/4.0/"> '
                    'and replace VALUE with {code}'
                ),
                'adv_params': {'code': 'bye'},
                'data': {
                    'lang': 'en',
                    'license_p': {
                        'html_text': 'This is an article published in open access under a Creative Commons license.',
                        'plain_text': 'This is an article published in open access under a Creative Commons license.',
                        'text': 'This is an article published in open access under a Creative Commons license.'
                    },
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'parent': 'article',
                    'parent_article_type': "research-article",
                    'parent_id': None,
                    'parent_lang': "pt",
                    'type': 'open-access',
                    'code': 'by',
                    'original_article_type': 'research-article',
                }
            },
            {
                'title': 'Article license code validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'ERROR',
                'expected_value': 'bye',
                'got_value': 'by',
                'message': "Got by, expected bye",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': 'by',
                    'expected': 'bye',
                },
                'advice': (
                    'add <permissions><license '
                    'xlink:href="http://creativecommons.org/licenses/VALUE/4.0/"> '
                    'and replace VALUE with bye'
                ),
                'adv_text': (
                    'add <permissions><license '
                    'xlink:href="http://creativecommons.org/licenses/VALUE/4.0/"> '
                    'and replace VALUE with {code}'
                ),
                'adv_params': {'code': 'bye'},
                'data': {
                    'lang': 'pt',
                    'license_p': {
                        'html_text': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.',
                        'plain_text': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.',
                        'text': 'Este é um artigo publicado em acesso aberto sob uma licença Creative Commons.'
                    },
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'parent': 'article',
                    'parent_article_type': "research-article",
                    'parent_id': None,
                    'parent_lang': "pt",
                    'type': 'open-access',
                    'code': 'by',
                    'original_article_type': 'research-article',
                }
            },
            {
                'title': 'Article license code validation',
                'parent': 'article',
                'parent_article_type': "research-article",
                'parent_id': None,
                'parent_lang': "pt",
                'item': 'permissions',
                'sub_item': 'license',
                'validation_type': 'value',
                'response': 'ERROR',
                'expected_value': 'bye',
                'got_value': 'by',
                'message': "Got by, expected bye",
                'msg_text': 'Got {obtained}, expected {expected}',
                'msg_params': {
                    'obtained': 'by',
                    'expected': 'bye',
                },
                'advice': (
                    'add <permissions><license '
                    'xlink:href="http://creativecommons.org/licenses/VALUE/4.0/"> '
                    'and replace VALUE with bye'
                ),
                'adv_text': (
                    'add <permissions><license '
                    'xlink:href="http://creativecommons.org/licenses/VALUE/4.0/"> '
                    'and replace VALUE with {code}'
                ),
                'adv_params': {'code': 'bye'},
                'data': {
                    'lang': 'es',
                    'license_p': {
                        'html_text': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.',
                        'plain_text': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.',
                        'text': 'Este es un artículo publicado en acceso abierto bajo una licencia Creative Commons.'
                    },
                    'link': 'http://creativecommons.org/licenses/by/4.0/',
                    'parent': 'article',
                    'parent_article_type': "research-article",
                    'parent_id': None,
                    'parent_lang': "pt",
                    'type': 'open-access',
                    'code': 'by',
                    'original_article_type': 'research-article',
                }
            },
            ]
        obtained = list(self.article_license.validate_license_code('bye'))
        for i, item in enumerate(expected):
            with self.subTest(i):
                self.assertDictEqual(obtained[i], item)


LICENSE_CODE_XML = """
<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="en">
    <front>
        <article-meta>
            <permissions>
                <license license-type="open-access" xlink:href="http://creativecommons.org/licenses/by/4.0/" xml:lang="en">
                    <license-p>This is an article published in open access under a Creative Commons license.</license-p>
                </license>
            </permissions>
        </article-meta>
    </front>
</article>
"""


class LicenseCodeWithoutJournalCodeTest(TestCase):
    def _license_code_results(self, journal_data):
        params = get_default_rules()
        params["journal_data"] = journal_data
        return [
            item
            for item in validate_open_science_actions(etree.fromstring(LICENSE_CODE_XML), params)
            if item["title"] == "Article license code validation"
        ]

    def test_without_journal_data_warns_that_license_code_was_not_checked(self):
        results = self._license_code_results(None)

        self.assertEqual(1, len(results))
        self.assertEqual("WARNING", results[0]["response"])
        self.assertEqual("by", results[0]["got_value"])
        self.assertEqual(
            "Unable to check the license code because the journal license code was not provided",
            results[0]["advice"],
        )

    def test_journal_data_without_license_code_warns_that_license_code_was_not_checked(self):
        results = self._license_code_results({"issues": []})

        self.assertEqual(1, len(results))
        self.assertEqual("WARNING", results[0]["response"])

    def test_with_journal_license_code_checks_the_code(self):
        results = self._license_code_results({"license_code": "by-nc"})

        self.assertEqual(1, len(results))
        self.assertEqual("CRITICAL", results[0]["response"])
        self.assertEqual("by-nc", results[0]["expected_value"])

    def test_validate_license_code_without_expected_code_warns(self):
        validator = ArticleLicenseValidation(etree.fromstring(LICENSE_CODE_XML))

        results = list(validator.validate_license_code(None))

        self.assertEqual(1, len(results))
        self.assertEqual("WARNING", results[0]["response"])

    def test_warning_without_journal_code_is_json_serializable(self):
        results = self._license_code_results(None)

        self.assertEqual(results[0], json.loads(json.dumps(results[0])))

    def test_incomplete_license_link_still_warns_and_runs_the_other_validations(self):
        for href in ("http://creativecommons.org", "license.pdf"):
            with self.subTest(href=href):
                xml = LICENSE_CODE_XML.replace(
                    "http://creativecommons.org/licenses/by/4.0/", href
                )
                params = get_default_rules()
                params["journal_data"] = None

                results = list(validate_open_science_actions(etree.fromstring(xml), params))
                license_code = [
                    item for item in results
                    if item["title"] == "Article license code validation"
                ]

                self.assertEqual(1, len(license_code))
                self.assertEqual("WARNING", license_code[0]["response"])
                self.assertIsNone(license_code[0]["got_value"])
                self.assertIn("edited-by", [item["title"] for item in results])

    def test_incomplete_license_link_with_journal_code_is_critical_and_runs_the_other_validations(self):
        for href in ("http://creativecommons.org", "license.pdf"):
            with self.subTest(href=href):
                xml = LICENSE_CODE_XML.replace(
                    "http://creativecommons.org/licenses/by/4.0/", href
                )
                params = get_default_rules()
                params["journal_data"] = {"license_code": "by"}

                results = list(validate_open_science_actions(etree.fromstring(xml), params))
                license_code = [
                    item for item in results
                    if item["title"] == "Article license code validation"
                ]

                self.assertEqual(1, len(license_code))
                self.assertEqual("CRITICAL", license_code[0]["response"])
                self.assertEqual("by", license_code[0]["expected_value"])
                self.assertIsNone(license_code[0]["got_value"])
                self.assertIn("edited-by", [item["title"] for item in results])
