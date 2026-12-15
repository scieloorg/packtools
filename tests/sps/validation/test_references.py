import unittest

from lxml import etree

from packtools.sps.validation.references import (
    ReferencesValidation,
    page_value_problem,
    validate_ref,
)
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("references")


ARTICLE = (
    '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
    'article-type="{article_type}" {dtd}xml:lang="en">\n'
    "<front><article-meta>{pub_date}</article-meta></front>\n"
    "<back>{back}</back>\n"
    "{sub_articles}"
    "</article>"
)

PUB_DATE = '<pub-date date-type="pub"><year>2014</year></pub-date>'

JOURNAL = (
    '<element-citation publication-type="journal">'
    "<person-group person-group-type=\"author\"><name><surname>Silva</surname>"
    "<given-names>J</given-names></name></person-group>"
    "<article-title>Title</article-title><source>Journal</source>"
    "<year>2010</year></element-citation>"
)


def xml(back="", article_type="research-article", pub_date=PUB_DATE, sub_articles="", dtd=""):
    return etree.fromstring(
        ARTICLE.format(
            article_type=article_type,
            pub_date=pub_date,
            back=back,
            sub_articles=sub_articles,
            dtd=f'dtd-version="{dtd}" ' if dtd else "",
        )
    )


def ref_list(*refs):
    return "<ref-list>" + "".join(refs) + "</ref-list>"


def ref(element_citation=JOURNAL, mixed="Silva J. Title. Journal. 2010.", id="B1"):
    mixed_citation = f"<mixed-citation>{mixed}</mixed-citation>" if mixed is not None else ""
    return f'<ref id="{id}">{mixed_citation}{element_citation}</ref>'


def references_validation(xmltree, rules=None):
    return ReferencesValidation(xmltree, {**RULES, **(rules or {})})


def validate(xmltree, rules=None):
    return list(references_validation(xmltree, rules).validate())


def problems(results, title=None):
    return [
        r for r in results
        if r["response"] != "OK" and (title is None or r["title"] == title)
    ]


def validate_one(element_citation=JOURNAL, mixed="Silva J. Title. Journal. 2010.", rules=None, **kwargs):
    return problems(validate(xml(ref_list(ref(element_citation, mixed)), **kwargs), rules))


class RefListPresenceTest(unittest.TestCase):
    def test_present(self):
        results = list(
            references_validation(xml(ref_list(ref()))).validate_ref_list_presence()
        )
        self.assertEqual(["OK"], [r["response"] for r in results])
        self.assertEqual("/article/back/ref-list", results[0]["xpath"])

    def test_absent(self):
        results = list(references_validation(xml()).validate_ref_list_presence())
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["ref_list_presence_error_level"], result["response"])
        self.assertEqual("ref-list presence", result["title"])
        self.assertEqual("/article", result["xpath"])
        self.assertEqual(
            'Line 1: <article article-type="research-article" xml:lang="en"> '
            "does not have a list of references (<ref-list> in <back>)",
            result["message"],
        )
        self.assertEqual(
            "Add <ref-list> to <back> with the references cited in the document, "
            "each one in a <ref>. If the document has no references, check whether "
            'article-type="research-article" is correct',
            result["advice"],
        )

    def test_exempt_article_types(self):
        for article_type in RULES["ref_list_exempt_article_types"]:
            with self.subTest(article_type=article_type):
                validation = references_validation(xml(article_type=article_type))
                self.assertEqual([], list(validation.validate_ref_list_presence()))

    def test_by_document(self):
        tree = xml(
            article_type="correction",
            sub_articles=(
                '<sub-article article-type="research-article" id="s1" xml:lang="pt">'
                "<front-stub/><body><p>Sem referências.</p></body></sub-article>"
            ),
        )
        results = list(references_validation(tree).validate_ref_list_presence())
        self.assertEqual(
            [("sub-article", "s1", "research-article", RULES["ref_list_presence_error_level"])],
            [
                (r["parent"], r["parent_id"], r["parent_article_type"], r["response"])
                for r in results
            ],
        )

    def test_translations_use_ref_list_of_original(self):
        tree = xml(
            ref_list(ref()),
            article_type="letter",
            sub_articles=(
                '<sub-article article-type="translation" id="s2" xml:lang="pt">'
                "<front-stub/><body><p>Tradução.</p></body>"
                '<sub-article article-type="reply" id="s3" xml:lang="pt">'
                "<front-stub/><body><p>Resposta.</p></body></sub-article>"
                "</sub-article>"
            ),
        )
        results = list(references_validation(tree).validate_ref_list_presence())
        self.assertEqual([("article", "OK")], [(r["parent"], r["response"]) for r in results])


