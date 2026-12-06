from packtools.sps.formats.crossref.utils import add
from packtools.sps.models import dates, front_articlemeta_issue, journal_meta


def add_journal_metadata(journal, xml_tree):
    """<journal_metadata>: full_title, abbrev_title e os ISSN eletrônico e impresso."""
    titles = journal_meta.Title(xml_tree)
    issns = journal_meta.ISSN(xml_tree)
    metadata = add(journal, "journal_metadata")
    add(metadata, "full_title", titles.journal_title)
    add(metadata, "abbrev_title", titles.abbreviated_journal_title)
    add(metadata, "issn", issns.epub, media_type="electronic")
    add(metadata, "issn", issns.ppub, media_type="print")
    return metadata


def add_journal_issue(journal, xml_tree):
    """<journal_issue>: ano da publicação do artigo, volume e número."""
    journal_issue = add(journal, "journal_issue")
    article_date = dates.ArticleDates(xml_tree).article_date
    if article_date is not None:
        publication_date = add(journal_issue, "publication_date", media_type="online")
        add(publication_date, "year", article_date.get("year"))
    issue = front_articlemeta_issue.ArticleMetaIssue(xml_tree)
    journal_volume = add(journal_issue, "journal_volume")
    add(journal_volume, "volume", issue.volume)
    add(journal_volume, "issue", issue.issue)
    return journal_issue
