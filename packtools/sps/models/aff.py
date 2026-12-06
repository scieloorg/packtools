"""Dados de <aff>. As classes por texto (article, sub-article) estão em v2/aff.py."""

import html
import re


def _location(node, loc_type):
    return node.findtext(f"addr-line/{loc_type}") or node.findtext(
        f'addr-line/named-content[@content-type="{loc_type}"]'
    )


def aff_data(node):
    """Dict de um <aff>: id, label, institution[@content-type], country, state, city, email."""
    country = node.find("country")
    data = {"id": node.get("id"), "label": node.findtext("label")}
    for inst_type in ("original", "orgname", "orgdiv1", "orgdiv2"):
        data[inst_type] = node.findtext(f'institution[@content-type="{inst_type}"]')
    data["country_name"] = node.findtext("country")
    data["country_code"] = country.get("country") if country is not None else None
    data["state"] = _location(node, "state")
    data["city"] = _location(node, "city")
    data["email"] = node.findtext("email")
    return data


def extract_node_text_cleaned(node):
    """Texto completo do nó, com espaços normalizados (ex.: '85. 040' → '85.040')."""
    cleaned = " ".join(" ".join(node.itertext()).split())
    return html.unescape(re.sub(r"(?<=\d)\. (?=\d)", ".", cleaned))
