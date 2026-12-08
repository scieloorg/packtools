"""
Validação de ``<aff>`` (SPS 1.10).

Valida os ``<aff>`` do ``<front>`` do artigo e do ``<front-stub>`` de cada
``<sub-article>`` e ``<response>``:

- ``@id``, ``<label>`` e os componentes da afiliação
  (``<institution content-type="original|orgname|orgdiv1|orgdiv2">``,
  ``<country>``, ``<state>``, ``<city>``), cada um com seu nível de erro;
- ``<country @country>``: código ISO 3166-1 alfa-2;
- ``<email>`` de ``<aff>`` também presente no texto original;
- os componentes marcados têm o mesmo texto que o original, e o original não
  tem partes sem marcação;
- nas traduções (``<sub-article article-type="translation">``), as regras de
  ``translation_aff_rules``, a mesma quantidade de ``<aff>`` do documento
  traduzido e a correspondência, pela ordem, entre cada ``<aff>`` e o
  original.
"""

import re
from difflib import SequenceMatcher

from packtools.sps.validation import checks
from packtools.sps.validation.result import N_, result
from packtools.sps.validation.xml_node import (
    documents,
    is_translation,
    node_text,
    own,
    start_tag,
)

DEFAULT_RULES = {
    "aff_components_error_level": "ERROR",
    "id_error_level": "CRITICAL",
    "label_error_level": "ERROR",
    "original_error_level": "CRITICAL",
    "orgname_error_level": "CRITICAL",
    "orgdiv1_error_level": "ERROR",
    "orgdiv2_error_level": "WARNING",
    "country_error_level": "CRITICAL",
    "country_code_error_level": "CRITICAL",
    "state_error_level": "CRITICAL",
    "city_error_level": "CRITICAL",
    "email_in_original_error_level": "ERROR",
    "translation_aff_rules": {
        "id_error_level": "CRITICAL",
        "label_error_level": "ERROR",
        "original_error_level": "CRITICAL",
        "orgname_error_level": "INFO",
        "country_error_level": "INFO",
        "country_code_error_level": "INFO",
        "state_error_level": "INFO",
        "city_error_level": "INFO",
        "email_in_original_error_level": "INFO",
    },
    "translation_qty_error_level": "CRITICAL",
    "translation_similarity_error_level": "WARNING",
    # o país é comparado pelo código (country_code); o nome muda com o idioma
    "min_expected_similarity": {
        "original": 0.5,
        "orgname": 1,
        "orgdiv1": 0.6,
        "orgdiv2": 0.6,
        "city": 0.6,
        "state": 0.6,
        "country_code": 1,
    },
    "country_codes_list": None,
    "autonomous_researcher_patterns": [
        "pesquisador autônomo",
        "pesquisador autonomo",
        "investigador autónomo",
        "investigador autonomo",
        "investigador independiente",
        "independent researcher",
        "autonomous researcher",
    ],
    "enable_autonomous_heuristics": False,
}

AFFS = "front//aff|front-stub//aff"

# componente: (xpath, marca usada nas mensagens, exemplo)
COMPONENTS = {
    "original": (
        'institution[@content-type="original"]',
        '<institution content-type="original">',
        '<institution content-type="original">full text of the affiliation, as in the article</institution>',
    ),
    "orgname": (
        'institution[@content-type="orgname"]',
        '<institution content-type="orgname">',
        '<institution content-type="orgname">name of the institution</institution>',
    ),
    "orgdiv1": (
        'institution[@content-type="orgdiv1"]',
        '<institution content-type="orgdiv1">',
        '<institution content-type="orgdiv1">division of the institution</institution>',
    ),
    "orgdiv2": (
        'institution[@content-type="orgdiv2"]',
        '<institution content-type="orgdiv2">',
        '<institution content-type="orgdiv2">subdivision of the institution</institution>',
    ),
    "country": ("country", "<country>", '<country country="BR">Brasil</country>'),
    "state": (
        'addr-line/state|addr-line/named-content[@content-type="state"]',
        "<state>",
        "<addr-line><state>state</state></addr-line>",
    ),
    "city": (
        'addr-line/city|addr-line/named-content[@content-type="city"]',
        "<city>",
        "<addr-line><city>city</city></addr-line>",
    ),
}