class RefPresenceTest(unittest.TestCase):
    def _responses(self, back):
        return [
            r["response"]
            for r in references_validation(xml(back)).validate_ref_presence()
        ]

    def test_ref_list_with_refs(self):
        self.assertEqual(["OK"], self._responses(ref_list(ref())))

    def test_empty_ref_list(self):
        results = list(
            references_validation(
                xml("<ref-list><title>References</title></ref-list>")
            ).validate_ref_presence()
        )
        self.assertEqual(RULES["ref_presence_error_level"], results[0]["response"])
        self.assertEqual("/article/back/ref-list", results[0]["xpath"])
        self.assertEqual("Line 3: <ref-list> has no <ref>", results[0]["message"])
        self.assertEqual(
            "Add the references inside <ref-list>, each one in a <ref>, "
            "or remove the empty <ref-list>",
            results[0]["advice"],
        )

    def test_nested_ref_lists(self):
        back = (
            "<ref-list><title>References</title>"
            f"<ref-list><title>Books</title>{ref()}</ref-list>"
            "<ref-list><title>Theses</title></ref-list>"
            "</ref-list>"
        )
        self.assertEqual(["OK", "OK", RULES["ref_presence_error_level"]], self._responses(back))

    def test_ref_list_of_sub_article_has_its_context(self):
        tree = xml(
            ref_list(ref()),
            sub_articles=(
                '<sub-article article-type="reply" id="s1" xml:lang="en">'
                "<front-stub/><back><ref-list/></back></sub-article>"
            ),
        )
        results = list(references_validation(tree).validate_ref_presence())
        self.assertEqual(
            [("article", "OK"), ("sub-article", RULES["ref_presence_error_level"])],
            [(r["parent"], r["response"]) for r in results],
        )


