from packtools.sps.models.article_license import ArticleLicense

from packtools.sps.validation.exceptions import ValidationLicenseException
from packtools.sps.validation.utils import build_response
from packtools.sps import i18n


class ArticleLicenseValidation:
    def __init__(self,
                 xmltree,
                 tags_to_keep=None,
                 tags_to_keep_with_content=None,
                 tags_to_remove_with_content=None,
                 tags_to_convert_to_html=None
                 ):
        self.xmltree = xmltree
        self.article_license = ArticleLicense(
            xmltree,
            tags_to_keep=tags_to_keep,
            tags_to_keep_with_content=tags_to_keep_with_content,
            tags_to_remove_with_content=tags_to_remove_with_content,
            tags_to_convert_to_html=tags_to_convert_to_html
        )

    def validate_license(self, expected_value, error_level="ERROR"):
        """
        Checks whether the license data complies with the standard specified by the journal.

        XML input
        ---------
        <article xmlns:xlink="http://www.w3.org/1999/xlink">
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

        Params
        ------
        expected_value : dict, such as:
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

        Returns
        -------
        list of dict
            A list of dictionaries, such as:
            [
                {
                    'title': 'Article license validation',
                    'xpath': './permissions//license',
                    'validation_type': 'value in list',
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
                               "}, expected: {"
                               "'lang': 'en', "
                               "'link': 'http://creativecommons.org/licenses/by/4.0/', "
                               "'license_p': 'This is an article published in open access under a Creative Commons license.'"
                               "}",
                    'advice': None
                },
                ...
            ]
        """
        if not expected_value:
            raise ValidationLicenseException("Provide a dictionary with license data for validation")

        obtained_value = self.article_license.licenses_by_lang

        for lang, data in obtained_value.items():
            obtained_license_p = {
                'lang': data.get('lang'),
                'link': data.get('link'),
                'license_p': data.get('license_p').get('plain_text')
            }
            expected_license_p = expected_value.get(lang)
            is_valid = expected_license_p == obtained_license_p
            expected_value_msg = expected_value.get(
                lang) if is_valid else 'License data that matches the language {}'.format(lang)

            if expected_license_p is None:
                advice = (
                    "Provide license data that is consistent with the language: "
                    f"{lang} and standard adopted by the journal"
                )
                advice_text = (
                    i18n._("Provide license data that is consistent with the language: "
                    "{lang} and standard adopted by the journal")
                )
                advice_params = {"lang": lang}
            else:
                advice = (
                    "Mark license information with "
                    '<license license-type="open-access" '
                    f'xlink:href={expected_license_p["link"]} '
                    f'xml:lang={expected_license_p["lang"]}>'
                    f'<license-p>{expected_license_p["license_p"]}</license-p>'
                    "</license>"
                )
                advice_text = (
                    i18n._("Mark license information with "
                    '<license license-type="open-access" xlink:href={link} '
                    "xml:lang={lang}>"
                    "<license-p>{license_p}</license-p></license>")
                )
                advice_params = expected_license_p

            yield build_response(
                title='Article license validation',
                parent={
                    "parent": data.get("parent"),
                    "parent_id": data.get("parent_id"),
                    "parent_article_type": data.get("parent_article_type"),
                    "parent_lang": data.get("parent_lang"),
                },
                item="permissions",
                sub_item="license",
                validation_type="value",
                is_valid=is_valid,
                expected=expected_value_msg,
                obtained=obtained_license_p,
                advice=advice,
                data=obtained_license_p,
                error_level=error_level,
                advice_text=advice_text,
                advice_params=advice_params,
            )

    def _license_code_not_checked(self, error_level):
        licenses = list(self.article_license.licenses)
        codes = sorted({item["code"] for item in licenses if item.get("code")})
        obtained = ", ".join(codes) or None
        return build_response(
            title='Article license code validation',
            parent={
                "parent": "article",
                "parent_id": None,
                "parent_article_type": self.xmltree.find(".").get("article-type"),
                "parent_lang": self.xmltree.find(".").get("{http://www.w3.org/XML/1998/namespace}lang"),
            },
            item="permissions",
            sub_item="license",
            validation_type="value",
            is_valid=False,
            expected="journal license code",
            obtained=obtained,
            advice="Unable to check the license code because the journal license code was not provided",
            data=licenses,
            error_level=error_level,
            message_text=i18n._(
                "Got {obtained}, but the license code could not be checked "
                "because the journal license code was not provided"
            ),
            message_params={"obtained": obtained},
            advice_text=i18n._(
                "Unable to check the license code because the journal license code was not provided"
            ),
            advice_params={},
        )

    def validate_license_code(self, expected_code, error_level="ERROR", unchecked_error_level="WARNING"):
        """
        Checks whether the license code complies with the values in code_list.

        XML input
        ---------
        <article xmlns:xlink="http://www.w3.org/1999/xlink">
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

        Params
        ------
        expected_code : str
            The journal license code. When it is not provided, yields a single
            response saying that the code could not be checked.

        Returns
        -------
        list of dict
            A list of dictionaries, such as:
            [
                {
                'title': 'Article license code validation',
                'xpath': './permissions//license',
                'validation_type': 'value',
                'response': 'OK',
                'expected_value': 'by',
                'got_value': 'by',
                'message': 'Got: by expected one item of this list: by',
                'advice': None
                },
                ...
            ]
        """
        if not expected_code:
            yield self._license_code_not_checked(unchecked_error_level)
            return

        for licenses in self.article_license.licenses:
            obtained_link = licenses.get('link')
            obtained_code = obtained_link.split('/')[4] if obtained_link else None
            is_valid = expected_code == obtained_code
            yield build_response(
                title='Article license code validation',
                parent={
                    "parent": licenses.get("parent"),
                    "parent_id": licenses.get("parent_id"),
                    "parent_article_type": licenses.get("parent_article_type"),
                    "parent_lang": licenses.get("parent_lang"),
                },
                item="permissions",
                sub_item="license",
                validation_type="value",
                is_valid=is_valid,
                expected=expected_code,
                obtained=obtained_code,
                advice=f'add <permissions><license xlink:href="http://creativecommons.org/licenses/VALUE/4.0/"> and replace VALUE with {expected_code}',
                data=licenses,
                error_level=error_level,
                advice_text=i18n._('add <permissions><license xlink:href="http://creativecommons.org/licenses/VALUE/4.0/"> and replace VALUE with {code}'),
                advice_params={"code": expected_code},
            )

    
    def validate(self, data):
        """
        Função que executa as validações da classe ArticleLicenseValidation.

        Returns:
            dict: Um dicionário contendo os resultados das validações realizadas.
        
        """        
        license_results = {'article_license_validation': 
                self.validate_license(data['expected_value_license'])
            }
        code_license_results = {'article_code_license_validation': 
                self.validate_license_code(
                    data['expected_license_code'], 
                    data['expected_license_version']
                )
            }
        license_results.update(code_license_results)
        return license_results      