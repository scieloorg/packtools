from packtools.sps.models.article_and_subarticles import Fulltext
from packtools.sps.utils.xml_utils import node_text_without_fn_xref


def _text(node):
    return node_text_without_fn_xref(node)


def subject_data(subj_group):
    """Dados de um subj-group; subject "seção: subseção" dá section "seção"."""
    subject = _text(subj_group.find("./subject")) or ""
    return {
        "subject": subject,
        "subj_group_type": subj_group.get("subj-group-type"),
        "section": subject.split(":")[0],
        "subsections": [_text(item) or None for item in subj_group.xpath("./subj-group//subject")],
    }


class ArticleTocSections:
    """Seções de sumário do article e das traduções."""

    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def sections(self):
        for node in self.xmltree.xpath(". | ./sub-article[@article-type='translation']"):
            fulltext = Fulltext(node)
            front = fulltext.front
            if front is None:
                yield fulltext.attribs_parent_prefixed
                continue
            common = {
                **fulltext.attribs_parent_prefixed,
                "journal": front.findtext(".//journal-title"),
                "article_title": _text(front.find(".//article-title")),
            }
            # o subj-group aninhado é subseção do grupo que o contém
            subj_groups = front.xpath(".//subj-group[not(parent::subj-group)]")
            for subj_group in subj_groups:
                yield {**common, **subject_data(subj_group)}
            if not subj_groups:
                yield {
                    **common,
                    "subject": None,
                    "subj_group_type": None,
                    "section": None,
                    "subsections": None,
                }

    @property
    def sections_by_lang(self):
        response = {}
        for item in self.sections:
            response.setdefault(item["parent_lang"], []).append(item)
        return response
