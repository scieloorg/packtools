# PMC: licença CC em ali:license_ref, com a URL canônica do deed; ali:free_to_read
# para conteúdo sem barreira de acesso; URL em license-p igual à de ali:license_ref.
# https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/dobs/#dob-license
import re

from lxml import etree as ET

ALI = "http://www.niso.org/schemas/ali/1.0/"
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
CC_URL = re.compile(r"https?://creativecommons\.org/licenses/([a-z-]+)/(\d+\.\d+)")


def canonical_cc_url(url):
    match = CC_URL.match((url or "").strip())
    return match and f"https://creativecommons.org/licenses/{match[1]}/{match[2]}/"


def xml_pmc_license(xml_tree):
    """
    Em cada license com URL Creative Commons: ali:license_ref com a URL
    canônica, a mesma URL em @xlink:href e nos ext-link de license-p, e
    ali:free_to_read no permissions. Devolve True se acrescentou algo.
    """
    changed = False
    for permissions in xml_tree.findall(".//permissions"):
        licenses = [lic for lic in permissions.findall("license") if canonical_cc_url(lic.get(XLINK_HREF))]
        for lic in licenses:
            add_license_ref(lic, canonical_cc_url(lic.get(XLINK_HREF)))
        if licenses and permissions.find(f"{{{ALI}}}free_to_read") is None:
            licenses[0].addprevious(ET.Element(f"{{{ALI}}}free_to_read", nsmap={"ali": ALI}))
        changed = changed or bool(licenses)
    return changed


def add_license_ref(lic, url):
    lic.set(XLINK_HREF, url)
    for ext_link in lic.iterfind("license-p//ext-link"):
        if canonical_cc_url(ext_link.get(XLINK_HREF)) == url:
            ext_link.set(XLINK_HREF, url)
    license_ref = ET.Element(f"{{{ALI}}}license_ref", nsmap={"ali": ALI})
    license_ref.text = url
    lic.insert(0, license_ref)