class RefTest(unittest.TestCase):
    def test_valid_reference(self):
        results = validate(xml(ref_list(ref())))
        self.assertEqual([], problems(results))
        self.assertEqual(
            [
                "ref-list presence",
                "ref presence in ref-list",
                "element-citation",
                "mixed-citation",
                "@publication-type",
                "reference source",
                "reference article-title",
                "reference year",
                "reference authors",
                "reference year",
                "reference year",
            ],
            [r["title"] for r in results],
        )

    def test_missing_element_citation(self):
        results = validate_one(element_citation="")
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["element_citation_error_level"], results[0]["response"])
        self.assertEqual("/article/back/ref-list/ref", results[0]["xpath"])
        self.assertEqual(
            'Line 3: Reference B1: <ref id="B1"> does not have <element-citation>', results[0]["message"]
        )
        self.assertEqual(
            'Add <element-citation> inside <ref id="B1">, with each part of the '
            "reference (authors, title, source, year...) identified by its own element",
            results[0]["advice"],
        )

    def test_missing_mixed_citation(self):
        results = validate_one(mixed=None)
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["mixed_citation_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: Reference B1: <ref id="B1"> does not have <mixed-citation>', results[0]["message"]
        )
        self.assertEqual(
            'Add <mixed-citation> inside <ref id="B1"> with the full text of the '
            "reference, as it appears in the document",
            results[0]["advice"],
        )

    def test_invalid_publication_type(self):
        results = validate_one(
            element_citation='<element-citation publication-type="article">'
            "<source>J</source><year>2010</year></element-citation>",
        )
        self.assertEqual(["@publication-type"], [r["title"] for r in results])
        self.assertEqual(RULES["publication_type_error_level"], results[0]["response"])
        self.assertEqual(
            'Line 3: Reference B1: In <element-citation publication-type="article">, the value '
            '"article" of @publication-type is not allowed',
            results[0]["message"],
        )

    def test_missing_publication_type(self):
        results = validate_one(
            element_citation="<element-citation><source>J</source><year>2010</year></element-citation>",
        )
        self.assertEqual(
            "Line 3: Reference B1: <element-citation> does not have the attribute @publication-type",
            results[0]["message"],
        )

    def test_required_by_publication_type(self):
        results = validate_one(
            element_citation='<element-citation publication-type="journal"></element-citation>',
            mixed="X.",
        )
        self.assertEqual(
            [
                "reference source",
                "reference article-title",
                "reference year",
                "reference authors",
            ],
            [r["title"] for r in results],
        )
        self.assertEqual(
            'Line 3: Reference B1: <element-citation publication-type="journal"> does not have <source>',
            results[0]["message"],
        )
        self.assertEqual(
            'Line 3: Reference B1: <element-citation publication-type="journal"> has no authors',
            results[3]["message"],
        )
        self.assertEqual(
            'Identify the authors inside <person-group person-group-type="author">: '
            "each person with <name> (<surname> and <given-names>) and each "
            "institution with <collab>",
            results[3]["advice"],
        )

    def test_webpage_does_not_require_year(self):
        results = validate_one(
            element_citation='<element-citation publication-type="webpage">'
            "<source>Site</source></element-citation>",
            mixed="Site.",
        )
        self.assertEqual([], results)

    def test_other_requires_nothing(self):
        results = validate_one(
            element_citation='<element-citation publication-type="other"></element-citation>',
            mixed="X.",
        )
        self.assertEqual([], results)

    def test_collab_counts_as_author(self):
        results = validate_one(
            element_citation='<element-citation publication-type="book">'
            "<person-group><collab>WHO</collab></person-group>"
            "<source>Book</source><publisher-name>WHO</publisher-name>"
            "<year>2010</year></element-citation>",
            mixed="WHO. Book. Geneva: WHO; 2010.",
        )
        self.assertEqual([], results)

    def test_missing_source_and_article_title_advice(self):
        # #1519 / #1512: a orientação é uma frase inteira, sem partes
        # interpoladas em inglês ("reference source", "article title")
        results = validate_one(
            element_citation='<element-citation publication-type="journal">'
            '<person-group person-group-type="author"><name><surname>Silva</surname>'
            "<given-names>J</given-names></name></person-group>"
            "<year>2010</year></element-citation>",
            mixed="Silva J. 2010.",
        )
        self.assertEqual(
            [
                (
                    "reference source",
                    RULES["source_error_level"],
                    3,
                    'Line 3: Reference B1: <element-citation publication-type="journal"> does not have <source>',
                    'Add <source>Cadernos de Saúde Pública</source> inside <element-citation publication-type="journal">',
                ),
                (
                    "reference article-title",
                    RULES["article_title_error_level"],
                    3,
                    'Line 3: Reference B1: <element-citation publication-type="journal"> does not have <article-title>',
                    'Add <article-title> inside <element-citation publication-type="journal">',
                ),
            ],
            [(r["title"], r["response"], r["line"], r["message"], r["advice"]) for r in results],
        )


    def test_empty_required_parts(self):
        # revisão do #1597: 1413-8123-csc-31-06-e16232024.xml, B34 (<source/>)
        results = validate_one(
            element_citation='<element-citation publication-type="journal">\n'
            '<person-group person-group-type="author"><name><surname>Silva</surname>'
            "<given-names>J</given-names></name></person-group>\n"
            "<article-title/>\n"
            "<source/>\n"
            "<year> </year>\n"
            "</element-citation>",
            mixed="Silva J. MMWR Morb Mortal Wkly Rep. 2022.",
        )
        self.assertEqual(
            [
                (
                    "reference source",
                    RULES["source_error_level"],
                    6,
                    "/article/back/ref-list/ref/element-citation/source",
                    "Line 6: Reference B1: <source> is empty",
                    "Write the content of <source>. Example: <source>Cadernos de Saúde Pública</source>",
                ),
                (
                    "reference article-title",
                    RULES["article_title_error_level"],
                    5,
                    "/article/back/ref-list/ref/element-citation/article-title",
                    "Line 5: Reference B1: <article-title> is empty",
                    "Write the content of <article-title>. Example: <article-title>",
                ),
                (
                    "reference year",
                    RULES["year_error_level"],
                    7,
                    "/article/back/ref-list/ref/element-citation/year",
                    "Line 7: Reference B1: <year> is empty",
                    "Write the content of <year>. Example: <year>2019</year>",
                ),
            ],
            [
                (r["title"], r["response"], r["line"], r["xpath"], r["message"], r["advice"])
                for r in results
                if r["title"].startswith("reference ")
            ],
        )

    def test_book_with_empty_source(self):
        # revisão do #1597: XML do comentário do revisor
        results = validate_one(
            element_citation='<element-citation publication-type="book">\n'
            '<person-group person-group-type="author"><name><surname>Silva</surname>'
            "<given-names>J</given-names></name></person-group>\n"
            "<source/>\n"
            "<year>2022</year>\n"
            "</element-citation>",
            mixed="Silva J. MMWR Morb Mortal Wkly Rep. 2022.",
        )
        results = [r for r in results if r["title"] == "reference source"]
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["source_error_level"], results[0]["response"])
        self.assertEqual("Line 5: Reference B1: <source> is empty", results[0]["message"])


