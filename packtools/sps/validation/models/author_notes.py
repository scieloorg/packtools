from packtools.sps.models.article_and_subarticles import Fulltext
from packtools.sps.models.author_notes import author_notes_fns, corresp_data


def _author_notes(node):
    fulltext = Fulltext(node)
    return {"corresp_data": list(corresp_data(fulltext)), "fns": list(author_notes_fns(fulltext))}


class XMLAuthorNotes:
    def __init__(self, xml_tree):
        self.xml_tree = xml_tree

    def article_author_notes(self):
        return _author_notes(self.xml_tree.find("."))

    def sub_article_author_notes(self):
        for sub_article in self.xml_tree.xpath(".//sub-article"):
            yield _author_notes(sub_article)
