# Módulo obsoleto: use `article_contribs`.

from packtools.sps.utils.xml_utils import node_plain_text


def _author(node):
    data = {"collab": node_plain_text(node.find(".//collab"))}
    for tag in ("surname", "prefix", "suffix", "given-names"):
        data[tag.replace("-", "_")] = node.findtext(f".//{tag}")
    data["orcid"] = node.findtext("contrib-id[@contrib-id-type='orcid']")
    data["contrib-type"] = node.get("contrib-type")
    return {key: value for key, value in data.items() if value}


class Authors:
    def __init__(self, node):
        # node: article ou sub-article; inclui os <contrib> de qualquer nível
        self.node = node

    @property
    def contribs(self):
        """Lista de {collab, surname, prefix, suffix, given_names, orcid, contrib-type}, só os não vazios."""
        return [_author(node) for node in self.node.xpath(".//contrib")]
