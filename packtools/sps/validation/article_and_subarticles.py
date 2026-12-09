"""
Validação dos atributos de ``<article>`` e ``<sub-article>`` (SPS 1.10):
idioma (``@xml:lang``), tipo (``@article-type``), versões SPS e JATS
(``@specific-use``, ``@dtd-version``), ordem no sumário
(``<article-id pub-id-type="other">``) e coerência entre o tipo do artigo e
a seção do sumário em inglês.

Os atributos de ``<response>`` são validados em ``response.py`` e a seção do
sumário em ``article_toc_sections.py``.
"""

import re

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.similarity_utils import how_similar
from packtools.sps.validation.xml_node import (
    XML_LANG,
    metadata,
    node_text,
    root_of,
    start_tag,
    translations,
)

DEFAULT_LANG_RULES = {
    "language_codes_list": ["pt", "en", "es"],
    "language_error_level": "CRITICAL",
}

DEFAULT_TYPE_RULES = {
    "article_type_list": [
        "research-article",
        "review-article",
        "editorial",
        "letter",
        "case-report",
        "brief-report",
        "rapid-communication",
    ],
    "sub_article_type_list": [
        "translation",
        "reviewer-report",
        "article-commentary",
        "letter",
        "reply",
    ],
    "article_type_error_level": "CRITICAL",
    "article_type_and_subject_expected_similarity": 0.6,
    "article_type_and_subject_expected_similarity_error_level": "ERROR",
}

DEFAULT_ID_RULES = {
    "id_other_error_level": "ERROR",
}

DEFAULT_VERSION_RULES = {
    "specific_use_list": {
        "sps-1.1": ["1.0"],
        "sps-1.2": ["1.0"],
        "sps-1.3": ["1.0"],
        "sps-1.4": ["1.0"],
        "sps-1.5": ["1.0"],
        "sps-1.6": ["1.0"],
        "sps-1.7": ["1.0", "1.1"],
        "sps-1.8": ["1.0", "1.1"],
        "sps-1.9": ["1.1"],
        "sps-1.10": ["1.1", "1.2", "1.3"],
    },
    "jats_and_dtd_version_error_level": "CRITICAL",
    "current_sps_version": "sps-1.10",
    "previous_sps_version_error_level": "WARNING",
    "outdated_sps_version_error_level": "ERROR",
}


def article_and_sub_articles(xmltree):
    """``<article>`` e todos os ``<sub-article>``, em ordem de documento."""
    root = root_of(xmltree)
    return [root, *root.iter("sub-article")]


class ArticleLangValidation:
    """``@xml:lang`` de ``<article>`` e de cada ``<sub-article>``."""

    def __init__(self, xmltree, params):
        self.xmltree = xmltree
        self.params = {**DEFAULT_LANG_RULES, **(params or {})}

    def validate_language(self):
        languages = self.params["language_codes_list"] or []
        for doc in article_and_sub_articles(self.xmltree):
            if not doc.get(XML_LANG):
                yield checks.required_attribute(
                    doc,
                    "xml:lang",
                    self.params["language_error_level"],
                    example=f'<{doc.tag} xml:lang="{languages[0] if languages else "en"}">',
                    title=f"{doc.tag} language",
                )
                continue
            yield checks.allowed_value(
                doc,
                "xml:lang",
                languages,
                self.params["language_error_level"],
                title=f"{doc.tag} language",
            )



