import os

from packtools.lib import normalizer
from packtools.sps.utils import xml_utils

XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
NAMESPACES = {"xlink": "http://www.w3.org/1999/xlink"}


class SPS_Package:
    """Dados do XML que o sps_maker usa para nomear o pacote e os assets."""

    def __init__(self, xml, original_filename=None):
        self.xmltree = xml_utils.get_xml_tree(xml)
        self.original_filename = original_filename
        self.assets = get_assets(self.xmltree, self.scielo_pid_v3)

    @property
    def journal_meta(self):
        return self.xmltree.find(".//journal-meta")

    @property
    def article_meta(self):
        return self.xmltree.find(".//article-meta")

    @property
    def issn(self):
        return (
            self.journal_meta.findtext('.//issn[@pub-type="epub"]')
            or self.journal_meta.findtext('.//issn[@pub-type="ppub"]')
            or self.journal_meta.findtext(".//issn")
        )

    @property
    def acron(self):
        return self.journal_meta.findtext('.//journal-id[@journal-id-type="publisher-id"]')

    def _get_scielo_pid(self, specific_use):
        try:
            return self.article_meta.xpath(
                f'.//article-id[@specific-use="{specific_use}"]/text()'
            )[0]
        except (IndexError, AttributeError):
            return None

    @property
    def scielo_pid_v2(self):
        return self._get_scielo_pid("scielo-v2")

    @property
    def scielo_pid_v3(self):
        return self._get_scielo_pid("scielo-v3")

    @property
    def doi(self):
        try:
            return self.article_meta.xpath("article-id[@pub-id-type='doi']")[0].text
        except (AttributeError, IndexError):
            return None

    @property
    def order(self):
        order = self.article_meta.findtext('.//article-id[@pub-id-type="other"]')
        if order is None:
            order = self.scielo_pid_v2[-5:]
        return int(order)

    @property
    def volume(self):
        return self.article_meta.findtext("volume")

    @property
    def number(self):
        return normalizer.extract_number_and_supplment_from_issue_element(
            self.article_meta.findtext("issue")
        )[0]

    @property
    def supplement(self):
        return normalizer.extract_number_and_supplment_from_issue_element(
            self.article_meta.findtext("issue")
        )[1]

    @property
    def elocation_id(self):
        return self.article_meta.findtext("elocation-id")

    @property
    def fpage(self):
        return self.article_meta.findtext("fpage")

    @property
    def fpage_seq(self):
        fpage = self.article_meta.find("fpage")
        if fpage is not None:
            return fpage.get("seq")

    @property
    def package_name(self):
        """{issn}-{acron}-{volume}-{number}-{s<suppl>}-{fpage+seq, elocation, order ou doi}"""
        doi = self.doi and self.doi.split("/")[-1]
        fpage = self.fpage
        if self.fpage_seq:
            fpage += self.fpage_seq
        last_item = str(fpage or self.elocation_id or self.order or doi).zfill(5)
        data = (
            self.issn,
            self.acron,
            self.volume,
            self.number,
            self.supplement and f"s{self.supplement}",
            last_item,
        )
        return "-".join([str(item).zfill(2) for item in data if item])


def _asset_nodes(node, v3):
    """Nós com xlink:href local ou remoto do próprio documento (/{v3}/)."""
    return [
        item
        for item in node.xpath(".//*[@xlink:href]", namespaces=NAMESPACES)
        if "/" not in item.attrib[XLINK_HREF] or f"/{v3}/" in item.attrib[XLINK_HREF]
    ]


def get_assets(xmltree, v3):
    """
    Primeiro os assets de cada elemento com @id (exceto sub-article),
    numerados a partir de 0 por elemento (um asset dentro de elementos com
    @id aninhados aparece uma vez para cada um); depois os demais,
    numerados a partir de 1.
    """
    assets = []
    for parent in xmltree.xpath(".//*[@id]"):
        if parent.tag != "sub-article":
            assets.extend(
                SPS_Asset(node, parent, i) for i, node in enumerate(_asset_nodes(parent, v3))
            )
    with_id = {asset.node for asset in assets}
    others = [node for node in _asset_nodes(xmltree, v3) if node not in with_id]
    return assets + [SPS_Asset(node, _id=i) for i, node in enumerate(others, 1)]


class SPS_Asset:
    def __init__(self, node, parent_node_with_id=None, _id=None):
        self.node = node
        self._parent = parent_node_with_id
        self._id = _id

    @property
    def xlink_href(self):
        return self.node.get(XLINK_HREF)

    @property
    def uri(self):
        """xlink:href se for link (contém "/"), senão ""."""
        return self.xlink_href if "/" in self.xlink_href else ""

    def get_name(self, package_name):
        """{package_name}-{g, i, s}{id do pai ou número}{-content-type}{ext}"""
        tag = "" if self._parent is None else self._parent.tag
        if "display-formula" in tag:
            category = "e"
        elif "supplementary" in tag:
            category = "s"
        elif "inline" in tag:
            category = "i"
        else:
            category = "g"
        parent_id = "" if self._parent is None else self._parent.get("id")
        content_type = self.node.get("content-type")
        alternative_id = f"{parent_id}-{content_type}" if content_type else parent_id or self._id
        ext = os.path.splitext(self.xlink_href)[1]
        return f"{package_name}-{category}{alternative_id}{ext}"


def discover_asset_name(xml_sps, asset_path):
    """Nome canônico do primeiro asset cujo href contém o nome de asset_path."""
    basename = os.path.basename(asset_path)
    for asset in xml_sps.assets:
        if basename in asset.xlink_href or basename in asset.uri:
            return asset.get_name(xml_sps.package_name)
    return basename
