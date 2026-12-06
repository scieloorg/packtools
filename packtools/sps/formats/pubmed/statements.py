"""<CopyrightInformation> e <CoiStatement> do article (sem os sub-articles)."""
from packtools.sps.formats.pubmed.utils import add_text
from packtools.sps.utils.xml_utils import node_plain_text

COI_FN = "fn[@fn-type='conflict' or @fn-type='coi-statement']"


def add_copyright_information(article, xml_tree):
    """Texto de article-meta/permissions/copyright-statement."""
    node = xml_tree.find("./front/article-meta/permissions/copyright-statement")
    if node is not None:
        add_text(article, "CopyrightInformation", node_plain_text(node))


def add_coi_statement(article, xml_tree):
    """Texto dos <p> da primeira nota de conflito de interesses do article."""
    found = xml_tree.xpath(f"./front/article-meta//{COI_FN} | ./back//{COI_FN}")
    if found:
        paragraphs = found[0].findall("p")
        text = " ".join(node_plain_text(p) for p in paragraphs) if paragraphs else node_plain_text(found[0])
        add_text(article, "CoiStatement", text)