class PublisherNameTest(unittest.TestCase):
    # decisão da usuária na revisão do #1597: <publisher-name> exigido em
    # referências de livro
    BOOK = (
        '<element-citation publication-type="{publication_type}">\n'
        '<person-group person-group-type="author"><name><surname>Silva</surname>'
        "<given-names>J</given-names></name></person-group>\n"
        "<source>Saúde e sociedade</source>\n"
        "{publisher}"
        "<year>2010</year>\n"
        "</element-citation>"
    )

    def _results(self, publisher="", publication_type="book", rules=None):
        element_citation = self.BOOK.format(
            publication_type=publication_type, publisher=publisher
        )
        return [
            r
            for r in validate(xml(ref_list(ref(element_citation, "Silva J. Saúde e sociedade. 2010."))), rules)
            if r["title"] == "reference publisher-name"
        ]

    def test_book_without_publisher_name(self):
        results = self._results()
        self.assertEqual(
            [
                (
                    RULES["publisher_name_error_level"],
                    3,
                    "/article/back/ref-list/ref/element-citation",
                    'Line 3: Reference B1: <element-citation publication-type="book"> does not have <publisher-name>',
                    'Add <publisher-name>Editora Fiocruz</publisher-name> inside <element-citation publication-type="book">',
                    "<publisher-name>",
                    None,
                )
            ],
            [
                (r["response"], r["line"], r["xpath"], r["message"], r["advice"], r["expected_value"], r["got_value"])
                for r in results
            ],
        )

    def test_book_with_empty_publisher_name(self):
        results = self._results(publisher="<publisher-name> </publisher-name>\n")
        self.assertEqual(
            [
                (
                    RULES["publisher_name_error_level"],
                    6,
                    "/article/back/ref-list/ref/element-citation/publisher-name",
                    "Line 6: Reference B1: <publisher-name> is empty",
                    "Write the content of <publisher-name>. Example: <publisher-name>Editora Fiocruz</publisher-name>",
                )
            ],
            [(r["response"], r["line"], r["xpath"], r["message"], r["advice"]) for r in results],
        )

    def test_book_with_publisher_name(self):
        results = self._results(publisher="<publisher-name>Editora Fiocruz</publisher-name>\n")
        self.assertEqual(
            [("OK", 6, "/article/back/ref-list/ref/element-citation/publisher-name")],
            [(r["response"], r["line"], r["xpath"]) for r in results],
        )

    def test_only_book_requires_publisher_name(self):
        for publication_type in ("thesis", "report", "confproc", "journal"):
            with self.subTest(publication_type=publication_type):
                self.assertEqual([], self._results(publication_type=publication_type))

    def test_requires_is_configurable(self):
        requires = dict(RULES["publication_type_requires"])
        requires["book"] = ["year", "source", "person-group"]
        requires["thesis"] = ["year", "source", "person-group", "publisher-name"]
        rules = {"publication_type_requires": requires, "publisher_name_error_level": "WARNING"}
        self.assertEqual([], self._results(rules=rules))
        results = self._results(publication_type="thesis", rules=rules)
        self.assertEqual(["WARNING"], [r["response"] for r in results])
        self.assertIn("book", RULES["publication_type_requires"])
        self.assertIn("publisher-name", RULES["publication_type_requires"]["book"])


class YearTest(unittest.TestCase):
    def _ec(self, year):
        return (
            '<element-citation publication-type="other">'
            f"<source>S</source><year>{year}</year></element-citation>"
        )

    def test_year_format(self):
        results = validate_one(self._ec("2010a"), mixed="S. 2010a.")
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["year_error_level"], results[0]["response"])
        self.assertEqual("/article/back/ref-list/ref/element-citation/year", results[0]["xpath"])
        self.assertEqual(
            'Line 3: Reference B1: The content "2010a" of <year> does not follow the format YYYY',
            results[0]["message"],
        )

    def test_year_after_limit(self):
        results = validate_one(self._ec("2016"), mixed="S. 2016.")
        self.assertEqual(1, len(results))
        self.assertEqual(
            "Line 3: Reference B1: The reference year 2016 is later than 2015: the document was "
            "published in 2014 and a reference can be at most 1 year(s) later",
            results[0]["message"],
        )
        self.assertEqual(
            "Check the year of the reference. If 2016 is correct, check the "
            "publication year of the document in <pub-date>",
            results[0]["advice"],
        )

    def test_year_up_to_limit(self):
        self.assertEqual([], validate_one(self._ec("2015"), mixed="S. 2015."))

    def test_max_years_from_rules(self):
        results = validate_one(
            self._ec("2016"), mixed="S. 2016.", rules={"year_max_years_after_citing_year": 2}
        )
        self.assertEqual([], results)

    def test_collection_date_has_priority(self):
        pub_date = (
            '<pub-date date-type="pub"><year>2014</year></pub-date>'
            '<pub-date date-type="collection"><year>2016</year></pub-date>'
        )
        self.assertEqual([], validate_one(self._ec("2017"), mixed="S. 2017.", pub_date=pub_date))

    def test_without_publication_date_does_not_stop_validation(self):
        results = validate(xml(ref_list(ref(self._ec("2099"), "S. 2099.")), pub_date=""))
        self.assertEqual([], problems(results))
        self.assertEqual(1, [r["title"] for r in results].count("reference year"))

    def test_sub_article_uses_its_date_or_the_article_date(self):
        sub_articles = (
            '<sub-article article-type="reply" id="s1" xml:lang="en">'
            '<front-stub><pub-date date-type="pub"><year>2020</year></pub-date></front-stub>'
            f'<back>{ref_list(ref(self._ec("2021"), "S. 2021.", id="R1"))}</back>'
            "</sub-article>"
            '<sub-article article-type="reply" id="s2" xml:lang="en">'
            f'<front-stub/><back>{ref_list(ref(self._ec("2021"), "S. 2021.", id="R2"))}</back>'
            "</sub-article>"
        )
        results = problems(validate(xml(ref_list(ref()), sub_articles=sub_articles)))
        self.assertEqual([("s2", "reference year")], [(r["parent_id"], r["title"]) for r in results])


