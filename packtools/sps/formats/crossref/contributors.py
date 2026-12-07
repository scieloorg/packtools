from lxml import etree as ET

from packtools.sps.formats.crossref.utils import add, add_text
from packtools.sps.models import article_contribs

ROLES = {"author", "editor", "chair", "reviewer", "translator"}
# @type de <role vocab="crossref">
CROSSREF_ROLES = ROLES | {"review-assistant", "stats-reviewer", "reviewer-external", "reader"}
# @type de <role vocab="credit">: o fim da URI de <role content-type> (CRediT)
CREDIT_URI = "credit.niso.org/contributor-roles/"
CREDIT_ROLES = {
    "conceptualization", "data-curation", "formal-analysis", "funding-acquisition",
    "investigation", "methodology", "project-administration", "resources", "software",
    "supervision", "validation", "visualization", "writing-original-draft", "writing-review-editing",
}
SUFFIX_MAX_LENGTH = 10


def _roles(roles):
    """(type, vocab) de cada <role> com papel CRediT ou do vocabulário da Crossref, sem repetir."""
    found = {}
    for role in roles or ():
        uri = (role.get("content-type") or "").rstrip("/")
        credit = uri.rsplit("/", 1)[-1] if CREDIT_URI in uri else None
        if credit in CREDIT_ROLES:
            found[(credit, "credit")] = None
        elif role.get("specific-use") in CROSSREF_ROLES:
            found[(role["specific-use"], "crossref")] = None
    return found


def _add_roles(parent, roles):
    # os papéis se repetem quando <role> vem em mais de um idioma
    for role_type, vocab in _roles(roles):
        add(parent, "role", type=role_type, vocab=vocab)


def _add_affiliations(parent, affs):
    affiliations = ET.Element("affiliations")
    for aff in affs or ():
        if aff.get("orgname"):
            institution = add(affiliations, "institution")
            add(institution, "institution_name", aff["orgname"])
            place = ", ".join(filter(None, (aff.get("city"), aff.get("state"), aff.get("country_name"))))
            add_text(institution, "institution_place", place)
            add_text(institution, "institution_department", aff.get("orgdiv1"))
            add_text(institution, "institution_department", aff.get("orgdiv2"))
    if len(affiliations):
        parent.append(affiliations)


def contributors(xml_tree):
    """<contributors> com os autores do artigo, ou None se não houver nenhum com sobrenome, collab ou anonymous."""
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
            suffix = name.get("suffix")
            add_text(person_name, "suffix", suffix if suffix and len(suffix) <= SUFFIX_MAX_LENGTH else None)
            _add_roles(person_name, contrib.get("contrib_role"))
            _add_affiliations(person_name, contrib.get("affs"))
            orcid = (contrib.get("contrib_ids") or {}).get("orcid")
            add_text(person_name, "ORCID", orcid and f"https://orcid.org/{orcid}")
        elif contrib.get("collab"):
            add(node, "organization", contrib["collab"], **attrib)
        elif contrib.get("anonymous"):
            anonymous = add(node, "anonymous", **attrib)
            _add_roles(anonymous, contrib.get("contrib_role"))
            _add_affiliations(anonymous, contrib.get("affs"))
    return node if len(node) else None
