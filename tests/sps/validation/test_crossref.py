import unittest

from lxml import etree

from packtools.sps.validation.crossref import (
    DEFAULT_RULES,
    XMLCrossrefValidation,
    is_valid_doi,
    is_valid_isbn,
    is_valid_issn,
    is_valid_name,
)
from packtools.sps.validation.xml_validations import validate_crossref
from packtools.sps.validation.xml_validator import validate_xml_content
from tests.sps.validation.rules_for_tests import all_rules, rules as rules_for

RULES = rules_for("crossref")
LENGTH_LEVEL = RULES["crossref_length_error_level"]
FORMAT_LEVEL = RULES["crossref_format_error_level"]
REFERENCE_LEVEL = RULES["crossref_reference_error_level"]


def article(front="", contribs="", refs="", sub_article=""):
    return etree.fromstring(
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
        'article-type="research-article" xml:lang="en">\n'
        "<front>\n"
        "<journal-meta><journal-title-group>"
        "<journal-title>Revista</journal-title>"
        "<abbrev-journal-title>Rev.</abbrev-journal-title>"
        "</journal-title-group></journal-meta>\n"
        f"<article-meta>{front}<contrib-group>{contribs}</contrib-group></article-meta>\n"
        "</front>\n"
        f"<back><ref-list>{refs}</ref-list></back>\n"
        f"{sub_article}</article>"
    )


def ref(content):
    return (
        '<ref id="B1"><mixed-citation>x</mixed-citation>'
        f'<element-citation publication-type="book">{content}</element-citation></ref>'
    )


def author(name="<surname>Silva</surname><given-names>Ana</given-names>", extra=""):
    return f'<contrib contrib-type="author"><name>{name}</name>{extra}</contrib>'


def validate(xmltree, **params):
    return list(XMLCrossrefValidation(xmltree, {**RULES, **params}).validate())


def problems(xmltree, **params):
    return [item for item in validate(xmltree, **params) if item["response"] != "OK"]


class PatternTest(unittest.TestCase):
    def test_name(self):
        for value in ("Silva", "Ana Maria", "D'Ávila", "Silva Jr.", "Luís 2", "O'Neil-Smith"):
            with self.subTest(value=value):
                self.assertTrue(is_valid_name(value))
        for value in ("?", "?Ana", "1 2", "Ana 1 2", "12 Silva 3"):
            with self.subTest(value=value):
                self.assertFalse(is_valid_name(value))

    def test_doi(self):
        self.assertTrue(is_valid_doi("10.1590/0001-3765202420230001"))
        self.assertTrue(is_valid_doi("10.1590/" + "a" * 200))
        self.assertFalse(is_valid_doi("10.1590/" + "a" * 201))
        self.assertFalse(is_valid_doi("10.11/abc"))
        self.assertFalse(is_valid_doi("doi:10.1590/abc"))

    def test_issn(self):
        for value in ("0001-3765", "00013765", "1234-567X"):
            with self.subTest(value=value):
                self.assertTrue(is_valid_issn(value))
        for value in ("1234-567x", "ISSN 0001-3765", "0001 3765", "123-4567"):
            with self.subTest(value=value):
                self.assertFalse(is_valid_issn(value))

    def test_isbn(self):
        for value in ("978-85-7811-079-6", "8571108935", "85-7110-893-5", "978 85 7811 079 6"):
            with self.subTest(value=value):
                self.assertTrue(is_valid_isbn(value))
        for value in ("ISBN 978-85-7811-079-6", "978-85", "978.85.7811.079.6", "85-7110-893-x"):
            with self.subTest(value=value):
                self.assertFalse(is_valid_isbn(value))