class CommentTest(unittest.TestCase):
    LINK = '<ext-link ext-link-type="uri" xlink:href="http://x.org">http://x.org</ext-link>'

    def _validate(self, content):
        ec = (
            '<element-citation publication-type="webpage">'
            f"<source>Site</source>{content}</element-citation>"
        )
        return [r for r in validate_one(ec, mixed="Site. Available from: http://x.org") if r["title"] == "comment is required or not"]

    def test_text_and_link_inside_comment(self):
        self.assertEqual([], self._validate(f"<comment>Available from: {self.LINK}</comment>"))

    def test_text_before_link_without_comment(self):
        results = self._validate(f"Available from: {self.LINK}")
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["comment_error_level"], results[0]["response"])
        self.assertEqual("/article/back/ref-list/ref/element-citation/ext-link", results[0]["xpath"])
        self.assertEqual(
            'Line 3: Reference B1: The text "Available from:" before <ext-link ext-link-type="uri" '
            'xlink:href="http://x.org"> is not identified',
            results[0]["message"],
        )
        self.assertEqual(
            "Put the text and the link inside <comment>. Example: <comment>Available "
            f"from: {self.LINK}</comment>",
            results[0]["advice"],
        )

    def test_empty_comment_and_text_outside(self):
        results = self._validate(f"<comment/>Available from: {self.LINK}")
        self.assertEqual(
            'Line 3: Reference B1: <comment> is empty and the text "Available from:" before the link is outside it',
            results[0]["message"],
        )
        self.assertEqual(
            ["/article/back/ref-list/ref/element-citation/ext-link"],
            [r["xpath"] for r in results[0]["related"]],
        )

    def test_empty_comment_without_text(self):
        results = self._validate(f"<comment/>{self.LINK}")
        self.assertEqual("Line 3: Reference B1: <comment> is empty", results[0]["message"])
        self.assertEqual(self.LINK, results[0]["expected_value"])

    def test_comment_with_only_link(self):
        results = self._validate(f"<comment>{self.LINK}</comment>")
        self.assertEqual(
            "Line 3: Reference B1: <comment> has the link but no text before it", results[0]["message"]
        )

    def test_comment_with_only_link_expects_only_ext_link(self):
        # revisão do #1597: 0001-3765-aabc-98-02-e20250518.xml, B4
        link = (
            '<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.1109/ICRAI.2016.7791232">'
            "https://doi.org/10.1109/ICRAI.2016.7791232</ext-link>"
        )
        results = self._validate(f"\n<comment>\n  {link}\n</comment>\n")
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual(RULES["comment_error_level"], result["response"])
        self.assertEqual(4, result["line"])
        self.assertEqual("/article/back/ref-list/ref/element-citation/comment", result["xpath"])
        self.assertEqual("Line 4: Reference B1: <comment> has the link but no text before it", result["message"])
        self.assertEqual(
            'If the reference has a text before the link (for example, "Available from:"), '
            f"put it inside <comment> before the link. Otherwise, remove <comment> and keep only {link}",
            result["advice"],
        )
        self.assertEqual(link, result["expected_value"])

        # o valor esperado aplicado no lugar do <comment> passa na validação
        self.assertEqual([], self._validate(result["expected_value"]))

    def test_text_before_link_expects_comment(self):
        results = self._validate(f"Available from: {self.LINK}")
        self.assertEqual(
            f"<comment>Available from: {self.LINK}</comment>", results[0]["expected_value"]
        )


