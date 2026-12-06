"""<Journal>: editora, título abreviado, ISSN, volume, número e data de publicação."""
from lxml import etree as ET

from packtools.sps.formats.pubmed.utils import add_pub_date, add_text
from packtools.sps.models.journal_meta import ISSN, JournalID, Publisher, Title


def add_journal(article, xml_tree, issue, dates):
    """issue: ArticleMetaIssue; dates: ArticleDates."""
    journal = ET.SubElement(article, "Journal")
    add_text(journal, "PublisherName", next(iter(Publisher(xml_tree).publishers_names), None))
    # o título abreviado do NLM (nlm-ta) ou, sem ele, o do publisher
    title = JournalID(xml_tree).nlm_ta or Title(xml_tree).abbreviated_journal_title
    add_text(journal, "JournalTitle", title)
    issn = ISSN(xml_tree)
    add_text(journal, "Issn", issn.epub or issn.ppub or None)
    add_text(journal, "Volume", issue.volume)
    add_text(journal, "Issue", issue.issue)
    # PubDate é obrigatório: na falta da data de publicação (epub), a do fascículo
    if dates.article_date is not None:
        # sem volume nem número, o artigo ainda não está num fascículo
        status = "epublish" if issue.volume or issue.issue else "aheadofprint"
        add_pub_date(journal, dates.article_date, status)
    elif dates.collection_date is not None:
        add_pub_date(journal, dates.collection_date, "ppublish")
