from packtools.sps.models.article_and_subarticles import iter_fulltexts


def list_data(node):
    """Dados de um <list> usados na validação."""
    items = node.findall("list-item")
    return {
        "list_type": node.get("list-type"),
        "title": node.findtext("title"),
        "list_items_count": len(items),
        "has_label_in_items": any(item.find("label") is not None for item in items),
        "empty_list_items_count": sum(
            1 for item in items if not len(item) and not (item.text or "").strip()
        ),
    }


class ArticleLists:
    def __init__(self, xml_tree):
        self.xml_tree = xml_tree

    @property
    def get_all_lists(self):
        """<list> do article e de todos os sub-articles, com o contexto do pai."""
        for ft in iter_fulltexts(self.xml_tree):
            for node in ft.content_nodes("list"):
                yield {**list_data(node), **ft.attribs_parent_prefixed}
