from lxml import etree as ET

from packtools.sps.formats.crossref.utils import add, add_text
from packtools.sps.models import article_contribs

ROLES = {"author", "editor", "chair", "reviewer", "translator"}


def _add_affiliations(person_name, affs):
    affiliations = ET.Element("affiliations")
    for aff in affs or ():
        if aff.get("orgname"):
            institution = add(affiliations, "institution")
            add(institution, "institution_name", aff["orgname"])
            place = ", ".join(filter(None, (aff.get("city"), aff.get("state"), aff.get("country_name"))))
            add_text(institution, "institution_place", place)
            add_text(institution, "institution_department", aff.get("orgdiv1"))
    if len(affiliations):
        person_name.append(affiliations)


def contributors(xml_tree):
    """<contributors> com os autores do artigo, ou None se não houver nenhum com sobrenome ou collab."""
    node = ET.Element("contributors")
    for contrib in article_contribs.XMLContribs(xml_tree).contribs:
        role = contrib.get("contrib_type")
        attrib = {
            "contributor_role": role if role in ROLES else "author",
            "sequence": "additional" if len(node) else "first",
        }
        name = contrib.get("contrib_name") or {}
        if name.get("surname"):
            person_name = add(node, "person_name", **attrib)
            add_text(person_name, "given_name", name.get("given-names"))
            add(person_name, "surname", name["surname"])
            _add_affiliations(person_name, contrib.get("affs"))
            orcid = (contrib.get("contrib_ids") or {}).get("orcid")
            add_text(person_name, "ORCID", orcid and f"https://orcid.org/{orcid}")
        elif contrib.get("collab"):
            add(node, "organization", contrib["collab"], **attrib)
    return node if len(node) else None
