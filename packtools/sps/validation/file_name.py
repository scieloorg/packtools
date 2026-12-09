"""
Validação dos caracteres dos nomes de arquivo e de pasta (SPS, "Regras para
Nomeação de Arquivos e Pastas").

O nome do arquivo só pode ter letras sem acento, algarismos e hífen; o ponto
só é aceito antes da extensão. O nome da pasta segue a mesma regra, sem
ponto. Qualquer outro caractere (sublinhado, ponto a mais, en dash, em dash,
acento, espaço, inclusive no começo ou no fim, ou outro caractere especial)
impede a publicação.

- ``validate_xlink_href_has_only_allowed_characters``: os ``@xlink:href``
  locais de ``<graphic>``, ``<inline-graphic>``, ``<media>``,
  ``<inline-media>``, ``<supplementary-material>`` e
  ``<inline-supplementary-material>``, no artigo e em cada ``<sub-article>``
  e ``<response>``. URLs (com esquema, começando por ``www.`` ou ``//``) não
  são conferidas.
- ``validate_package_file_names``: os caminhos do pacote (o ``.zip``, o XML,
  os PDFs, as pastas), por exemplo ``ZipFile.namelist()``.

Em um caminho, as partes antes da última são pastas; a última é o arquivo;
um caminho que termina em ``/`` é pasta. Cada pasta gera um só resultado.
"""

import os
import re

from packtools.sps import i18n
from packtools.sps.validation.result import N_, OK, result
from packtools.sps.validation.utils import _normalize_message_value
from packtools.sps.validation.xml_node import documents, get_attribute, own
from packtools.sps.validation.xml_validator_rules import get_group_rules

DEFAULT_RULES = {
    "file_name_error_level": "CRITICAL",
}

ALLOWED_CHARACTER = re.compile(r"[A-Za-z0-9-]")
URL_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")

FILE_TAGS = (
    "graphic",
    "inline-graphic",
    "media",
    "inline-media",
    "supplementary-material",
    "inline-supplementary-material",
)
FILE_XPATH = " | ".join(f".//{name}[@xlink:href]" for name in FILE_TAGS)

FILE_EXPECTED = "file name with only letters without accents, numbers and hyphens"
FOLDER_EXPECTED = "folder name with only letters without accents, numbers and hyphens"

FILE_PROBLEM = N_(
    'The file name "{file_name}" does not follow SPS: underscores, dots, '
    "en dashes, em dashes, accents, spaces and special characters are not "
    "allowed"
)
FOLDER_PROBLEM = N_(
    'The folder name "{folder_name}" does not follow SPS: underscores, dots, '
    "en dashes, em dashes, accents, spaces and special characters are not "
    "allowed"
)
XLINK_HREF_ADVICE = N_(
    'Rename "{file_name}" using only letters without accents, numbers and '
    "hyphens, in the package and in @xlink:href of {element}. Not allowed: "
    "{characters}"
)
PACKAGE_ADVICE = N_(
    'Rename "{file_name}" using only letters without accents, numbers and '
    "hyphens. Not allowed: {characters}"
)


# ---------------------------------------------------------------------------
# caracteres
# ---------------------------------------------------------------------------


def not_allowed_characters_in_name(name):
    """Caracteres de ``name`` que não são letra sem acento, algarismo ou hífen."""
    characters = []
    for character in name:
        if not ALLOWED_CHARACTER.fullmatch(character) and character not in characters:
            characters.append(character)
    return characters


def not_allowed_characters_in_file_name(file_name):
    """
    Como ``not_allowed_characters_in_name``, aceitando o ponto da extensão.
    Um ponto no fim (``artigo.``) não é extensão.
    """
    name, ext = os.path.splitext(file_name)
    if ext == ".":
        return not_allowed_characters_in_name(file_name)
    return not_allowed_characters_in_name(name + ext[1:])


def shown_characters(characters):
    """``['_', ' ']`` -> ``"_", " "``: entre aspas, para que o espaço apareça."""
    return ", ".join(f'"{character}"' for character in characters)


def is_local_file(xlink_href):
    """URLs (com esquema, ``www.`` ou ``//``) não são arquivos do pacote."""
    return not (
        URL_SCHEME.match(xlink_href)
        or xlink_href.startswith("www.")
        or xlink_href.startswith("//")
    )


def names_in_path(path):
    """
    Retorna as partes de ``path`` como pares ``(tipo, nome)``, com tipo
    ``"folder"`` ou ``"file"``. As partes antes da última são pastas; um
    caminho que termina em ``/`` é pasta.
    """
    *folder_names, file_name = path.split("/")
    for folder_name in folder_names:
        if folder_name:
            yield "folder", folder_name
    if file_name:
        yield "file", file_name