class PagesTest(unittest.TestCase):
    def _validate(self, pages, mixed="Silva J. Title. Journal. 2010."):
        ec = JOURNAL.replace("</element-citation>", pages + "</element-citation>")
        return validate_one(ec, mixed=mixed)

    def test_page_value_problem(self):
        for value in ("379", "e72", "145S", "xiv", "e02410-16", "L031502:1"):
            with self.subTest(value=value):
                self.assertIsNone(page_value_problem(value))
        self.assertEqual("article_number", page_value_problem("Article 5672"))
        self.assertEqual("range", page_value_problem("1-40"))
        self.assertEqual("other", page_value_problem("mar. 1999"))

    def test_fpage_and_lpage(self):
        self.assertEqual([], self._validate("<fpage>10</fpage><lpage>20</lpage>"))

    def test_fpage_without_lpage(self):
        results = self._validate("<fpage>10</fpage>")
        self.assertEqual(["lpage when fpage"], [r["title"] for r in results])
        self.assertEqual(
            "Line 3: Reference B1: The reference has <fpage> but no <lpage>", results[0]["message"]
        )
        self.assertEqual(
            "Add <lpage> with the last page after <fpage>. If the reference has "
            "only one page, repeat it: <lpage>10</lpage>",
            results[0]["advice"],
        )

    def test_fpage_without_lpage_looks_like_article_number(self):
        results = self._validate("<fpage>e123</fpage>")
        self.assertTrue(results[0]["advice"].startswith('If "e123" is the article number'))

    def test_fpage_without_lpage_looks_like_size(self):
        results = self._validate("<fpage>250</fpage>", mixed="Silva J. Title. Journal. 2010. 250 p.")
        self.assertTrue(results[0]["advice"].startswith('If "250" is the total number of pages'))

    def test_range_in_fpage(self):
        results = problems(
            validate(xml(ref_list(ref(JOURNAL.replace("</element-citation>", "<fpage>1-40</fpage><lpage>40</lpage></element-citation>"))))),
            "page value",
        )
        self.assertEqual(1, len(results))
        self.assertEqual("fpage", results[0]["sub_item"])
        self.assertEqual(
            'Line 3: Reference B1: The content "1-40" of <fpage> is not a page number', results[0]["message"]
        )
        self.assertEqual(
            '"1-40" has more than one page: identify the first page with <fpage> '
            "and the last page with <lpage>",
            results[0]["advice"],
        )

    def test_crossref_max_length(self):
        value = "(WHO Technical Report Series, 894)"
        results = [
            r for r in self._validate(f"<fpage>{value}</fpage><lpage>2</lpage>")
            if r["title"] == "max length"
        ]
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["crossref_max_length_error_level"], results[0]["response"])
        self.assertEqual(
            "Line 3: Reference B1: <fpage> has 34 characters, but Crossref accepts at most 32",
            results[0]["message"],
        )

    def test_crossref_max_length_ignores_lpage(self):
        results = self._validate(f"<fpage>1</fpage><lpage>{'1' * 40}</lpage>")
        self.assertNotIn("max length", [r["title"] for r in results])


