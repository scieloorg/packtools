from packtools.sps.models.article_and_subarticles import Fulltext
from packtools.sps.models.v2.aff import XMLAffiliations
from packtools.sps.utils.xml_utils import node_plain_text

NAME_PARTS = ("prefix", "given-names", "surname", "suffix")


def contrib_data(node):
    """
    Dict de um <contrib>, só com as chaves de valor não vazio:
    contrib_type, contrib_ids ({contrib-id-type: id}), anonymous, contrib_name
    ({tag: texto} dos filhos de <name>), contrib_full_name, collab,
    contrib_xref (rid, ref_type, text) e contrib_role (text, content-type, specific-use).
    """
    name = node.find("name")
    contrib_name = None
    if name is not None:
        contrib_name = {item.tag: item.text for item in name if item.text}
    data = {
        "contrib_type": node.get("contrib-type"),
        "contrib_ids": {
            item.get("contrib-id-type"): item.text for item in node.xpath(".//contrib-id")
        },
        "anonymous": "anonymous" if node.find("anonymous") is not None else None,
        "contrib_name": contrib_name,
        "contrib_full_name": contrib_name is not None
        and " ".join(contrib_name[p] for p in NAME_PARTS if contrib_name.get(p)).strip(),
        "collab": node_plain_text(node.find("collab")),
        "contrib_xref": [
            {"rid": item.get("rid"), "ref_type": item.get("ref-type"), "text": item.text}
            for item in node.xpath(".//xref")
        ],
        "contrib_role": [
            {
                "text": item.text,
                "content-type": item.get("content-type"),
                "specific-use": item.get("specific-use"),
            }
            for item in node.xpath(".//role")
        ],
    }
    return {key: value for key, value in data.items() if value}


class Contrib:
    def __init__(self, node, parent_data=None):
        self.node = node
        self.parent_data = parent_data

    @property
    def data(self):
        return {**contrib_data(self.node), **(self.parent_data or {})}


def contrib_group_data(node):
    return {
        "type": node.get("content-type"),
        "contribs": [contrib_data(item) for item in node.xpath(".//contrib")],
        "has_collab": node.find(".//collab") is not None,
        "has_name": node.find(".//name") is not None,
    }


class TextContribs(Fulltext):
    """<contrib> do front (ou front-stub) de um article, sub-article ou response."""

    @property
    def collab(self):
        if self.front is not None:
            return self.front.findtext(".//contrib-group//collab")

    @property
    def contrib_group_nodes(self):
        return [] if self.front is None else self.front.xpath(".//contrib-group")

    @property
    def contrib_groups(self):
        return [contrib_group_data(node) for node in self.contrib_group_nodes]

    @property
    def main_contribs(self):
        parent = self.attribs_parent_prefixed
        for group in self.contrib_group_nodes:
            for node in group.xpath(".//contrib"):
                yield {**parent, **contrib_data(node)}

    @property
    def items(self):
        """Contribs deste texto e, recursivamente, dos sub-articles e responses."""
        yield from self.main_contribs
        for node in self.sub_articles + self.responses:
            yield from TextContribs(node).items


def add_contrib_affs(contrib, affs_by_id):
    """Põe em contrib["affs"] as afiliações apontadas pelos xref do contrib."""
    xrefs = (contrib.get("contrib_xref") or []) if affs_by_id else []
    if affs := [aff for xref in xrefs if (aff := affs_by_id.get(xref.get("rid")))]:
        contrib["affs"] = affs
    return contrib


class XMLContribs:
    def __init__(self, xmltree):
        self.xmltree = xmltree
        self.aff = XMLAffiliations(xmltree).by_ids
        self.text_contribs = TextContribs(xmltree.find("."))

    @property
    def contribs(self):
        """Contribs do article (sem os dos sub-articles), com "affs"."""
        for item in self.text_contribs.main_contribs:
            yield add_contrib_affs(item, self.aff)

    @property
    def all_contribs(self):
        """Contribs do article e dos sub-articles e responses, com "affs"."""
        for item in self.text_contribs.items:
            yield add_contrib_affs(item, self.aff)

    @property
    def contrib_full_name_by_orcid(self):
        orcid_dict = {}
        for contrib in self.all_contribs:
            if orcid := contrib.get("contrib_ids", {}).get("orcid"):
                orcid_dict.setdefault(orcid, set()).add(contrib.get("contrib_full_name"))
        return orcid_dict


ArticleContribs = XMLContribs
