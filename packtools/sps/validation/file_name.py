import os
import re

from packtools.sps import i18n
from packtools.sps.models.article_and_subarticles import Fulltext
from packtools.sps.validation.utils import build_response
from packtools.sps.validation.xml_validator_rules import get_group_rules

ALLOWED_NAME = re.compile(r"[A-Za-z0-9-]+")
URL_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")

FILE_TAGS = (
    "graphic",
    "inline-graphic",
    "media",
    "inline-media",
    "supplementary-material",
    "inline-supplementary-material",
)
XLINK_NS = {"xlink": "http://www.w3.org/1999/xlink"}
FILE_XPATH = " | ".join(f".//{tag}[@xlink:href]" for tag in FILE_TAGS)


def not_allowed_characters_in_name(name):
    characters = []
    for character in name:
        if not ALLOWED_NAME.fullmatch(character) and character not in characters:
            characters.append(character)
    return characters


def not_allowed_characters(file_name):
    name, extension = os.path.splitext(file_name)
    if extension == ".":
        return not_allowed_characters_in_name(file_name)
    return not_allowed_characters_in_name(name + extension[1:])


def is_local_file(xlink_href):
    return not (
        URL_SCHEME.match(xlink_href)
        or xlink_href.startswith("www.")
        or xlink_href.startswith("//")
    )


def validate_file_name(file_name, parent, item, sub_item, error_level, path=None):
    characters = not_allowed_characters(file_name)
    is_valid = bool(os.path.splitext(file_name)[0]) and not characters
    shown_characters = ", ".join(f'"{character}"' for character in characters)
    message_params = {"file_name": file_name}
    if is_valid:
        message_text = i18n._('The file name "{file_name}" follows SPS')
    else:
        message_text = i18n._(
            'The file name "{file_name}" does not follow SPS: underscores, dots, '
            "en dashes, em dashes, accents, spaces and special characters "
            "are not allowed"
        )
    advice = (
        f'Rename "{file_name}" using only letters without accents, numbers '
        f"and hyphens. Not allowed: {shown_characters}"
    )
    return build_response(
        title="file name",
        parent=parent,
        item=item,
        sub_item=sub_item,
        is_valid=is_valid,
        validation_type="format",
        expected="file name with only letters without accents, numbers and hyphens",
        obtained=file_name,
        advice=advice,
        message_text=message_text,
        message_params=message_params,
        advice_text=i18n._(
            'Rename "{file_name}" using only letters without accents, numbers '
            "and hyphens. Not allowed: {characters}"
        ),
        advice_params={"file_name": file_name, "characters": shown_characters},
        error_level=error_level,
        data={"file_name": file_name, "path": path or file_name},
    )


def validate_folder_name(folder_name, parent, item, sub_item, error_level, path=None):
    characters = not_allowed_characters_in_name(folder_name)
    is_valid = not characters
    shown_characters = ", ".join(f'"{character}"' for character in characters)
    if is_valid:
        message_text = i18n._('The folder name "{folder_name}" follows SPS')
    else:
        message_text = i18n._(
            'The folder name "{folder_name}" does not follow SPS: underscores, '
            "dots, en dashes, em dashes, accents, spaces and special characters "
            "are not allowed"
        )
    advice = (
        f'Rename "{folder_name}" using only letters without accents, numbers '
        f"and hyphens. Not allowed: {shown_characters}"
    )
    return build_response(
        title="folder name",
        parent=parent,
        item=item,
        sub_item=sub_item,
        is_valid=is_valid,
        validation_type="format",
        expected="folder name with only letters without accents, numbers and hyphens",
        obtained=folder_name,
        advice=advice,
        message_text=message_text,
        message_params={"folder_name": folder_name},
        advice_text=i18n._(
            'Rename "{file_name}" using only letters without accents, numbers '
            "and hyphens. Not allowed: {characters}"
        ),
        advice_params={"file_name": folder_name, "characters": shown_characters},
        error_level=error_level,
        data={"folder_name": folder_name, "path": path or folder_name},
    )


def validate_path(path, parent, item, sub_item, error_level, checked_folders):
    """
    Checks each part of path: "/" separates folders, every part before the
    last one is a folder, and a path ending in "/" is a folder. A folder is
    checked by its whole name, so a dot is not allowed in it; a file is
    checked by its name and extension. A folder in checked_folders is skipped.
    """
    *folder_names, file_name = path.split("/")
    for folder_name in folder_names:
        if folder_name and folder_name not in checked_folders:
            checked_folders.add(folder_name)
            yield validate_folder_name(
                folder_name, parent, item, sub_item, error_level, path
            )
    if file_name:
        yield validate_file_name(file_name, parent, item, sub_item, error_level, path)


def validate_package_file_names(paths, error_level=None):
    """
    Checks the names of the package folders and files, such as the .zip, the
    XML and the PDF files, which get_validation_results cannot see because it
    receives only the XML.

    paths follows ZipFile.namelist() (see validate_path). Each folder is
    checked once.
    """
    if error_level is None:
        rules = get_group_rules("file_name")["file_name_rules"]
        error_level = rules["file_name_error_level"]
    checked_folders = set()
    for path in paths:
        yield from validate_path(
            path,
            parent={},
            item="package",
            sub_item=None,
            error_level=error_level,
            checked_folders=checked_folders,
        )


class XMLFileNameValidation:
    def __init__(self, xmltree, params):
        self.xmltree = xmltree
        self.params = params

    def validate_xlink_href_has_only_allowed_characters(self):
        checked_folders = set()
        for node in self.xmltree.xpath(FILE_XPATH, namespaces=XLINK_NS):
            xlink_href = node.get("{http://www.w3.org/1999/xlink}href")
            if not xlink_href or not is_local_file(xlink_href.strip()):
                continue
            article = node.xpath("/* | ancestor::sub-article[1]")[-1]
            yield from validate_path(
                xlink_href,
                parent=Fulltext(article).attribs_parent_prefixed,
                item=node.tag,
                sub_item="@xlink:href",
                error_level=self.params["file_name_error_level"],
                checked_folders=checked_folders,
            )