class OtherElementsTest(unittest.TestCase):
    def _validate(self, extra, rules=None, **kwargs):
        ec = JOURNAL.replace("</element-citation>", extra + "</element-citation>")
        return validate_one(ec, rules=rules, **kwargs)

    def test_size_units(self):
        self.assertEqual([], self._validate('<size units="pages">200</size>'))
        results = self._validate('<size units="pp">200</size>')
        self.assertEqual(
            'Line 3: Reference B1: In <size units="pp">, the value "pp" of @units is not allowed',
            results[0]["message"],
        )
        results = self._validate("<size>200</size>")
        self.assertEqual(
            "Line 3: Reference B1: <size> does not have the attribute @units", results[0]["message"]
        )

    def test_date_in_citation_content_type(self):
        self.assertEqual(
            [],
            self._validate('<date-in-citation content-type="access-date">2020</date-in-citation>'),
        )
        results = self._validate('<date-in-citation content-type="update">2020</date-in-citation>')
        self.assertEqual(["date-in-citation content-type"], [r["title"] for r in results])

    def test_name_without_surname(self):
        ec = JOURNAL.replace(
            "</person-group>", "<name><given-names>Ana</given-names></name></person-group>"
        )
        results = validate_one(ec)
        self.assertEqual(1, len(results))
        self.assertEqual(
            "/article/back/ref-list/ref/element-citation/person-group/name[2]",
            results[0]["xpath"],
        )
        self.assertEqual("Line 3: Reference B1: <name> does not have <surname>", results[0]["message"])

    def test_chapter_title_by_dtd_version(self):
        self.assertEqual([], self._validate("<chapter-title>C</chapter-title>", dtd="1.1"))
        results = self._validate("<chapter-title>C</chapter-title>", dtd="1.3")
        self.assertEqual(["part-title"], [r["title"] for r in results])
        self.assertEqual(
            "Line 3: Reference B1: In documents with DTD version 1.3, the title of a part of a book "
            "is identified with <part-title>, not with <chapter-title>",
            results[0]["message"],
        )

    def test_dtd_version_from_rules(self):
        results = self._validate("<chapter-title>C</chapter-title>", rules={"dtd_version": "1.3"})
        self.assertEqual(["part-title"], [r["title"] for r in results])

    def test_more_than_one_ext_link(self):
        link = '<ext-link ext-link-type="uri" xlink:href="http://x.org">x</ext-link>'
        results = [
            r for r in self._validate(f"<comment>Available from: {link} and {link}</comment>")
            if r["title"] == "element-citation ext-link count"
        ]
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["ext_link_count_element_citation_error_level"], results[0]["response"])
        self.assertEqual(
            "Line 3: Reference B1: <element-citation publication-type=\"journal\"> has 2 <ext-link>, "
            "but only one is allowed",
            results[0]["message"],
        )
        self.assertEqual(
            "Keep only one <ext-link> in <element-citation publication-type=\"journal\"> "
            "(lines 3, 3) and remove the others",
            results[0]["advice"],
        )

    def test_mixed_citation_sub_tags(self):
        results = validate_one(mixed="<b>Silva J</b>. <italic>Title</italic>. Journal. 2010.")
        self.assertEqual(["mixed-citation sub elements"], [r["title"] for r in results])
        self.assertEqual("/article/back/ref-list/ref/mixed-citation/b", results[0]["xpath"])
        self.assertEqual(
            "Line 3: Reference B1: <b> is not allowed in <mixed-citation>", results[0]["message"]
        )
        self.assertEqual(
            "Remove the tag <b> and keep its text. In <mixed-citation> only these "
            "elements are allowed: <bold>, <italic>, <sup>, <sub>, <ext-link>",
            results[0]["advice"],
        )

    def test_text_not_marked_is_not_reported_with_year_and_source(self):
        results = validate_one(mixed="Silva J. Title. Journal. 2010. Some information not marked.")
        self.assertEqual([], problems(results, "element-citation versus mixed-citation"))

    def _not_marked_without(self, element_citation):
        results = validate_one(
            element_citation=element_citation,
            mixed="Silva J. Title. Journal. 2010. Some information not marked.",
        )
        return problems(results, "element-citation versus mixed-citation")

    def test_text_not_marked_is_reported_without_year(self):
        results = self._not_marked_without(JOURNAL.replace("<year>2010</year>", ""))
        self.assertEqual(
            ['Line 3: Reference B1: The text "2010. Some information not marked" of '
             "<mixed-citation> is not identified in <element-citation>"],
            [r["message"] for r in results],
        )

    def test_text_not_marked_is_reported_without_source(self):
        results = self._not_marked_without(JOURNAL.replace("<source>Journal</source>", ""))
        self.assertEqual(
            ['Line 3: Reference B1: The text "Some information not marked" of '
             "<mixed-citation> is not identified in <element-citation>"],
            [r["message"] for r in results],
        )

    def test_text_not_marked_is_reported_with_empty_year(self):
        results = self._not_marked_without(JOURNAL.replace("<year>2010</year>", "<year> </year>"))
        self.assertEqual(1, len(results))

    def test_text_not_marked_is_reported_with_empty_source(self):
        results = self._not_marked_without(JOURNAL.replace("<source>Journal</source>", "<source/>"))
        self.assertEqual(1, len(results))

    def test_text_not_marked(self):
        results = self._not_marked_without(JOURNAL.replace("<year>2010</year>", ""))
        results = [r for r in results if "Some information" in r["got_value"]]
        self.assertEqual(1, len(results))
        self.assertEqual(RULES["not_marked_data_error_level"], results[0]["response"])
        self.assertEqual(
            ["/article/back/ref-list/ref/element-citation"],
            [r["xpath"] for r in results[0]["related"]],
        )

    def test_label_is_not_reported_as_not_marked(self):
        back = ref_list(
            '<ref id="B1"><label>12</label><mixed-citation>12 Silva J. Title. Journal. 2010.'
            f"</mixed-citation>{JOURNAL}</ref>"
        )
        self.assertEqual([], problems(validate(xml(back))))


