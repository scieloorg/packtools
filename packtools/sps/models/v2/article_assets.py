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
CHILD_ASSET_TAGS = (
    "graphic",
    "media",
    "supplementary-material",
    "inline-supplementary-material",
)
PARENT_ASSET_TAGS = (
    "fig-group",
    "fig",
    "table-wrap",
    "supplementary-material",
    "disp-formula",
    "app",
)
PARENT_ASSET_XPATH = " | ".join(f".//{tag}[@id]" for tag in PARENT_ASSET_TAGS)
CHILD_ASSET_XPATH = "|".join(f".//{tag}[@xlink:href]" for tag in CHILD_ASSET_TAGS)
ASSET_XPATH = "|".join(f".//{tag}[@xlink:href]" for tag in ASSET_TAGS)


def get_assets(root):
    """
    Assets de root (front, body, back ou sub-article): primeiro os que estão
    dentro de fig, table-wrap etc. com @id (associados ao primeiro deles);
    depois os demais, numerados ("1", "2", ... com zeros à esquerda).
    """
    if root is None:
        return
    nodes = root.xpath(ASSET_XPATH, namespaces=NAMESPACES)
    remaining = set(nodes)
    for parent in root.xpath(PARENT_ASSET_XPATH):
        for node in parent.xpath(CHILD_ASSET_XPATH, namespaces=NAMESPACES):
            if node in remaining:
                remaining.discard(node)
                yield Asset(node, root, parent=parent)
    nodes = [node for node in nodes if node in remaining]
    width = len(str(len(nodes)))
    for i, node in enumerate(nodes, 1):
        yield Asset(node, root, number=str(i).zfill(width))


class ArticleAssets:
    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def items(self):
        for root in self.xmltree.findall("*"):
            yield from get_assets(root)

    def replace_names(self, from_to):
        """Troca xlink:href por from_to[xlink:href]; retorna os nomes não encontrados."""
        not_found = []
        for asset in self.items:
            if asset.xlink_href in from_to:
                asset.xlink_href = from_to[asset.xlink_href]
            else:
                not_found.append(asset.xlink_href)
        return not_found


class Asset:
    def __init__(self, node, root, parent=None, number=None):
        self.node = node
        self.root = root
        self.parent = parent
        self.number = number

    @property
    def _tags(self):
        return [self.node.tag] + ([] if self.parent is None else [self.parent.tag])

    @property
    def data(self):
        return {
            "tag": self._tags[-1],
            "id": self.id,
            "number": self.number,
            "xlink_href": self.xlink_href,
            "type": self.type,
            "is_supplementary_material": self.is_supplementary_material,
        }

    @property
    def id(self):
        id_ = self.node.get("id")
        if not id_ and self.parent is not None:
            id_ = self.parent.get("id")
        return id_

    @property
    def xlink_href(self):
        return self.node.attrib[XLINK_HREF]

    @xlink_href.setter
    def xlink_href(self, value):
        self.node.set(XLINK_HREF, value)

    @property
    def type(self):
        """original (sem atributos), optimised (@specific-use) ou thumbnail (@content-type)"""
        if "content-type" in self.node.attrib:
            return "thumbnail"
        if "specific-use" in self.node.attrib:
            return "optimised"
        return "original"

    @property
    def is_supplementary_material(self):
        return any("supplementary" in tag for tag in self._tags)

    @property
    def suffix(self):
        """-{e (disp-formula), s (app) ou g}{id ou número}{-content-type}{lang}"""
        tags = self._tags
        category = "e" if "disp-formula" in tags else "s" if "app" in tags else "g"
        content_type = self.node.get("content-type")
        content_type = f"-{content_type}" if content_type else ""
        lang = self.root.get(XML_LANG) or ""
        return f"-{category}{self.id or self.number}{content_type}{lang}"

    def name_canonical(self, package_name):
        return f"{package_name}{self.suffix}{os.path.splitext(self.xlink_href)[1]}"