# componentes que, marcados, devem estar no texto original
MARKED_IN_ORIGINAL = ("orgname", "orgdiv1", "orgdiv2", "country", "state", "city")

COUNTRY_CODE = re.compile(r"^[A-Z]{2}$")


def component(aff, name):
    """Retorna o nó do componente, preferindo o que tem texto."""
    nodes = aff.xpath(COMPONENTS[name][0])
    for node in nodes:
        if node_text(node):
            return node
    return nodes[0] if nodes else None


def values(aff):
    """Texto de cada componente e o código do país."""
    data = {name: node_text(component(aff, name)) for name in COMPONENTS}
    country = aff.find("country")
    data["country_code"] = country.get("country") if country is not None else None
    return data


def is_autonomous_researcher(aff, rules):
    """
    Heurística: afiliação de pesquisador autônomo, que não tem instituição.
    Reconhece os textos de ``autonomous_researcher_patterns`` no original;
    com ``enable_autonomous_heuristics``, também país sem ``orgname``.
    """
    data = values(aff)
    original = (data["original"] or "").lower()
    if not original:
        return False
    if any(pattern.lower() in original for pattern in rules["autonomous_researcher_patterns"]):
        return True
    if rules["enable_autonomous_heuristics"]:
        return bool(data["country"]) and not data["orgname"]
    return False


def validate_aff_has_id(aff, rules):
    """``<aff>`` tem ``@id``."""
    yield checks.required_attribute(
        aff, "id", rules["id_error_level"], example='<aff id="aff1">'
    )


def validate_aff_has_label(aff, rules):
    """``<aff>`` tem ``<label>``."""
    yield checks.required_element(
        aff, "label", rules["label_error_level"], example="<label>1</label>"
    )


def validate_aff_has_required_components(aff, rules):
    """
    ``<aff>`` tem cada componente (original, ``orgname``, ``orgdiv1``,
    ``orgdiv2``, ``<country>``, ``<state>``, ``<city>``); ``orgname`` não é
    exigido de pesquisador autônomo.
    """
    autonomous = is_autonomous_researcher(aff, rules)
    for name, (xpath, child, example) in COMPONENTS.items():
        if name == "orgname" and autonomous:
            continue
        yield checks.required_element(
            aff,
            f"({xpath})[normalize-space()]",
            rules[f"{name}_error_level"],
            example=example,
            title=name,
            sub_item=child,
            expected=child,
            params={"child": child},
        )


def validate_country_code_is_allowed(aff, rules):
    """``<country @country>``: código ISO 3166-1 alfa-2."""
    country = aff.find("country")
    if country is None:
        return
    error_level = rules["country_code_error_level"]
    code = country.get("country")
    if not code:
        yield checks.required_attribute(
            country, "country", error_level, example='<country country="BR">Brasil</country>',
            title="country code",
        )
        return
    codes = rules["country_codes_list"]
    is_valid = code in codes if codes else bool(COUNTRY_CODE.match(code))
    yield result(
        country,
        title="country code",
        item="country",
        sub_item="@country",
        validation_type="value in list",
        is_valid=is_valid,
        error_level=error_level,
        expected="ISO 3166-1 alpha-2",
        obtained=code,
        problem=N_('In {element}, "{value}" is not a valid country code'),
        advice=N_('Replace "{value}" with the two-letter country code of ISO 3166-1, in capital letters, for example <country country="BR">Brasil</country>'),
        params={"value": code},
    )


