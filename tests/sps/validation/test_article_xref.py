import unittest

from lxml import etree

from packtools.sps.validation.article_xref import ArticleXrefValidation
from packtools.sps.validation.xml_validations import validate_id_and_rid_match
from tests.sps.validation.rules_for_tests import all_rules, rules as rules_for

RULES = rules_for("xref")


def article(body="", back="", front="", sub_articles="", article_type="research-article"):
    return etree.fromstring(
        f'<article article-type="{article_type}" xml:lang="en">\n'
        f"<front><article-meta>{front}</article-meta></front>\n"
        f"<body>{body}</body>\n"
        f"<back>{back}</back>\n"
        f"{sub_articles}"
        "</article>"
    )


REF = '<ref-list><ref id="B1"><mixed-citation>Ref 1</mixed-citation></ref></ref-list>'
CITE = '<p><xref ref-type="bibr" rid="B1">1</xref></p>'


def validate(*args, params=None, **kwargs):
    return list(ArticleXrefValidation(article(*args, **kwargs), {**RULES, **(params or {})}).validate())


def problems(results):
    return [r for r in results if r["response"] != "OK"]


def titled(results, title):
    return [r for r in results if r["title"] == title]


class XrefTest(unittest.TestCase):
    def test_valid_xref(self):
        results = validate(CITE, REF)
        self.assertEqual([], problems(results))
        self.assertEqual(
            [
                "xref @rid",
                "xref @ref-type",
                "xref @ref-type value",
                "xref @rid id correspondence",
                "xref @ref-type bibr",
                "<ref> is linked to <xref>",
            ],
            [r["title"] for r in results],
        )
        target = titled(results, "xref @rid id correspondence")[0]
        self.assertEqual("/article/back/ref-list/ref", target["related"][0]["xpath"])

    def test_missing_rid(self):
        results = problems(validate('<p><xref ref-type="fig">Figure 1</xref></p>' + CITE, REF))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("xref @rid", result["title"])
        self.assertEqual(RULES["rid_presence_error_level"], result["response"])
        self.assertEqual("/article/body/p[1]/xref", result["xpath"])
        self.assertEqual(3, result["line"])
        self.assertEqual(
            'Line 3: <xref ref-type="fig"> does not have the attribute @rid', result["message"]
        )
        self.assertEqual(
            'Add the attribute @rid to <xref ref-type="fig">. Example: <xref ref-type="bibr" rid="B1">',
            result["advice"],
        )

    def test_empty_rid(self):
        # revisão do #1582: rid="" é atributo sem valor, não ausente (#1653)
        results = problems(validate('<p><xref ref-type="bibr" rid="">1</xref></p>' + CITE, REF))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("xref @rid", result["title"])
        self.assertEqual(RULES["rid_presence_error_level"], result["response"])
        self.assertEqual(3, result["line"])
        self.assertEqual(
            'Line 3: <xref ref-type="bibr" rid=""> has the attribute @rid with no value',
            result["message"],
        )
        self.assertEqual(
            'Fill in the value of @rid in <xref ref-type="bibr" rid="">. Example: <xref ref-type="bibr" rid="B1">',
            result["advice"],
        )


    def test_missing_ref_type(self):
        results = problems(validate('<p><xref rid="B1">1</xref></p>' + CITE, REF))
        self.assertEqual(["xref @ref-type"], [r["title"] for r in results])
        self.assertEqual(RULES["ref_type_presence_error_level"], results[0]["response"])

    def test_invalid_ref_type(self):
        results = problems(validate('<p><xref ref-type="figure" rid="B1">1</xref></p>' + CITE, REF))
        self.assertEqual(["xref @ref-type value"], [r["title"] for r in results])
        self.assertEqual(RULES["ref_type_value_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: In <xref ref-type="figure" rid="B1">, the value "figure" of @ref-type is not allowed',
            results[0]["message"],
        )
        self.assertTrue(
            results[0]["advice"].startswith('Replace "figure" with one of the allowed values: aff, app,')
        )

    def test_rid_without_target_is_reported_once(self):
        results = problems(validate(CITE + '<p><xref ref-type="fig" rid="f9">Figure 9</xref></p>', REF))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("xref @rid id correspondence", result["title"])
        self.assertEqual(RULES["xref_rid_error_level"], result["response"])
        self.assertEqual([], result["related"])
        self.assertEqual(
            'Line 3: <xref ref-type="fig" rid="f9"> refers to "f9", but there is no element with id="f9"',
            result["message"],
        )

    def test_rid_with_several_ids(self):
        back = (
            '<ref-list><ref id="B1"><mixed-citation>1</mixed-citation></ref>'
            '<ref id="B2"><mixed-citation>2</mixed-citation></ref></ref-list>'
        )
        results = validate('<p><xref ref-type="bibr" rid="B1 B2 B3">1-3</xref></p>', back)
        self.assertEqual(
            ["B1", "B2", "B3"],
            [r["got_value"] for r in titled(results, "xref @rid id correspondence")],
        )
        self.assertEqual(["B3"], [r["got_value"] for r in problems(results)])

    def test_xref_in_translation_may_refer_to_article(self):
        results = validate(
            CITE,
            REF,
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="pt">'
                '<body><p><xref ref-type="bibr" rid="B1">1</xref></p></body></sub-article>'
            ),
        )
        self.assertEqual([], problems(results))
        in_translation = [
            r for r in titled(results, "xref @rid id correspondence") if r["parent_id"] == "s1"
        ]
        self.assertEqual("/article/back/ref-list/ref", in_translation[0]["related"][0]["xpath"])

    def test_rid_prefers_target_of_same_document(self):
        fig = '<fig id="f1"><label>Figure 1</label></fig>'
        results = validate(
            CITE + '<p><xref ref-type="fig" rid="f1">Figure 1</xref></p>' + fig,
            REF,
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="pt"><body>'
                f'<p><xref ref-type="fig" rid="f1">Figura 1</xref></p>{fig}</body></sub-article>'
            ),
        )
        targets = [
            r["related"][0]["xpath"]
            for r in titled(results, "xref @rid id correspondence")
            if r["got_value"] == "f1"
        ]
        self.assertEqual(["/article/body/fig", "/article/sub-article/body/fig"], targets)


