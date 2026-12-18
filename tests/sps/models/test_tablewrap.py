import unittest

from lxml import etree

from packtools.sps.models.tablewrap import ArticleTableWrappers, TableWrap

XML = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" xml:lang="pt">'
    "<body>"
    '<table-wrap id="t1"><label>Tabela 1</label><caption><title>Dados</title></caption>'
    '<alternatives><graphic xlink:href="t1.jpg"><alt-text>Alt</alt-text></graphic>'
    "<table><thead><tr><th>A</th></tr></thead><tbody><tr><td>1</td></tr></tbody></table></alternatives>"
    '<table-wrap-foot><fn id="fn1"><p>Nota</p></fn></table-wrap-foot></table-wrap>'
    "</body>"
    '<sub-article article-type="reviewer-report" id="r1" xml:lang="pt">'
    '<body><table-wrap id="t3"><caption><p>Sem título</p></caption><table><tr><th>A</th><td>1</td></tr></table></table-wrap></body>'
    "</sub-article>"
    '<sub-article article-type="translation" id="s1" xml:lang="en">'
    '<body><table-wrap id="t2"><label>Table 1</label></table-wrap></body>'
    "</sub-article>"
    "</article>"
)


class TableWrapTest(unittest.TestCase):
    def setUp(self):
        self.xmltree = etree.fromstring(XML)

    def node(self, id_):
        return self.xmltree.xpath(f".//table-wrap[@id='{id_}']")[0]

    def test_data(self):
        self.assertEqual(
            TableWrap(self.node("t1")).data,
            {
                "alternative_parent": "table-wrap",
                "table_wrap_id": "t1",
                "label": "Tabela 1",
                "caption": "Dados",
                "attrib": None,
                "caption_has_title": True,
                "alternative_elements": ["graphic", "table"],
                "table": '<table xmlns:xlink="http://www.w3.org/1999/xlink"><thead>' "<tr><th>A</th></tr></thead><tbody><tr><td>1</td></tr></tbody></table>",
                "graphic": "t1.jpg",
                "graphic_alt_text": "Alt",
                "graphic_long_desc": None,
                "has_tr_in_table": False,
                "has_th_outside_thead": False,
                "has_td_outside_tbody": False,
                "has_tbody": True,
            },
        )

    def test_table_structure_problems(self):
        data = TableWrap(self.node("t3")).data
        self.assertEqual(
            {k: data[k] for k in ("caption_has_title", "has_tr_in_table", "has_th_outside_thead",
                                  "has_td_outside_tbody", "has_tbody", "graphic", "graphic_alt_text")},
            {"caption_has_title": False, "has_tr_in_table": True, "has_th_outside_thead": True,
             "has_td_outside_tbody": True, "has_tbody": False, "graphic": None, "graphic_alt_text": None},
        )

    def test_without_table(self):
        data = TableWrap(self.node("t2")).data
        self.assertEqual(
            (data["table"], data["caption"], data["caption_has_title"], data["has_tbody"], data["has_tr_in_table"]),
            (None, None, False, False, False),
        )

    def test_get_all_table_wrappers(self):
        # contrato (core): get_all_table_wrappers é propriedade iterável; lê parent_lang
        items = list(ArticleTableWrappers(self.xmltree).get_all_table_wrappers)
        self.assertEqual(
            [(i["table_wrap_id"], i["parent"], i["parent_id"], i["parent_lang"], i["parent_article_type"]) for i in items],
            [
                ("t1", "article", None, "pt", "research-article"),
                ("t2", "sub-article", "s1", "en", "translation"),
                ("t3", "sub-article", "r1", "pt", "reviewer-report"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
