"""<AuthorList>: nomes, afiliações e ORCID dos autores."""
from lxml import etree as ET

from packtools.sps.models import article_contribs
from packtools.sps.utils.xml_utils import get_node_without_subtag


def get_authors(xml_tree):
    return article_contribs.XMLContribs(xml_tree).contribs


def add_first_name(author_reg, author_tag):
    author_first_name = author_reg.get("contrib_name", {}).get("given-names")
    if author_first_name:
        first = ET.Element("FirstName")
        first.text = author_first_name
        author_tag.append(first)


def add_last_name(author_reg, author_tag):
    author_last_name = author_reg.get("contrib_name", {}).get("surname")
    if author_last_name:
        last = ET.Element("LastName")
        last.text = author_last_name
        author_tag.append(last)


def get_affiliations(author_reg, xml_tree):
    # texto de institution[@content-type="original"] dos <aff> filhos do
    # primeiro article-meta, front-stub e contrib-group
    originals = {}
    for xpath in (".//article-meta", ".//front-stub", ".//contrib-group"):
        parent = xml_tree.find(xpath)
        for node in [] if parent is None else parent.findall("aff"):
            original = node.find('institution[@content-type="original"]')
            originals[node.get("id")] = get_node_without_subtag(original) or ""
    return [originals[item.get("id")] for item in author_reg.get("affs") or []]


def add_affiliations(affiliations, author_tag):
    for item in affiliations:
        el_aff = ET.Element("Affiliation")
        el_aff.text = item
        if len(affiliations) > 1:
            info = ET.Element("AffiliationInfo")
            info.append(el_aff)
            author_tag.append(info)
        else:
            author_tag.append(el_aff)


def add_orcid(author_reg, author_tag):
    orcid = author_reg.get("contrib_ids", {}).get("orcid")
    if orcid:
        orcid_elem = ET.Element("Identifier")
        orcid_elem.set("Source", "orcid")
        orcid_elem.text = "http://orcid.org/" + orcid
        author_tag.append(orcid_elem)


def xml_pubmed_author_list(xml_pubmed, xml_tree):
    authors = list(get_authors(xml_tree))
    if authors:
        author_list_tag = ET.Element("AuthorList")
        for author_reg in authors:
            author_tag = ET.Element("Author")
            add_first_name(author_reg, author_tag)

            # TODO
            # add_middle_name(author_reg, author_tag)
            # The Author’s full middle name, or initial if the full name is not available.
            # Multiple names are allowed in this tag.
            # There is no example of using this value in the files.

            add_last_name(author_reg, author_tag)

            # TODO
            # add_suffix(author_reg, author_tag)
            # The Author's suffix, if any, e.g. "Jr", "Sr", "II", "IV". Do not include honorific titles,
            # e.g. "M.D.", "Ph.D.".
            # There is no example of using this value in the files

            # TODO
            # add_collective_name(author_reg, author_tag)
            # The name of the authoring committee or organization. The CollectiveName tag should be placed within
            # an Author tag. Omit extraneous text like, “on behalf of.”
            # Please see the following example:
            #   <AuthorList>
            #       <Author>
            #           <CollectiveName>Plastic Surgery Educational Foundation DATA Committee</CollectiveName>
            #       </Author>
            #   </AuthorList>
            # There is no example of using this value in the files

            affiliations = get_affiliations(author_reg, xml_tree)
            add_affiliations(affiliations, author_tag)
            add_orcid(author_reg, author_tag)
            author_list_tag.append(author_tag)

            # TODO
            # add_group_list(author_reg, author_tag)
            # Group information should be enclosed in these tags. If an article has one or more Groups, this tag
            # must be submitted. Groups should be listed in the same order as in the printed article, and Group name
            # format should accurately reflect the article. This tag is Required if the tag Group is present.
            # There is no example of using this value in the files

            # TODO
            # add_group(author_reg, author_tag)
            # Information about a single Group must begin with this tag.
            # There is no example of using this value in the files

            # TODO
            # add_group_name(author_reg, author_tag)
            # The name of the authoring committee or organization. Omit extraneous text like, “on behalf of.”
            # There is no example of using this value in the files

            # TODO
            # add_individual_name(author_reg, author_tag)
            # The name of individual members belonging to the authoring committee or organization.
            # The name should be tagged with the FirstName, MiddleName, LastName, Suffix, and Affiliation tags.
            # There is no example of using this value in the files

        xml_pubmed.append(author_list_tag)