class ArticleTypeValidation:
    """
    ``@article-type`` de ``<article>`` e de cada ``<sub-article>`` e sua
    coerência com a seção do sumário em inglês.
    """

    def __init__(self, xmltree, params):
        self.xmltree = xmltree
        self.params = {**DEFAULT_TYPE_RULES, **(params or {})}

    def validate_article_type(self):
        for doc in article_and_sub_articles(self.xmltree):
            allowed = self.params[
                "sub_article_type_list" if doc.tag == "sub-article" else "article_type_list"
            ] or []
            if not doc.get("article-type"):
                yield checks.required_attribute(
                    doc,
                    "article-type",
                    self.params["article_type_error_level"],
                    example=f'<{doc.tag} article-type="{allowed[0] if allowed else "research-article"}">',
                    title=f"{doc.tag} article-type",
                )
                continue
            yield checks.allowed_value(
                doc,
                "article-type",
                allowed,
                self.params["article_type_error_level"],
                title=f"{doc.tag} article-type",
            )

    def english_subject(self):
        """``<subject>`` da seção do sumário em inglês (artigo ou tradução)."""
        root = root_of(self.xmltree)
        for doc in [root, *translations(root)]:
            if doc.get(XML_LANG) != "en":
                continue
            meta = metadata(doc)
            if meta is None:
                continue
            subject = meta.find("article-categories/subj-group/subject")
            if subject is not None and node_text(subject):
                return subject
        return None

    def validate_article_type_vs_subject_similarity(self):
        """
        O ``@article-type`` do artigo deve corresponder à seção do sumário em
        inglês, quando a seção se parece com algum dos tipos aceitos.
        """
        subject = self.english_subject()
        if subject is None:
            return
        root = root_of(self.xmltree)
        article_type = root.get("article-type")
        section = node_text(subject).split(":")[0].strip()
        minimum = float(self.params["article_type_and_subject_expected_similarity"] or 0.6)
        similar = [
            item
            for item in self.params["article_type_list"] or []
            if how_similar(item, section) > minimum
        ]
        if not similar:
            # a similaridade pode ser baixa e o tipo estar correto
            return
        yield result(
            root,
            title="article type and table of contents section",
            item="article",
            sub_item="@article-type",
            validation_type="similarity",
            is_valid=article_type in similar,
            error_level=self.params["article_type_and_subject_expected_similarity_error_level"],
            expected=similar,
            obtained=article_type,
            problem=N_('The article-type "{article_type}" does not match the table of contents section "{section}"'),
            advice=N_('Check whether article-type="{article_type}" and the section "{section}" are correct. For this section, the expected article-type is one of: {choices}'),
            params={
                "article_type": article_type,
                "section": section,
                "choices": ", ".join(similar),
            },
            related=[subject],
        )


ARTICLE_ORDER = re.compile(r"[0-9]{1,5}")


def is_article_order(value):
    """
    Ordem do artigo no sumário: de 1 a 99999, com até 5 dígitos de 0 a 9
    (``isdigit`` aceitaria "²", que ``int`` não converte).
    """
    return bool(ARTICLE_ORDER.fullmatch(value)) and int(value) > 0


class ArticleIdValidation:
    """Ordem do artigo no sumário: ``<article-id pub-id-type="other">``."""

    def __init__(self, xmltree, params):
        self.xmltree = xmltree
        self.params = {**DEFAULT_ID_RULES, **(params or {})}

    def validate_article_id_other(self):
        meta = metadata(root_of(self.xmltree))
        if meta is None:
            return
        for node in meta.findall('article-id[@pub-id-type="other"]'):
            response = checks.valid_format(
                node,
                None,
                is_article_order,
                self.params["id_other_error_level"],
                expected_format="a number from 1 to 99999, with up to 5 digits",
                example='<article-id pub-id-type="other">00012</article-id>',
                title="table of contents article order",
                item="article-id",
                sub_item='@pub-id-type="other"',
                # a descrição do formato faz parte das mensagens traduzidas
                problem=N_('The content "{value}" of {element} is not a number from 1 to 99999, with up to 5 digits'),
                advice=N_('Correct "{value}" with a number from 1 to 99999, with up to 5 digits. Example: {example}'),
            )
            if response:
                yield response



def sps_version_number(specific_use):
    """
    Converte o valor de @specific-use em número de versão comparável.

    "sps-1.10" vira (1, 10), e uma versão de correção, como "sps-1.10.1",
    conta como a versão original. Valor ausente ou fora do padrão vira None.
    """
    match = re.fullmatch(r"sps-(\d+)\.(\d+)(?:\.\d+)?", specific_use or "")
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