class BibrPresenceTest(unittest.TestCase):
    def test_document_without_bibr(self):
        results = titled(validate("<p>Text.</p>"), "xref @ref-type bibr")
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["bibr_presence_error_level"], result["response"])
        self.assertEqual("/article", result["xpath"])
        self.assertEqual(
            'Line 1: <article article-type="research-article" xml:lang="en"> has no '
            '<xref ref-type="bibr">: no bibliographic reference is cited in the text',
            result["message"],
        )
        self.assertEqual(
            'Mark each citation of a bibliographic reference in the text with <xref ref-type="bibr">. '
            'Example: (<xref ref-type="bibr" rid="B1">Silva, 2020</xref>). Documents of type '
            "research-article must cite at least one reference (SciELO Brasil criterion)",
            result["advice"],
        )

    def test_exempt_types(self):
        for article_type in ("correction", "retraction", "partial-retraction", "addendum"):
            with self.subTest(article_type=article_type):
                results = validate("<p>Text.</p>", article_type=article_type)
                self.assertEqual([], titled(results, "xref @ref-type bibr"))

    def test_translation_counts_for_translated_document(self):
        results = validate(
            CITE,
            REF,
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="pt"><body><p>Texto.</p></body></sub-article>'
                '<sub-article article-type="reviewer-report" id="s2" xml:lang="en"><body><p>Report.</p></body>'
                '<sub-article article-type="translation" id="s3" xml:lang="pt"><body><p>Parecer.</p></body></sub-article>'
                "</sub-article>"
                '<sub-article article-type="letter" id="s4" xml:lang="en"><body><p>Letter.</p></body>'
                '<sub-article article-type="translation" id="s5" xml:lang="pt"><body>'
                '<p><xref ref-type="bibr" rid="B1">1</xref></p></body></sub-article>'
                "</sub-article>"
            ),
        )
        bibr = titled(results, "xref @ref-type bibr")
        # traduções não têm resultado próprio; reviewer-report é dispensado;
        # a citação da tradução s5 conta para s4
        self.assertEqual([(None, "OK"), ("s4", "OK")], [(r["parent_id"], r["response"]) for r in bibr])


    def test_sub_article_inside_translation_is_not_validated(self):
        # revisão do #1582: a resposta traduzida traduz uma resposta que já
        # é validada (decisão do #1530)
        results = validate(
            CITE,
            REF,
            sub_articles=(
                '<sub-article article-type="reply" id="s3" xml:lang="pt"><body>'
                '<p><xref ref-type="bibr" rid="B1">1</xref></p></body></sub-article>'
                '<sub-article article-type="translation" id="s1" xml:lang="en"><body>'
                '<p><xref ref-type="bibr" rid="B1">1</xref></p></body>'
                '<sub-article article-type="reply" id="s2" xml:lang="en"><body><p>Reply.</p></body></sub-article>'
                "</sub-article>"
            ),
        )
        bibr = titled(results, "xref @ref-type bibr")
        self.assertEqual([(None, "OK"), ("s3", "OK")], [(r["parent_id"], r["response"]) for r in bibr])


