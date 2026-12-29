"""
<article-meta>
    <permissions>
        <license license-type="open-access"
                 xlink:href="http://creativecommons.org/licenses/by/4.0/"
                 xml:lang="en">
            <license-p>This is an article published in open access under a Creative Commons license.</license-p>
        </license>
    </permissions>
</article-meta>
"""
import re
from urllib.parse import urlparse

from packtools.sps.models.article_and_subarticles import XML_LANG, Fulltext
from packtools.sps.utils.xml_utils import node_plain_text

XLINK_HREF = "{http://www.w3.org/1999/xlink}href"


def license_code(link):
    """
    Código da licença Creative Commons, sem a versão, ou "":
    http://creativecommons.org/licenses/by-nc-sa/4.0/ -> 'by-nc-sa'
    """
    parsed = urlparse(link or "")
    if "creativecommons.org" not in parsed.netloc:
        return ""
    parts = parsed.path.strip("/").split("/")
    if "licenses" in parts[:-1]:
        return re.sub(r"-?\d+\.?\d*$", "", parts[parts.index("licenses") + 1])
    return ""


class License:
    def __init__(self, node):
        self.node = node

    @property
    def link(self):
        return self.node.get(XLINK_HREF, "")

    @property
    def code(self):
        return license_code(self.link)

    @property
    def data(self):
        """{type, lang, link, code, license_p (texto sem marcação)}"""
        license_p = self.node.find("license-p")
        return {
            "type": self.node.get("license-type", ""),
            "lang": self.node.get(XML_LANG, ""),
            "link": self.link,
            "code": self.code,
            "license_p": node_plain_text(license_p) if license_p is not None else "",
        }


class ArticleLicense:
    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def licenses(self):
        """License.data de cada <license> do front do article, com os dados do article (parent...)."""
        parent = Fulltext(self.xmltree.find(".")).attribs_parent_prefixed
        return [
            {**License(node).data, **parent}
            for node in self.xmltree.xpath("./front//permissions//license")
        ]

    @property
    def licenses_by_lang(self):
        return {item["lang"]: item for item in self.licenses}