class JATSAndDTDVersionValidation:
    """Versões SPS (``@specific-use``) e JATS (``@dtd-version``) de ``<article>``."""

    def __init__(self, xml_tree, params):
        self.xml_tree = xml_tree
        self.root = root_of(xml_tree)
        self.specific_use = self.root.get("specific-use")
        self.dtd_version = self.root.get("dtd-version")
        self.params = {**DEFAULT_VERSION_RULES, **(params or {})}

    def validate(self):
        root = self.root
        sps_version = self.specific_use
        jats_version = self.dtd_version
        versions = self.params["specific_use_list"]
        expected_jats_versions = versions.get(sps_version) or []
        params = {
            "sps_version": sps_version,
            "jats_version": jats_version,
            "versions": ", ".join(versions),
            "jats_versions": ", ".join(expected_jats_versions),
            "current": self.params["current_sps_version"],
        }
        if not sps_version:
            problem = N_("{element} does not have the SPS version (attribute specific-use)")
            advice = N_('Add the SPS version to {element}. Example: <article specific-use="{current}">')
        elif sps_version not in versions:
            problem = N_('In {element}, "{sps_version}" is not a valid SPS version (attribute specific-use)')
            advice = N_('Replace specific-use="{sps_version}" with one of the SPS versions: {versions}')
        elif not jats_version:
            problem = N_("{element} does not have the JATS version (attribute dtd-version)")
            advice = N_('Add the JATS version to {element}. For {sps_version}, use one of: {jats_versions}. Example: <article dtd-version="{jats_example}">')
            params["jats_example"] = expected_jats_versions[-1]
        else:
            problem = N_('In {element}, the JATS version dtd-version="{jats_version}" is not compatible with the SPS version specific-use="{sps_version}"')
            advice = N_('For specific-use="{sps_version}", use dtd-version with one of the values: {jats_versions}')
        yield result(
            root,
            title="SPS and JATS versions",
            item="specific-use and dtd-version",
            validation_type="match",
            is_valid=jats_version in expected_jats_versions,
            error_level=self.params["jats_and_dtd_version_error_level"],
            expected=expected_jats_versions or list(versions),
            obtained={"specific-use": sps_version, "dtd-version": jats_version},
            problem=problem,
            advice=advice,
            params=params,
        )

    def validate_sps_version_is_current(self):
        """
        O conteúdo do XML é validado pelas regras da versão atual do SPS
        (current_sps_version). Duas versões são suportadas ao mesmo tempo, a
        atual e a imediatamente anterior, e a anterior vale por 6 meses depois
        do lançamento da atual (SPS 1.10, seção "Versão"). Um XML em versão
        anterior à atual recebe um aviso: a imediatamente anterior com
        previous_sps_version_error_level e as demais com
        outdated_sps_version_error_level.

        @specific-use ausente, fora do padrão ou posterior à versão atual não
        gera resultado aqui, porque validate() já aponta esses casos.
        """
        current = self.params["current_sps_version"]
        declared = self.specific_use
        current_number = sps_version_number(current)
        declared_number = sps_version_number(declared)
        if not current_number or not declared_number:
            return
        if declared_number > current_number:
            return

        earlier_numbers = [
            number
            for number in map(sps_version_number, self.params["specific_use_list"])
            if number and number < current_number
        ]
        previous_number = max(earlier_numbers, default=None)

        if declared_number == previous_number:
            error_level = self.params["previous_sps_version_error_level"]
        else:
            error_level = self.params["outdated_sps_version_error_level"]

        yield result(
            self.root,
            title="SPS version",
            item="article",
            sub_item="specific-use",
            validation_type="value",
            is_valid=declared_number == current_number,
            error_level=error_level,
            expected=current,
            obtained=declared,
            problem=N_("{element} uses {declared}, an earlier SPS version"),
            advice=N_(
                "{declared} is an earlier SPS version. The XML was validated "
                "against the rules of the current version, {current}. Update "
                "the markup to {current} and replace "
                '<article specific-use="{declared}"> with '
                '<article specific-use="{current}">'
            ),
            params={"declared": declared, "current": current},
        )