class FrontLengthTest(unittest.TestCase):
    def test_valid_front_has_no_problem(self):
        xmltree = article(front="<elocation-id>e20240012</elocation-id>", contribs=author())
        self.assertEqual([], problems(xmltree))

    def test_long_elocation_id(self):
        value = "e" + "1" * 32
        xmltree = article(front=f"<elocation-id>{value}</elocation-id>")
        [item] = problems(xmltree)
        self.assertEqual("elocation-id", item["item"])
        self.assertEqual("item_number", item["sub_item"])
        self.assertEqual("length", item["validation_type"])
        self.assertEqual(LENGTH_LEVEL, item["response"])
        self.assertEqual(value, item["got_value"])
        self.assertEqual(
            "Line 4: The content of <elocation-id> has 33 characters, more than "
            "the 32 accepted by Crossref in <item_number>",
            item["message"],
        )
        self.assertEqual(
            f'Shorten "{value}" to at most 32 characters, keeping in '
            "<elocation-id> only the data it identifies. Example: e20240012",
            item["advice"],
        )

    def test_long_journal_titles(self):
        xmltree = article()
        xmltree.find(".//journal-title").text = "T" * 256
        xmltree.find(".//abbrev-journal-title").text = "A" * 151
        result = {item["sub_item"]: item for item in problems(xmltree)}
        self.assertEqual({"full_title", "abbrev_title"}, set(result))
        self.assertIn("256 characters", result["full_title"]["message"])
        self.assertIn("151 characters", result["abbrev_title"]["message"])

    def test_volume_issue_and_pages_are_left_to_other_modules(self):
        long = "x" * 40
        xmltree = article(
            front=f"<volume>{long}</volume><issue>{long}</issue>"
            f"<fpage>{long}</fpage><lpage>{long}</lpage>"
        )
        self.assertEqual([], problems(xmltree))


class ContribTest(unittest.TestCase):
    def test_long_names(self):
        surname = "S" * 61
        xmltree = article(
            contribs=author(
                f"<surname>{surname}</surname><given-names>{'G' * 61}</given-names>"
                f"<suffix>{'J' * 11}</suffix>"
            )
            + f'<contrib contrib-type="author"><collab>{"C" * 512}</collab></contrib>'
        )
        result = {item["sub_item"]: item for item in problems(xmltree)}
        self.assertEqual({"surname", "given_name", "suffix", "organization"}, set(result))
        self.assertEqual(LENGTH_LEVEL, result["surname"]["response"])
        self.assertEqual(surname, result["surname"]["got_value"])

    def test_name_format(self):
        xmltree = article(contribs=author("<surname>?</surname><given-names>Ana 1 2</given-names>"))
        result = {item["sub_item"]: item for item in problems(xmltree)}
        self.assertEqual({"surname", "given_name"}, set(result))
        self.assertEqual(FORMAT_LEVEL, result["given_name"]["response"])
        self.assertEqual(
            'Line 4: The name "Ana 1 2" in <given-names> is not accepted by '
            "Crossref in <given_name>: it has question marks or numbers in a "
            "position that the format does not allow",
            result["given_name"]["message"],
        )

    def test_long_name_reports_only_length(self):
        xmltree = article(contribs=author(f"<surname>1 {'a' * 60} 1</surname>"))
        [item] = problems(xmltree)
        self.assertEqual("length", item["validation_type"])

    def test_whitespace_is_normalized(self):
        xmltree = article(contribs=author("<surname>\n  Silva\n  </surname>"))
        self.assertEqual([], problems(xmltree))

    def test_orcid_with_lowercase_x(self):
        orcid = '<contrib-id contrib-id-type="orcid">0000-0002-1825-009x</contrib-id>'
        [item] = problems(article(contribs=author(extra=orcid)))
        self.assertEqual("ORCID", item["sub_item"])
        self.assertEqual(FORMAT_LEVEL, item["response"])
        self.assertIn("Example: 0000-0002-1825-009X", item["advice"])

    def test_other_orcid_problems_are_left_to_article_contribs(self):
        for value in (
            "0000-0002-1825-009X",
            "https://orcid.org/0000-0002-1825-0097",
            "00000-0002-4601-9386",
        ):
            with self.subTest(value=value):
                orcid = f'<contrib-id contrib-id-type="orcid">{value}</contrib-id>'
                self.assertEqual([], problems(article(contribs=author(extra=orcid))))

    def test_contribs_of_sub_article(self):
        sub_article = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt">'
            f"<front-stub><contrib-group>{author('<surname>?</surname>')}</contrib-group>"
            "</front-stub></sub-article>"
        )
        [item] = problems(article(sub_article=sub_article))
        self.assertEqual("sub-article", item["parent"])
        self.assertEqual("s1", item["parent_id"])


