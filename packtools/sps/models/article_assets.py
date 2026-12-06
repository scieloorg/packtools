import os

from packtools.sps.models.article_and_subarticles import XML_LANG

XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
NAMESPACES = {"xlink": "http://www.w3.org/1999/xlink"}

ASSET_TAGS = (
    "graphic",
    "media",
    "inline-graphic",
    "supplementary-material",
    "inline-supplementary-material",
)
ASSET_EXTENDED_TAGS = ASSET_TAGS + ("disp-formula",)
ASSETS_XPATH = "|".join(f".//{tag}[@xlink:href]" for tag in ASSET_TAGS)


def _asset_nodes(node):
    return node.xpath(ASSETS_XPATH, namespaces=NAMESPACES)


class ArticleAssets:
    """
    Assets do XML (graphic, media, inline-graphic, supplementary-material...).

    Primeiro vêm os assets que estão dentro de um elemento com @id (o mais
    externo, exceto sub-article), numerados por elemento; depois, os demais,
    numerados a partir de 0.
    """

    def __init__(self, xmltree):
        self.xmltree = xmltree
        visited = set()
        with_id = []
        for parent in xmltree.xpath(".//*[@id]"):
            if parent.tag == "sub-article":
                continue
            nodes = [n for n in _asset_nodes(parent) if n not in visited]
            visited.update(nodes)
            with_id.extend(Asset(n, parent, i) for i, n in enumerate(nodes))
        without_id = [n for n in _asset_nodes(xmltree) if n not in visited]
        self._assets = with_id + [Asset(n, number=i) for i, n in enumerate(without_id)]

    @property
    def article_assets(self):
        return list(self._assets)

    def replace_names(self, from_to):
        """Troca xlink:href por from_to[xlink:href]; retorna os nomes não encontrados."""
        not_found = []
        for asset in self._assets:
            if asset.name in from_to:
                asset.name = from_to[asset.name]
            else:
                not_found.append(asset.name)
        return not_found


class Asset:
    def __init__(self, node, parent_node_with_id=None, number=None):
        self.node = node
        self._parent_node_with_id = parent_node_with_id
        self._number = number

    @property
    def id(self):
        if "id" in self.node.attrib:
            return self.node.attrib["id"]
        if self._parent_node_with_id is not None:
            return self._parent_node_with_id.get("id")
        return ""

    @property
    def name(self):
        return self.node.attrib[XLINK_HREF]

    @name.setter
    def name(self, value):
        self.node.set(XLINK_HREF, value)

    @property
    def tag(self):
        if self._parent_node_with_id is not None:
            return self._parent_node_with_id.tag
        for ancestor in self.node.iterancestors():
            if ancestor.tag in ASSET_EXTENDED_TAGS:
                return ancestor.tag
        return ""

    @property
    def type(self):
        """original (sem atributos), optimised (@specific-use) ou thumbnail (@content-type)"""
        if "content-type" in self.node.attrib:
            return "thumbnail"
        if "specific-use" in self.node.attrib:
            return "optimised"
        return "original"

    @property
    def category(self):
        """g (figura), i (inline), e (equação) ou s (material suplementar)"""
        tag = self.tag
        if "disp-formula" in tag:
            return "e"
        if "supplementary" in tag or "app" in tag:
            return "s"
        if "inline" in tag:
            return "i"
        return "g"

    def name_canonical(self, package_name):
        """{package_name}-{category}{id}{-nNN se sem id}{-content-type}{-lang}{ext}"""
        id_str = "".join(c for c in self.id if c.isdigit())
        id_str = id_str and id_str.zfill(2)
        number = "" if id_str else f"-n{str(self._number).zfill(2)}"
        content_type = self.node.get("content-type")
        content_type = f"-{content_type}" if content_type else ""
        sub_article = next(self.node.iterancestors("sub-article"), None)
        lang = "" if sub_article is None else f"-{sub_article.get(XML_LANG)}"
        ext = os.path.splitext(self.name)[1]
        return f"{package_name}-{self.category}{id_str}{number}{content_type}{lang}{ext}"