class CitedElementsTest(unittest.TestCase):
    def test_element_not_cited(self):
        results = problems(
            validate(CITE + '\n<fig id="f1"><label>Figure 1</label></fig>', REF)
        )
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("<fig> is linked to <xref>", result["title"])
        self.assertEqual(RULES["element_id_error_level"], result["response"])
        self.assertEqual("/article/body/fig", result["xpath"])
        self.assertEqual(4, result["line"])
        self.assertEqual(
            'Line 4: <fig id="f1"> is not cited in the text: no <xref> has rid="f1"',
            result["message"],
        )
        self.assertEqual(
            'Mark the mentions of <fig id="f1"> in the text with <xref ref-type="fig" rid="f1">. '
            'Example: <xref ref-type="fig" rid="f1">Figure 1</xref>',
            result["advice"],
        )

    def test_cited_element_points_to_xref(self):
        results = validate(CITE, REF)
        cited = titled(results, "<ref> is linked to <xref>")[0]
        self.assertEqual("OK", cited["response"])
        self.assertEqual("/article/body/p/xref", cited["related"][0]["xpath"])

    def test_corresp_does_not_require_xref(self):
        results = validate(CITE, REF, front='<author-notes><corresp id="c1">a@b.org</corresp></author-notes>')
        self.assertEqual([], problems(results))

    def test_table_wrap_ref_type(self):
        results = problems(validate(CITE + '<table-wrap id="t1"/>', REF))
        self.assertIn('<xref ref-type="table" rid="t1">', results[0]["advice"])

    def test_range_of_citations(self):
        refs = "".join(
            f'<ref id="B{i}"><mixed-citation>{i}</mixed-citation></ref>' for i in range(1, 6)
        )
        results = validate(
            '<p>(<xref ref-type="bibr" rid="B1">1</xref>-<xref ref-type="bibr" rid="B3">3</xref>)</p>',
            f"<ref-list>{refs}</ref-list>",
        )
        not_cited = [r["xml"] for r in problems(results)]
        self.assertEqual(['<ref id="B4">', '<ref id="B5">'], not_cited)

    def test_transcript_requires_xref_once(self):
        results = problems(
            validate(CITE + '<sec sec-type="transcript" id="s1"><title>T</title><p>x</p></sec>', REF)
        )
        self.assertEqual(1, len(results))
        self.assertEqual("<sec> is linked to <xref>", results[0]["title"])
        self.assertEqual(RULES["attrib_name_and_value_requires_xref_error_level"], results[0]["response"])
        self.assertIn('<xref ref-type="sec" rid="s1">', results[0]["advice"])

    def test_element_must_be_cited_in_its_own_document(self):
        results = validate(
            CITE + '<p><xref ref-type="fig" rid="f1">Figure 1</xref></p><fig id="f1"/>',
            REF,
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="pt">'
                '<body><p>Texto.</p><fig id="f1"/></body></sub-article>'
            ),
        )
        not_cited = problems(results)
        self.assertEqual(1, len(not_cited))
        self.assertEqual("s1", not_cited[0]["parent_id"])
        self.assertEqual("/article/sub-article/body/fig", not_cited[0]["xpath"])

    def test_ref_cited_only_in_translation_is_cited(self):
        # revisão do #1582 (1982-3134-rap-60-e2025-0024.xml, B21): a lista de
        # referências é a do artigo; a citação da tradução conta
        refs = (
            '<ref-list><ref id="B1"><mixed-citation>Ref 1</mixed-citation></ref>\n'
            '<ref id="B21"><mixed-citation>Gokal and Hanif, 2004</mixed-citation></ref>\n'
            '<ref id="B28"><mixed-citation>Ref 28</mixed-citation></ref></ref-list>'
        )
        results = validate(
            CITE,
            refs,
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="en"><body>'
                '<table-wrap id="t1"><table><tr><td>(<xref ref-type="bibr" rid="B21">Gokal &amp; Hanif, 2004</xref>)'
                "</td></tr></table></table-wrap>"
                '<p><xref ref-type="table" rid="t1">Table 1</xref></p></body></sub-article>'
            ),
        )
        refs_results = titled(results, "<ref> is linked to <xref>")
        self.assertEqual(
            [('<ref id="B1">', "OK"), ('<ref id="B21">', "OK"), ('<ref id="B28">', RULES["element_id_error_level"])],
            [(r["xml"], r["response"]) for r in refs_results],
        )
        b21 = refs_results[1]
        self.assertEqual("/article/sub-article/body/table-wrap/table/tr/td/xref", b21["related"][0]["xpath"])
        b28 = refs_results[2]
        self.assertEqual(6, b28["line"])
        self.assertEqual(
            'Line 6: <ref id="B28"> is not cited in the text: no <xref> has rid="B28"',
            b28["message"],
        )
        self.assertEqual(
            'Mark the mentions of <ref id="B28"> in the text with <xref ref-type="bibr" rid="B28">. '
            'Example: <xref ref-type="bibr" rid="B28">1</xref>',
            b28["advice"],
        )

    def test_fig_cited_only_in_translation_is_not_cited(self):
        # figura e tabela: cada documento tem as suas e deve citá-las
        results = validate(
            CITE + '<fig id="f1"/>',
            REF,
            sub_articles=(
                '<sub-article article-type="translation" id="s1" xml:lang="pt"><body>'
                '<p><xref ref-type="fig" rid="f1">Figura 1</xref></p></body></sub-article>'
            ),
        )
        self.assertEqual(['<fig id="f1">'], [r["xml"] for r in problems(results)])


    def test_nested_sub_article_is_validated_once(self):
        results = validate(
            CITE,
            REF,
            sub_articles=(
                '<sub-article article-type="reviewer-report" id="s1" xml:lang="en"><body><p>R</p></body>'
                '<sub-article article-type="translation" id="s2" xml:lang="pt">'
                '<body><p><xref ref-type="fig" rid="f2">Figura</xref></p><fig id="f2"/></body>'
                "</sub-article></sub-article>"
            ),
        )
        figs = titled(results, "<fig> is linked to <xref>")
        self.assertEqual([("s2", "OK")], [(r["parent_id"], r["response"]) for r in figs])
        xrefs = titled(results, "xref @rid id correspondence")
        self.assertEqual([None, "s2"], [r["parent_id"] for r in xrefs])


class ValidateIdAndRidMatchTest(unittest.TestCase):
    def test_default_rules(self):
        params = all_rules()
        xml = article(CITE + '<fig id="f1"/>', REF, front='<author-notes><corresp id="c1">a</corresp></author-notes>')
        results = problems(validate_id_and_rid_match(xml, params))
        self.assertEqual(['<fig id="f1">'], [r["xml"] for r in results])

    def test_params_are_not_changed(self):
        params = {"xref_rid_error_level": "WARNING"}
        validator = ArticleXrefValidation(article(), params)
        self.assertEqual({"xref_rid_error_level": "WARNING"}, params)
        self.assertEqual("WARNING", validator.params["xref_rid_error_level"])


if __name__ == "__main__":
    unittest.main()
