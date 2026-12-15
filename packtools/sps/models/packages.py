import os
from zipfile import ZipFile

from packtools.lib import file_utils


class Package:
    """
    Arquivos de um documento: XML, assets ({nome: caminho}) e renditions
    ({"original" ou idioma: caminho}). Numa pasta, os caminhos incluem a pasta;
    num zip, são os caminhos dentro do zip.
    """

    def __init__(self, source, name):
        self.source = source
        self.name = name
        self.xml = None
        self.assets = {}
        self.renditions = {}
        self.zip_file_path = file_utils.is_zipfile(source) and source

    @property
    def xml(self):
        return self.file_path(self._xml)

    @xml.setter
    def xml(self, value):
        self._xml = value

    def file_path(self, file_path):
        if file_utils.is_folder(self.source):
            return os.path.join(self.source, file_path)
        return file_path

    def add_asset(self, basename, file_path):
        self.assets[basename] = self.file_path(file_path)

    def get_asset(self, basename):
        return self.assets.get(basename)

    def add_rendition(self, lang, file_path):
        self.renditions[lang] = self.file_path(file_path)

    def get_rendition(self, lang):
        return self.renditions.get(lang)

    @property
    def xml_content(self):
        if file_utils.is_folder(self.source):
            with open(self.xml, "rb") as fp:
                return fp.read()
        with ZipFile(self.source) as zf:
            return zf.read(self.xml)


def match_file_by_prefix(prefix, file_path):
    """True se o nome do arquivo começa com `prefix-` ou `prefix.`"""
    basename = os.path.basename(file_path)
    return basename.startswith(prefix + "-") or basename.startswith(prefix + ".")


def select_filenames_by_prefix(prefix, files):
    return [item for item in files if match_file_by_prefix(prefix, item)]


def explore_source(source):
    """Retorna {nome do XML sem extensão: Package} de um zip ou de uma pasta."""
    if file_utils.is_zipfile(source):
        xmls = file_utils.xml_files_list_from_zipfile(source)
        files = file_utils.files_list_from_zipfile(source)
    elif file_utils.is_folder(source):
        xmls = file_utils.xml_files_list(source)
        files = file_utils.files_list(source)
    else:
        xmls = None
    packages = xmls and _group_files_by_xml_filename(source, xmls, files)
    if not packages:
        raise ValueError("%s: Invalid value for `source`" % source)
    return packages


def _group_files_by_xml_filename(source, xmls, files):
    """
    Agrupa os arquivos pelo nome do XML. Cada arquivo vai para o primeiro XML
    cujo nome é prefixo do seu (e sai da lista `files`).
    """
    docs = {}
    for xml in xmls:
        prefix = os.path.splitext(os.path.basename(xml))[0]
        package = docs.setdefault(prefix, Package(source, prefix))
        package.xml = xml
        for file in select_filenames_by_prefix(prefix, files):
            component = _eval_file(prefix, file)
            if not component:
                continue
            if component.get("ftype"):
                package.add_asset(component["component_id"], component["file_path"])
            else:
                package.add_rendition(component["component_id"], component["file_path"])
            files.remove(file)
    return docs


def _eval_file(prefix, file_path):
    """
    Classifica um arquivo do pacote: rendition (PDF `prefix.pdf`, cujo id é
    "original", ou `prefix-<lang>.pdf`, cujo id é <lang>) ou asset (id é o nome
    do arquivo). Retorna None para XML e para arquivos de outro pacote.
    """
    if not match_file_by_prefix(prefix, file_path) or file_path.endswith(".xml"):
        return
    filename = os.path.basename(file_path)
    fname, ext = os.path.splitext(filename)

    lang = None
    if ext == ".pdf":
        suffix = fname.replace(prefix, "")
        if fname == prefix:
            lang = "original"
        elif len(suffix) == 3 and suffix[0] == "-":
            lang = suffix[1:]

    if lang:
        return dict(component_id=lang, file_path=file_path)
    return dict(
        component_id=filename,
        component_name=fname,
        ftype=ext[1:],
        file_path=file_path,
    )