def name_check(kind, name):
    """Retorna os dados da verificação de um nome de arquivo ou de pasta."""
    if kind == "folder":
        characters = not_allowed_characters_in_name(name)
        return {
            "title": "folder name",
            "is_valid": not characters,
            "expected": FOLDER_EXPECTED,
            "problem": FOLDER_PROBLEM,
            "params": {
                "folder_name": name,
                "file_name": name,
                "characters": shown_characters(characters),
            },
        }
    characters = not_allowed_characters_in_file_name(name)
    return {
        "title": "file name",
        "is_valid": bool(os.path.splitext(name)[0]) and not characters,
        "expected": FILE_EXPECTED,
        "problem": FILE_PROBLEM,
        "params": {
            "file_name": name,
            "characters": shown_characters(characters),
        },
    }


def unchecked_names(path, checked_folders):
    """
    Partes de ``path`` ainda não conferidas: cada pasta só uma vez
    (``checked_folders`` guarda as já conferidas).
    """
    for kind, name in names_in_path(path):
        if kind == "folder":
            if name in checked_folders:
                continue
            checked_folders.add(name)
        yield kind, name


# ---------------------------------------------------------------------------
# @xlink:href
# ---------------------------------------------------------------------------


def validate_xlink_href_has_only_allowed_characters(xmltree, rules=None):
    """
    Confere os caracteres dos nomes de pasta e de arquivo de cada
    ``@xlink:href`` local, com o valor como está no XML (sem tirar espaços).
    """
    rules = {**DEFAULT_RULES, **(rules or {})}
    checked_folders = set()
    for doc in documents(xmltree):
        for node in own(doc, FILE_XPATH):
            xlink_href = get_attribute(node, "xlink:href")
            if not xlink_href or not is_local_file(xlink_href.strip()):
                continue
            for kind, name in unchecked_names(xlink_href, checked_folders):
                check = name_check(kind, name)
                yield result(
                    node,
                    title=check["title"],
                    item=node.tag,
                    sub_item="@xlink:href",
                    validation_type="format",
                    is_valid=check["is_valid"],
                    error_level=rules["file_name_error_level"],
                    expected=check["expected"],
                    obtained=name,
                    problem=check["problem"],
                    advice=XLINK_HREF_ADVICE,
                    params=check["params"],
                )


# ---------------------------------------------------------------------------
# pacote
# ---------------------------------------------------------------------------


def package_result(name, check, error_level):
    """
    Resultado de um nome do pacote. Não há nó XML: ``xpath``, ``line``,
    ``xml`` e o contexto do documento ficam ``None``, e a mensagem não começa
    por "Line N:".
    """
    response = result(
        None,
        title=check["title"],
        item="package",
        validation_type="format",
        is_valid=check["is_valid"],
        error_level=error_level,
        expected=check["expected"],
        obtained=name,
        problem=check["problem"],
        advice=PACKAGE_ADVICE,
        params=check["params"],
    )
    if check["is_valid"]:
        template = OK
        params = {"obtained": name, "expected": check["expected"]}
    else:
        template = check["problem"]
        params = check["params"]
    response["message"] = i18n._(template).format(
        **_normalize_message_value(params)
    )
    return response


def package_error_level():
    """Nível de ``file_name_rules.json``; sem ele, o de ``DEFAULT_RULES``."""
    rules = (get_group_rules("file_name") or {}).get("file_name_rules") or {}
    return rules.get("file_name_error_level") or DEFAULT_RULES["file_name_error_level"]


def validate_package_file_names(paths, error_level=None):
    """
    Confere os nomes das pastas e dos arquivos do pacote, como o ``.zip``, o
    XML e os PDFs, que ``get_validation_results`` não vê porque recebe só o
    XML.

    ``paths`` segue ``ZipFile.namelist()``: só pelo nome não dá para
    distinguir a pasta ``pasta.errada`` do arquivo ``pasta`` com extensão
    ``errada``, por isso a barra final indica pasta. Cada pasta é conferida
    uma vez.

    ``error_level``: se não for informado, vem de ``file_name_rules.json``
    (``file_name_error_level``), como o resultado de ``@xlink:href``.
    """
    error_level = error_level or package_error_level()
    checked_folders = set()
    for path in paths:
        for kind, name in unchecked_names(path, checked_folders):
            yield package_result(name, name_check(kind, name), error_level)


class XMLFileNameValidation:
    """Confere os nomes de arquivo citados em ``@xlink:href`` no documento."""

    def __init__(self, xmltree, params=None):
        self.xmltree = xmltree
        self.params = {**DEFAULT_RULES, **(params or {})}

    def validate(self):
        yield from validate_xlink_href_has_only_allowed_characters(
            self.xmltree, self.params
        )