def validate_aff_email_is_in_original(aff, rules):
    """O ``<email>`` de ``<aff>`` deve estar também no texto original."""
    email = aff.find("email")
    original = component(aff, "original")
    if email is None or not node_text(email) or not node_text(original):
        return
    value = node_text(email)
    yield result(
        email,
        title="email in original",
        item="institution",
        sub_item='@content-type="original"',
        validation_type="exist",
        is_valid=value in node_text(original),
        error_level=rules["email_in_original_error_level"],
        expected=value,
        obtained=node_text(original),
        related=[original],
        problem=N_('{element} has "{value}", which is not in the original affiliation (<institution content-type="original">)'),
        advice=N_('Add "{value}" to <institution content-type="original">: the email marked with <email> must also be in the original text of the affiliation'),
        params={"value": value},
    )


def _leftover(text):
    """Limpa a pontuação que sobra entre os trechos removidos."""
    text = re.sub(r"(\s*[,;]\s*)+", ", ", text)
    return text.strip(" ,;.-")


def validate_aff_components_match_original(aff, rules):
    """
    Os componentes marcados (``orgname``, ``orgdiv1``, ``orgdiv2``,
    ``<country>``, ``<state>``, ``<city>``) devem ter o mesmo texto que o
    original. Só há problema quando sobra texto no original sem marcação:
    então o componente com texto diferente do original, ou o componente que
    falta, explica o que sobrou.
    """
    original = component(aff, "original")
    original_text = node_text(original)
    if not original_text:
        return
    error_level = rules["aff_components_error_level"]

    remaining = original_text
    found, not_found, missing = [], [], []
    marked = [(name, component(aff, name)) for name in MARKED_IN_ORIGINAL]
    # o maior primeiro: senão um componente menor ("São Paulo") consome o
    # trecho de outro maior ("Universidade de São Paulo")
    for name, node in sorted(marked, key=lambda item: len(node_text(item[1]) or ""), reverse=True):
        text = node_text(node)
        if not text:
            missing.append(name)
        elif text in remaining:
            remaining = remaining.replace(text, "", 1)
            found.append((name, node))
        else:
            not_found.append((name, node))

    for name, node in found:
        yield result(
            node,
            title="aff component in original",
            item="institution",
            sub_item='@content-type="original"',
            validation_type="match",
            is_valid=True,
            error_level=error_level,
            expected=node_text(node),
            obtained=node_text(node),
            problem=None,
            advice=None,
        )

    leftover = _leftover(remaining)
    words = [word for word in leftover.split() if word.isalnum() and len(word) > 2]
    if not words:
        return

    for name, node in not_found:
        yield result(
            node,
            title="aff component in original",
            item="institution",
            sub_item='@content-type="original"',
            validation_type="match",
            is_valid=False,
            error_level=error_level,
            expected=original_text,
            obtained=node_text(node),
            related=[original],
            problem=N_('{element} has "{value}", which is not in the original affiliation: "{original}"'),
            advice=N_('Copy the text of {element} from the original affiliation, exactly as it is there'),
            params={"value": node_text(node), "original": original_text},
        )

    # o componente com texto diferente já explica o que sobrou
    if missing and not not_found:
        names = [COMPONENTS[name][1] for name in MARKED_IN_ORIGINAL if name in missing]
        yield result(
            original,
            title="aff component in original",
            item="institution",
            sub_item='@content-type="original"',
            validation_type="match",
            is_valid=False,
            error_level=error_level,
            expected="all parts of the original affiliation identified",
            obtained=leftover,
            related=[aff],
            problem=N_('{element} has text that is not identified by the other elements of <aff>: "{leftover}"'),
            advice=N_('If "{leftover}" is part of the affiliation, identify it in <aff> with {missing}, using the same text as in the original'),
            params={"leftover": leftover, "missing": ", ".join(names)},
        )


def similarity(main_value, translation):
    """Maior semelhança entre as palavras (em qualquer ordem) e o texto."""
    main_words = (main_value or "").upper().split()
    words = (translation or "").upper().split()
    by_words = SequenceMatcher(None, sorted(main_words), sorted(words)).ratio()
    by_text = SequenceMatcher(None, " ".join(main_words), " ".join(words)).ratio()
    return max(by_words, by_text)


