from packtools.sps.formats.crossref.utils import add, add_date, add_text
from packtools.sps.models import front_articlemeta_issue, journal_meta


def add_journal_metadata(journal, xml_tree):
    """<journal_metadata>: full_title, abbrev_title e os ISSN eletrônico e impresso."""
    titles = journal_meta.Title(xml_tree)
    issns = journal_meta.ISSN(xml_tree)
    metadata = add(journal, "journal_metadata")
    add(metadata, "full_title", titles.journal_title)
    add_text(metadata, "abbrev_title", titles.abbreviated_journal_title)
    add_text(metadata, "issn", issns.epub, media_type="electronic")
    add_text(metadata, "issn", issns.ppub, media_type="print")
    return metadata


def add_journal_issue(journal, xml_tree, article_dates):
    """<journal_issue>: data do fascículo (ou, sem ela, a do artigo), volume, número e suplemento."""
    journal_issue = add(journal, "journal_issue")
    issue_date = article_dates.collection_date_model or article_dates.epub_date_model
    add_date(journal_issue, "publication_date", issue_date, media_type="online")
    issue = front_articlemeta_issue.ArticleMetaIssue(xml_tree)
    if issue.volume:
        add(add(journal_issue, "journal_volume"), "volume", issue.volume)
    suppl = issue.suppl
    if suppl is None:
        add_text(journal_issue, "issue", issue.issue)
    else:
        # suplemento: o número vai em issue e "suppl [n]" em special_numbering
        add_text(journal_issue, "issue", issue.number)
        add(journal_issue, "special_numbering", "suppl" if suppl in ("", "0") else f"suppl {suppl}")
    return journal_issue
