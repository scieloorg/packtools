from packtools.sps.models.article_and_subarticles import XML_LANG, Fulltext
from packtools.sps.utils.xml_utils import node_plain_text

XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
EC = "./element-citation"
EC_TEXT_FIELDS = {
    "source": "source",
    "volume": "volume",
    "issue": "issue",
    "fpage": "fpage",
    "lpage": "lpage",
    "elocation_id": "elocation-id",
    "year": "year",
    "article_title": "article-title",
    "chapter_title": "chapter-title",
    "part_title": "part-title",
    "publisher_name": "publisher-name",
    "publisher_loc": "publisher-loc",
    "date_in_citation": "date-in-citation",
    "edition": "edition",
    "conf_name": "conf-name",
    "conf_loc": "conf-loc",
}


def _ec_text(ref, tag):
    return node_plain_text(ref.find(f"{EC}/{tag}"))


def _itertext(node):
    return "".join(node.itertext()).strip() if node is not None else None


def _authors(ref):
    """Pessoas de todos os person-group e, no fim, {"collab": [...]}."""
    authors, without_surname = [], []
    for group in ref.xpath(f"{EC}//person-group"):
        for name in group.xpath(".//name"):
            author = {"person_group_type": group.get("person-group-type")}
            for tag in ("surname", "given-names", "prefix", "suffix"):
                if text := node_plain_text(name.find(tag)):
                    author[tag] = text
            authors.append(author)
            surname = name.find("surname")
            if surname is None or not (surname.text or "").strip():
                given = name.find("given-names")
                without_surname.append(node_plain_text(given) if given is not None else None)
    collab = [node_plain_text(n) for n in ref.xpath(f"{EC}/person-group//collab")]
    if collab:
        authors.append({"collab": collab})
    return authors, collab, without_surname


def _citation_ids(ref):
    ids = {}
    for pub_id in ref.xpath(".//pub-id[@pub-id-type]"):
        if text := node_plain_text(pub_id).strip():
            ids[pub_id.get("pub-id-type")] = text
    return ids


def _not_marked(ref, mixed_citation, label):
    """Trechos de mixed-citation sem correspondência em element-citation
    (só números e trechos com mais de 20 caracteres)."""
    mixed_citation = (mixed_citation or "").strip()
    if label and mixed_citation.startswith(label):
        mixed_citation = mixed_citation[len(label):].strip()
    marked = [
        text
        for node in ref.xpath(".//element-citation//*")
        for text in (" ".join((node.text or "").split()), " ".join((node.tail or "").split()))
        if text
    ]
    for text in sorted(marked, key=len, reverse=True):
        mixed_citation = mixed_citation.replace(text, "<tag/>", 1)

    for item in mixed_citation.split("<tag/>"):
        item = item.strip()
        for c in ",.;":
            if not item:
                break
            if item[-1] == c:
                item = item[:-1].strip()
            if item and item[0] == c:
                item = item[1:].strip()
        if item and (item.isdigit() or len(item) > 20):
            yield item


def _ext_link_and_comment(ref):
    comment = ref.find(f"{EC}//comment")
    ext_link = ref.find(f"{EC}//ext-link")
    has_comment = comment is not None
    text_between = comment.text if has_comment else None
    text_before = href = ext_link_text = None
    if ext_link is not None:
        href = ext_link.get(XLINK_HREF)
        ext_link_text = " ".join(ext_link.xpath(".//text()")) or None
        previous = ext_link.getprevious()
        if previous is not None:
            text_before = previous.tail
        elif not has_comment:
            text_before = ext_link.getparent().text
    return {
        "ext_link_uri": href,
        "full_comment": ("".join(comment.xpath(".//text()")) or None) if has_comment else None,
        "has_comment": has_comment,
        "text_between": text_between if text_between and text_between.strip() else None,
        "ext_link_text": ext_link_text,
        "text_before_extlink": text_before if text_before and text_before.strip() else None,
    }


def reference_data(ref):
    """Dados de um <ref>. Campos de texto vazios ficam de fora."""
    citation = ref.find(EC)
    label = node_plain_text(ref.find("./label"))
    mixed = ref.find("./mixed-citation")
    mixed_citation = node_plain_text(mixed)
    uri = ref.find(".//ext-link[@ext-link-type='uri']")
    size = ref.find(".//size")
    date_in_citation = ref.find(f"{EC}/date-in-citation")
    authors, collab, without_surname = _authors(ref)

    data = {
        "ref_id": ref.get("id"),
        "label": label,
        **{key: _ec_text(ref, tag) for key, tag in EC_TEXT_FIELDS.items()},
        "publication_type": citation.get("publication-type") if citation is not None else None,
        "all_authors": authors,
        "citation_ids": _citation_ids(ref),
        "mixed_citation": mixed_citation,
        "mixed_citation_sub_tags": [child.tag for child in mixed] if mixed is not None else None,
        "xlink": uri.get(XLINK_HREF) if uri is not None else None,
        "comment": _itertext(ref.find(f"{EC}/comment")),
        "degree": _itertext(ref.find(f"{EC}/comment[@content-type='degree']")),
        "lang": citation.get(XML_LANG) if citation is not None else None,
        "size_info": (
            {"units": size.get("units"), "text": size.text.strip()}
            if size is not None and size.text
            else None
        ),
    }
    data = {k: v for k, v in data.items() if v is not None and not (isinstance(v, str) and not v.strip())}
    data.update({
        "author_type": "institutional" if collab else "person",
        "has_etal": ref.find(".//person-group/etal") is not None,
        "has_element_citation": citation is not None,
        "ext_link_count_element_citation": len(ref.xpath(f"{EC}//ext-link")),
        "ext_link_count_mixed_citation": len(ref.xpath("./mixed-citation//ext-link")),
        "date_in_citation_content_type": (
            date_in_citation.get("content-type") if date_in_citation is not None else None
        ),
        "names_without_surname": without_surname,
        "filtered_not_marked": list(_not_marked(ref, mixed_citation, label)),
        **_ext_link_and_comment(ref),
    })
    return data


def citing_pub_year(fulltext):
    """Ano da data de coleção ou, se não houver, da data de publicação."""
    front = fulltext.front
    if front is None:
        return None
    for date_types in (
        "@date-type='collection' or @pub-type='epub-ppub' or @pub-type='collection'",
        "@date-type='pub' or @pub-type='epub'",
    ):
        for node in front.xpath(f".//pub-date[{date_types}]"):
            return node.findtext("year")


def fulltext_references(node):
    """Referências de back/ref-list de um article, sub-article ou response."""
    fulltext = Fulltext(node)
    common = {**fulltext.attribs_parent_prefixed, "citing_pub_year": citing_pub_year(fulltext)}
    for ref in node.xpath("./back/ref-list/descendant-or-self::ref-list/ref"):
        yield {**reference_data(ref), **common}


class XMLReferences:
    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def main_references(self):
        return fulltext_references(self.xmltree.find("."))

    @property
    def items(self):
        """Referências do article, dos sub-articles que não são tradução e das responses."""
        for node in self.xmltree.xpath(
            ". | .//sub-article[@article-type!='translation'] | .//response"
        ):
            yield from fulltext_references(node)