def _field_label(field):
    if field == "country_code":
        return "<country @country>"
    return COMPONENTS[field][1]


def validate_translated_aff_matches_main_aff(main_aff, aff, rules):
    """
    ``aff`` (de uma tradução) deve corresponder a ``main_aff`` (o ``<aff>``
    na mesma posição no documento traduzido). Campos vazios na tradução não
    são comparados.
    """
    main_data, data = values(main_aff), values(aff)
    differences = []
    for field, minimum in rules["min_expected_similarity"].items():
        field = "country" if field == "country_name" else field
        if field not in data:
            continue
        main_value, value = main_data[field], data[field]
        if main_value and not value:
            continue
        if similarity(main_value, value) < minimum:
            differences.append(f'{_field_label(field)} "{main_value or ""}" / "{value or ""}"')
    if not differences:
        return
    yield result(
        aff,
        title="low similarity",
        item="aff",
        sub_item="translation",
        validation_type="similarity",
        is_valid=False,
        error_level=rules["translation_similarity_error_level"],
        expected=start_tag(main_aff),
        obtained=start_tag(aff),
        related=[main_aff],
        problem=N_("{element} does not seem to be the translation of {main} (line {main_line}). Different: {differences}"),
        advice=N_("Check that the affiliations of the translation are in the same order as in the original document and that {element} is the translation of {main}"),
        params={
            "main": start_tag(main_aff),
            "main_line": main_aff.sourceline,
            "differences": "; ".join(differences),
        },
    )


def validate_translation_aff_count_matches_main(translation, main_affs, affs, rules):
    """
    A tradução tem a mesma quantidade de ``<aff>`` que o documento traduzido
    (``main_affs``). Só gera resultado quando difere.
    """
    if len(main_affs) == len(affs):
        return
    yield result(
        translation,
        title="translation count mismatch",
        item="aff",
        sub_item="quantity",
        validation_type="match",
        is_valid=False,
        error_level=rules["translation_qty_error_level"],
        expected=len(main_affs),
        obtained=len(affs),
        related=main_affs,
        problem=N_("{element} has {obtained} <aff>, but the translated document has {expected}"),
        advice=N_("Each <aff> of the translated document (lines {lines}) must have its translation in {element}, in the same order"),
        params={
            "obtained": len(affs),
            "expected": len(main_affs),
            "lines": ", ".join(str(node.sourceline) for node in main_affs) or "-",
        },
    )


class FulltextAffiliationsValidation:
    """
    Valida os ``<aff>`` do artigo e dos ``<sub-article>``/``<response>``.

    ``params``: regras (ver ``DEFAULT_RULES``), inclusive
    ``country_codes_list``; nas traduções valem as de
    ``translation_aff_rules``.
    """

    def __init__(self, node, params=None):
        self.node = node
        self.params = {**DEFAULT_RULES, **(params or {})}
        self.translation_params = {
            **self.params,
            **(self.params.get("translation_aff_rules") or {}),
        }

    def validate(self):
        for doc in documents(self.node):
            translation = is_translation(doc)
            rules = self.translation_params if translation else self.params
            for aff in own(doc, AFFS):
                yield from validate_aff_has_id(aff, rules)
                yield from validate_aff_has_label(aff, rules)
                yield from validate_aff_has_required_components(aff, rules)
                yield from validate_country_code_is_allowed(aff, rules)
                yield from validate_aff_email_is_in_original(aff, rules)
                yield from validate_aff_components_match_original(aff, rules)
            if not translation:
                continue
            main_affs = own(doc.getparent(), AFFS)
            affs = own(doc, AFFS)
            yield from validate_translation_aff_count_matches_main(doc, main_affs, affs, rules)
            if len(main_affs) == len(affs):
                for main_aff, aff in zip(main_affs, affs):
                    yield from validate_translated_aff_matches_main_aff(main_aff, aff, rules)