class DocumentsTest(unittest.TestCase):
    def test_sub_article_context_and_nested_counted_once(self):
        nested = (
            '<sub-article article-type="reply" id="s1" xml:lang="en"><front-stub/>'
            f'<back>{ref_list(ref(mixed=None, id="R1"))}</back>'
            '<sub-article article-type="reply" id="s2" xml:lang="en"><front-stub/>'
            f'<back>{ref_list(ref(mixed=None, id="R2"))}</back>'
            "</sub-article></sub-article>"
        )
        results = problems(validate(xml(ref_list(ref()), sub_articles=nested)))
        self.assertEqual(
            [
                ("sub-article", "s1", "/article/sub-article/back/ref-list/ref"),
                ("sub-article", "s2", "/article/sub-article/sub-article/back/ref-list/ref"),
            ],
            [(r["parent"], r["parent_id"], r["xpath"]) for r in results],
        )

    def test_sub_article_without_article_type_is_validated(self):
        sub = (
            '<sub-article id="s1"><front-stub/>'
            f'<back>{ref_list(ref(mixed=None))}</back></sub-article>'
        )
        results = problems(validate(xml(ref_list(ref()), sub_articles=sub)))
        self.assertEqual(["s1"], [r["parent_id"] for r in results if r["title"] == "mixed-citation"])

    def test_rules_are_not_changed(self):
        rules = {"year_error_level": "ERROR"}
        validate(xml(ref_list(ref())), rules)
        self.assertEqual({"year_error_level": "ERROR"}, rules)

    def test_validate_ref(self):
        node = xml(ref_list(ref(element_citation=""))).find(".//ref")
        results = [r for r in validate_ref(node, RULES) if r["response"] != "OK"]
        self.assertEqual(["element-citation"], [r["title"] for r in results])


class RefSubjectTest(unittest.TestCase):
    """As mensagens identificam a referência pelo @id e pelo <label> (#1672)."""

    WITHOUT_YEAR = JOURNAL.replace("<year>2010</year>", "")

    def _messages(self, ref_xml, title=None):
        return [r["message"] for r in problems(validate(xml(ref_list(ref_xml))), title)]

    def test_id_and_label(self):
        ref_xml = (
            '<ref id="B2"><label>2</label>'
            "<mixed-citation>2. Silva J. Title. Journal.</mixed-citation>"
            f"{self.WITHOUT_YEAR}</ref>"
        )
        self.assertEqual(
            ['Line 3: Reference B2 (2): <element-citation publication-type="journal"> does not have <year>'],
            self._messages(ref_xml, "reference year"),
        )

    def test_only_id(self):
        self.assertEqual(
            ['Line 3: Reference B2: <element-citation publication-type="journal"> does not have <year>'],
            self._messages(ref(self.WITHOUT_YEAR, id="B2"), "reference year"),
        )

    def test_only_label(self):
        ref_xml = (
            "<ref><label>2</label>"
            "<mixed-citation>2. Silva J. Title. Journal.</mixed-citation>"
            f"{self.WITHOUT_YEAR}</ref>"
        )
        self.assertEqual(
            ['Line 3: Reference 2: <element-citation publication-type="journal"> does not have <year>'],
            self._messages(ref_xml, "reference year"),
        )

    def test_without_id_and_label(self):
        ref_xml = (
            "<ref><mixed-citation>Silva J. Title. Journal.</mixed-citation>"
            f"{self.WITHOUT_YEAR}</ref>"
        )
        self.assertEqual(
            ['Line 3: <element-citation publication-type="journal"> does not have <year>'],
            self._messages(ref_xml, "reference year"),
        )

    def test_each_reference_is_identified(self):
        back = ref_list(ref(id="B1"), ref(self.WITHOUT_YEAR, id="B2"), ref(self.WITHOUT_YEAR, id="B3"))
        self.assertEqual(
            [
                'Line 3: Reference B2: <element-citation publication-type="journal"> does not have <year>',
                'Line 3: Reference B3: <element-citation publication-type="journal"> does not have <year>',
            ],
            [r["message"] for r in problems(validate(xml(back)), "reference year")],
        )

    def test_ok_message_is_identified(self):
        results = [
            r for r in validate(xml(ref_list(ref(id="B7"))))
            if r["title"] == "reference year" and r["response"] == "OK"
        ]
        self.assertTrue(results)
        for r in results:
            self.assertTrue(r["message"].startswith("Line 3: Reference B7: "), r["message"])

    def test_ref_list_messages_are_not_changed(self):
        self.assertEqual(
            ["Line 3: <ref-list> has no <ref>"],
            [r["message"] for r in problems(validate(xml(ref_list())), "ref presence in ref-list")],
        )


if __name__ == "__main__":
    unittest.main()