class DoiTest(unittest.TestCase):
    def test_article_doi_with_long_suffix(self):
        doi = "10.1590/" + "a" * 201
        xmltree = article(front=f'<article-id pub-id-type="doi">{doi}</article-id>')
        [item] = problems(xmltree)
        self.assertEqual("doi", item["sub_item"])
        self.assertEqual(FORMAT_LEVEL, item["response"])

    def test_other_article_doi_problems_are_left_to_article_doi(self):
        xmltree = article(front='<article-id pub-id-type="doi">https://doi.org/10.1590/abc</article-id>')
        self.assertEqual([], problems(xmltree))


class ReferenceTest(unittest.TestCase):
    def test_valid_reference(self):
        xmltree = article(
            refs=ref(
                "<edition>2</edition><isbn>978-85-7811-079-6</isbn><issn>0001-3765</issn>"
                '<pub-id pub-id-type="doi">https://doi.org/10.1590/abc</pub-id>'
            )
        )
        self.assertEqual([], problems(xmltree))

    def test_long_edition(self):
        xmltree = article(refs=ref("<edition>5. ed. rev. ampl</edition>"))
        [item] = problems(xmltree)
        self.assertEqual("edition", item["item"])
        self.assertEqual("edition_number", item["sub_item"])
        self.assertEqual(REFERENCE_LEVEL, item["response"])
        self.assertEqual(
            'Shorten "5. ed. rev. ampl" to at most 15 characters, keeping in '
            "<edition> only the data it identifies. Example: 2",
            item["advice"],
        )

    def test_invalid_doi_issn_and_isbn(self):
        xmltree = article(
            refs=ref(
                '<pub-id pub-id-type="doi">10.31681\\jetol.457046</pub-id>'
                "<issn>ISSN 0001-3765</issn><isbn>ISBN 978-85-7811-079-6</isbn>"
            )
        )
        result = {item["sub_item"]: item for item in problems(xmltree)}
        self.assertEqual({"doi", "issn", "isbn"}, set(result))
        self.assertEqual(REFERENCE_LEVEL, result["doi"]["response"])
        self.assertEqual(
            'Line 6: The content "ISSN 0001-3765" of <issn> does not follow the '
            "format accepted by Crossref in <issn> (NNNN-NNNN, NNNN-NNNX)",
            result["issn"]["message"],
        )

    def test_volume_issue_and_fpage_are_left_to_references(self):
        long = "x" * 40
        xmltree = article(refs=ref(f"<volume>{long}</volume><issue>{long}</issue><fpage>{long}</fpage>"))
        self.assertEqual([], problems(xmltree))

    def test_empty_values_are_ignored(self):
        xmltree = article(refs=ref("<edition> </edition><isbn/>"))
        self.assertEqual(
            ["full_title", "abbrev_title"],
            [item["sub_item"] for item in validate(xmltree)],
        )


class RulesTest(unittest.TestCase):
    def test_json_levels_override_defaults(self):
        xmltree = article(refs=ref("<edition>5. ed. rev. ampl</edition>"))
        [item] = problems(xmltree, crossref_reference_error_level="WARNING")
        self.assertEqual("WARNING", item["response"])

    def test_json_has_every_default_key(self):
        self.assertEqual(set(DEFAULT_RULES), set(RULES))

    def test_xml_validations_entry_point(self):
        xmltree = article(refs=ref("<edition>5. ed. rev. ampl</edition>"))
        items = [i for i in validate_crossref(xmltree, all_rules()) if i["response"] != "OK"]
        self.assertEqual(["edition_number"], [i["sub_item"] for i in items])

    def test_xml_validator_group(self):
        xmltree = article(refs=ref("<edition>5. ed. rev. ampl</edition>"))
        groups = {
            result["group"]: [i for i in result["items"] if i["response"] != "OK"]
            for result in validate_xml_content(xmltree, all_rules())
        }
        self.assertEqual(["edition_number"], [i["sub_item"] for i in groups["crossref"]])


if __name__ == "__main__":
    unittest.main()
