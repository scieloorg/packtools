import unittest

from lxml import etree

from packtools.sps.validation.article_contribs import (
    XMLContribsValidation,
    orcid_check_digit,
    orcid_format_problem,
    validate_contrib,
)
from tests.sps.validation.rules_for_tests import all_rules, rules as rules_for

RULES = rules_for("article_contribs")

CREDIT = "https://credit.niso.org/contributor-roles/conceptualization/"
ORCID = "0000-0002-1825-0097"


def contrib(
    name="<name><surname>Smith</surname><given-names>John</given-names></name>",
    contrib_type="author",
    orcid=ORCID,
    role=f'<role content-type="{CREDIT}">Conceptualization</role>',
    xref='<xref ref-type="aff" rid="aff1"/>',
    attrs="",
):
    type_attr = f' contrib-type="{contrib_type}"' if contrib_type else ""
    orcid_xml = (
        f'<contrib-id contrib-id-type="orcid">{orcid}</contrib-id>' if orcid else ""
    )
    return f"<contrib{type_attr}{attrs}>{orcid_xml}{name}{role}{xref}</contrib>"


def article(
    contribs=None,
    article_type="research-article",
    sub_articles="",
    groups=None,
    affs='<aff id="aff1"><institution>USP</institution></aff>',
):
    if groups is None:
        groups = "<contrib-group>" + "".join(contribs or [contrib()]) + "</contrib-group>"
    return (
        f'<article article-type="{article_type}" xml:lang="en">\n'
        "<front><article-meta>\n"
        f"{groups}\n"
        f"{affs}\n"
        "</article-meta></front>\n"
        f"{sub_articles}"
        "</article>"
    )


def validate(xml, rules=None):
    return list(XMLContribsValidation(etree.fromstring(xml), {**RULES, **(rules or {})}).validate())


def problems(results, title=None):
    return [
        r
        for r in results
        if r["response"] != "OK" and (title is None or r["title"] == title)
    ]


class ValidContribTest(unittest.TestCase):
    def test_valid_contrib(self):
        results = validate(article())
        self.assertEqual([], problems(results))
        self.assertEqual(
            [
                "@contrib-type",
                "contributor",
                "CRediT taxonomy URI",
                "ORCID format",
                "affiliation",
                "person contributor group type",
                "author",
            ],
            [r["title"] for r in results],
        )

    def test_result_location(self):
        result = validate(article())[0]
        self.assertEqual("/article/front/article-meta/contrib-group/contrib", result["xpath"])
        self.assertEqual(3, result["line"])
        self.assertEqual("article", result["parent"])


class ContribTypeTest(unittest.TestCase):
    def test_missing(self):
        result = problems(validate(article([contrib(contrib_type=None)])))
        self.assertEqual(["@contrib-type", "author"], [r["title"] for r in result])
        self.assertEqual(
            "Line 3: <contrib> does not have the attribute @contrib-type", result[0]["message"]
        )

    def test_invalid_value_gives_one_error(self):
        result = problems(validate(article([contrib(), contrib(contrib_type="editor")])))
        self.assertEqual(1, len(result))
        self.assertEqual(
            'Line 3: In <contrib contrib-type="editor">, the value "editor" of '
            "@contrib-type is not allowed",
            result[0]["message"],
        )
        self.assertEqual(
            'Replace "editor" with one of the allowed values: author, compiler',
            result[0]["advice"],
        )

    def test_compiler_is_allowed(self):
        self.assertEqual(
            [], problems(validate(article([contrib(), contrib(contrib_type="compiler")])))
        )

    def test_document_without_author(self):
        result = problems(validate(article([contrib(contrib_type="compiler")])))
        self.assertEqual(1, len(result))
        self.assertEqual("author", result[0]["title"])
        self.assertEqual("/article/front/article-meta/contrib-group", result[0]["xpath"])
        self.assertEqual(
            'Line 3: <contrib-group> has no <contrib contrib-type="author">',
            result[0]["message"],
        )

    def test_reviewer_report_does_not_require_author(self):
        xml = article(
            [contrib(contrib_type="compiler", role='<role specific-use="reviewer">Reviewer</role>')],
            article_type="reviewer-report",
        )
        self.assertEqual([], problems(validate(xml)))


class IdentificationTest(unittest.TestCase):
    def test_no_name_or_collab(self):
        result = problems(validate(article([contrib(name="", orcid=None)])))
        self.assertEqual(["contributor"], [r["title"] for r in result])
        self.assertEqual("/article/front/article-meta/contrib-group/contrib", result[0]["xpath"])
        self.assertEqual(
            'Line 3: <contrib contrib-type="author"> does not have the name of the person '
            "(<name>) or of the institution (<collab>)",
            result[0]["message"],
        )
        self.assertEqual(
            'Add the name of the person inside <contrib contrib-type="author">. Example: '
            "<name><surname>Smith</surname><given-names>John</given-names></name>. "
            "For an institution or group, use <collab>Name of the group</collab>",
            result[0]["advice"],
        )

    def test_collab(self):
        results = validate(article([contrib(), contrib(name="<collab>Group A</collab>", orcid=None)]))
        self.assertEqual([], problems(results))

    def test_reviewer_report_anonymous(self):
        xml = article(
            [contrib(name="<anonymous/>", orcid=None, xref="", role='<role specific-use="reviewer"/>')],
            article_type="reviewer-report",
        )
        self.assertEqual([], problems(validate(xml)))

    def test_reviewer_report_collab_is_not_enough(self):
        xml = article(
            [contrib(name="<collab>Group</collab>", role='<role specific-use="reviewer"/>')],
            article_type="reviewer-report",
        )
        result = problems(validate(xml))
        self.assertEqual(["contributor"], [r["title"] for r in result])
        self.assertIn("<anonymous/>", result[0]["message"])


class RoleTest(unittest.TestCase):
    def test_missing_role(self):
        result = problems(validate(article([contrib(role="")])))
        self.assertEqual(1, len(result))
        self.assertEqual("contributor role", result[0]["title"])
        self.assertEqual(
            'Line 3: <contrib contrib-type="author"> (John Smith) does not have <role>, '
            "which describes the contribution of the contributor",
            result[0]["message"],
        )
        self.assertEqual(
            f'Add <role> inside <contrib contrib-type="author">. Example: '
            f'<role content-type="{CREDIT}">Conceptualization</role>',
            result[0]["advice"],
        )

    def test_specific_use_required_in_reviewer_report(self):
        xml = article(
            [contrib(role="<role>Reviewer</role>")], article_type="reviewer-report"
        )
        result = problems(validate(xml))
        self.assertEqual(["contributor role type"], [r["title"] for r in result])
        self.assertEqual(
            "Line 3: <role> does not have the attribute @specific-use", result[0]["message"]
        )

    def test_specific_use_optional_elsewhere_but_valid(self):
        self.assertEqual([], problems(validate(article([contrib(role="<role>Author</role>")]))))
        result = problems(
            validate(article([contrib(role='<role specific-use="author">Author</role>')]))
        )
        self.assertEqual(["contributor role type"], [r["title"] for r in result])

    def test_credit_uri_variants_accepted(self):
        for uri in (
            "http://credit.niso.org/contributor-roles/conceptualization/",
            "https://credit.niso.org/contributor-roles/conceptualization",
        ):
            with self.subTest(uri=uri):
                role = f'<role content-type="{uri}">Conceituação</role>'
                self.assertEqual([], problems(validate(article([contrib(role=role)]))))

    def test_credit_uri_written_differently(self):
        role = '<role content-type="https://credit.niso.org/contributor-roles/Conceptualization/">C</role>'
        result = problems(validate(article([contrib(role=role)])))
        self.assertEqual(1, len(result))
        self.assertEqual("/article/front/article-meta/contrib-group/contrib/role", result[0]["xpath"])
        self.assertEqual(
            f'Replace "https://credit.niso.org/contributor-roles/Conceptualization/" with "{CREDIT}"',
            result[0]["advice"],
        )
        self.assertEqual(
            "/article/front/article-meta/contrib-group/contrib",
            result[0]["related"][0]["xpath"],
        )

    def test_credit_uri_unknown(self):
        role = '<role content-type="https://example.org/writer">Writer</role>'
        result = problems(validate(article([contrib(role=role)])))
        self.assertEqual(1, len(result))
        self.assertIn("is not a CRediT taxonomy URI", result[0]["message"])

    def test_credit_check_disabled_with_empty_taxonomy(self):
        role = '<role content-type="https://example.org/writer">Writer</role>'
        results = validate(article([contrib(role=role)]), {"credit_taxonomy_terms_and_urls": []})
        self.assertEqual([], problems(results))


class OrcidTest(unittest.TestCase):
    def orcid_problem(self, orcid):
        result = problems(validate(article([contrib(orcid=orcid)])))
        self.assertEqual(1, len(result))
        self.assertEqual("ORCID format", result[0]["title"])
        return result[0]

    def test_missing(self):
        result = self.orcid_problem(None)
        self.assertEqual("/article/front/article-meta/contrib-group/contrib", result["xpath"])
        self.assertEqual(
            'Line 3: <contrib contrib-type="author"> (John Smith) does not have ORCID',
            result["message"],
        )

    def test_missing_in_exempt_type(self):
        for article_type in ("correction", "retraction"):
            with self.subTest(article_type=article_type):
                xml = article([contrib(orcid=None)], article_type=article_type)
                self.assertEqual([], problems(validate(xml), "ORCID format"))

    def test_url(self):
        result = self.orcid_problem(f"https://orcid.org/{ORCID}")
        self.assertEqual(
            "/article/front/article-meta/contrib-group/contrib/contrib-id", result["xpath"]
        )
        self.assertEqual(
            f'Line 3: <contrib contrib-type="author"> (John Smith) has the ORCID '
            f'"https://orcid.org/{ORCID}" written as a link',
            result["message"],
        )

    def test_blocks(self):
        self.assertIn("0000-0000-0000-0000", self.orcid_problem("0000-0002-1825")["message"])

    def test_chars(self):
        self.assertIn("characters other than digits", self.orcid_problem("0000-000A-1825-0097")["message"])

    def test_check_digit(self):
        self.assertIn("check digit", self.orcid_problem("0000-0002-1825-0098")["message"])

    def test_lowercase_x(self):
        result = self.orcid_problem("0000-0002-1694-233x")
        self.assertEqual('Replace the lowercase x with uppercase X: "0000-0002-1694-233X"', result["advice"])

    def test_check_digit_function(self):
        self.assertEqual("7", orcid_check_digit("000000021825009"))
        self.assertIsNone(orcid_format_problem("0000-0002-1694-233X"))

    def test_registered(self):
        calls = []

        def is_registered(orcid, name):
            calls.append((orcid, name))
            return {"status": "not registered"}

        result = problems(
            validate(
                article(),
                {"is_orcid_registered": is_registered},
            ),
            "Registered ORCID",
        )
        self.assertEqual([(ORCID, "John Smith")], calls)
        self.assertEqual(1, len(result))
        self.assertEqual(RULES["orcid_is_registered_error_level"], result[0]["response"])
        self.assertEqual("not registered", result[0]["got_value"])

    def test_unique_orcid_for_different_people(self):
        xml = article(
            [
                contrib(),
                contrib(name="<name><surname>Silva</surname><given-names>Ana</given-names></name>"),
            ]
        )
        result = problems(validate(xml))
        self.assertEqual(["Unique ORCID", "Unique ORCID"], [r["title"] for r in result])
        self.assertEqual(
            f'Line 3: The ORCID "{ORCID}" of <contrib contrib-type="author"> (John Smith) '
            "is also assigned to Ana Silva (line 3)",
            result[0]["message"],
        )
        self.assertEqual(2, len(result[0]["related"]))

    def test_same_person_in_translation_is_not_repeated_orcid(self):
        sub = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt">'
            '<front-stub><contrib-group>'
            + contrib(xref='<xref ref-type="aff" rid="aff2"/>', attrs="")
            + '</contrib-group><aff id="aff2"><institution>USP</institution></aff>'
            "</front-stub></sub-article>"
        )
        self.assertEqual([], problems(validate(article(sub_articles=sub))))


class AffiliationTest(unittest.TestCase):
    def test_missing(self):
        result = problems(validate(article([contrib(xref="")])))
        self.assertEqual(1, len(result))
        self.assertEqual("affiliation", result[0]["title"])
        self.assertEqual(
            'Line 3: <contrib contrib-type="author"> (John Smith) does not have affiliation',
            result[0]["message"],
        )
        self.assertEqual(
            'Add <xref ref-type="aff" rid="aff1"/> inside <contrib contrib-type="author">, '
            'where "aff1" is the id of the <aff> of this contributor',
            result[0]["advice"],
        )

    def test_rid_without_aff(self):
        result = problems(validate(article([contrib(xref='<xref ref-type="aff" rid="aff9"/>')])))
        self.assertEqual(1, len(result))
        self.assertEqual("/article/front/article-meta/contrib-group/contrib/xref", result[0]["xpath"])
        self.assertEqual(
            'Line 3: <xref ref-type="aff" rid="aff9"> of <contrib contrib-type="author"> '
            '(John Smith) refers to the affiliation "aff9", but there is no <aff id="aff9"> '
            "in this document",
            result[0]["message"],
        )
        self.assertEqual(
            ["/article/front/article-meta/contrib-group/contrib"],
            [r["xpath"] for r in result[0]["related"]],
        )

    def test_related_aff(self):
        result = [r for r in validate(article()) if r["title"] == "affiliation"][0]
        self.assertEqual(
            "/article/front/article-meta/aff", result["related"][1]["xpath"]
        )

    def test_aff_inside_contrib(self):
        aff = '<aff id="a1"><institution>USP</institution></aff>'
        self.assertEqual([], problems(validate(article([contrib(xref=aff)], affs=""))))

    def test_aff_of_other_sub_article_is_not_used(self):
        sub = (
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
            "<front-stub><contrib-group>"
            + contrib(xref='<xref ref-type="aff" rid="aff2"/>', role='<role specific-use="reviewer"/>')
            + "</contrib-group></front-stub></sub-article>"
            '<sub-article article-type="reviewer-report" id="s2" xml:lang="en">'
            '<front-stub><aff id="aff2"><institution>USP</institution></aff></front-stub>'
            "</sub-article>"
        )
        result = problems(validate(article(sub_articles=sub)))
        self.assertEqual(["affiliation"], [r["title"] for r in result])
        self.assertEqual("sub-article", result[0]["parent"])
        self.assertEqual("s1", result[0]["parent_id"])

    def test_sub_article_can_use_aff_of_article(self):
        sub = (
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
            "<front-stub><contrib-group>"
            + contrib(role='<role specific-use="reviewer"/>')
            + "</contrib-group></front-stub></sub-article>"
        )
        self.assertEqual([], problems(validate(article(sub_articles=sub))))


class CollabListTest(unittest.TestCase):
    MEMBER = contrib(name="<name><surname>Silva</surname><given-names>Ana</given-names></name>", orcid="0000-0002-1694-233X")
    COLLAB = contrib(name="<collab>Group A</collab>", orcid=None)

    def test_valid_collab_list(self):
        groups = (
            f"<contrib-group>{self.COLLAB}</contrib-group>"
            f'<contrib-group content-type="collab-list">{self.MEMBER}</contrib-group>'
        )
        results = validate(article(groups=groups))
        self.assertEqual([], problems(results))

    def test_missing_collab_list(self):
        groups = (
            f"<contrib-group>{self.COLLAB}</contrib-group>"
            f"<contrib-group>{self.MEMBER}</contrib-group>"
        )
        result = problems(validate(article(groups=groups)))
        self.assertEqual(["person contributor group type"], [r["title"] for r in result])
        self.assertEqual("/article/front/article-meta/contrib-group[2]", result[0]["xpath"])
        self.assertEqual(
            "Line 3: <contrib-group> lists people, and the document has <collab>, but the "
            "group is not identified as the list of members of <collab>",
            result[0]["message"],
        )
        self.assertNotIn("Remove", result[0]["advice"])

    def test_content_type_in_collab_group(self):
        groups = f'<contrib-group content-type="x">{self.COLLAB}</contrib-group>'
        result = problems(validate(article(groups=groups)))
        self.assertEqual(['Remove content-type="x" from <contrib-group content-type="x">'], [r["advice"] for r in result])

    def test_collab_list_without_collab(self):
        groups = f'<contrib-group content-type="collab-list">{self.MEMBER}</contrib-group>'
        result = problems(validate(article(groups=groups)))
        self.assertEqual(["person contributor group type"], [r["title"] for r in result])
        self.assertIn("the document has no <collab>", result[0]["message"])

    def test_member_requirements_reported_once(self):
        member = contrib(name="", orcid=None, xref="")
        groups = (
            f"<contrib-group>{self.COLLAB}</contrib-group>"
            f'<contrib-group content-type="collab-list">{member}</contrib-group>'
        )
        result = problems(validate(article(groups=groups), {"collab_member_name_error_level": "WARNING"}))
        self.assertEqual(
            ["collab member name", "collab member affiliation"],
            [r["title"] for r in result],
        )
        self.assertEqual("WARNING", result[0]["response"])
        self.assertEqual(
            'Line 3: <contrib contrib-type="author"> is a member of the group listed in '
            '<contrib-group content-type="collab-list"> and does not have <name>',
            result[0]["message"],
        )

    def test_member_without_orcid(self):
        member = contrib(name="<name><surname>Silva</surname></name>", orcid=None)
        groups = (
            f"<contrib-group>{self.COLLAB}</contrib-group>"
            f'<contrib-group content-type="collab-list">{member}</contrib-group>'
        )
        result = problems(validate(article(groups=groups), {"collab_member_orcid_error_level": "WARNING"}))
        self.assertEqual(["ORCID format"], [r["title"] for r in result])
        self.assertEqual("WARNING", result[0]["response"])
        self.assertIn("is a member of the group", result[0]["message"])


class CreditConsistencyTest(unittest.TestCase):
    def test_mixed_roles_in_contrib(self):
        role = f'<role content-type="{CREDIT}">Conceptualization</role><role>Writer</role>'
        result = problems(validate(article([contrib(role=role)])))
        self.assertEqual(["CRediT taxonomy consistency - mixed roles"], [r["title"] for r in result])
        self.assertEqual("/article/front/article-meta/contrib-group/contrib/role[2]", result[0]["xpath"])

    def test_some_contribs_without_credit(self):
        other = contrib(
            name="<name><surname>Silva</surname></name>",
            orcid="0000-0002-1694-233X",
            role="<role>Writer</role>",
        )
        result = problems(validate(article([contrib(), other])))
        self.assertEqual(["CRediT taxonomy consistency - document level"], [r["title"] for r in result])
        self.assertEqual(
            "/article/front/article-meta/contrib-group/contrib[2]", result[0]["xpath"]
        )
        self.assertEqual(
            "/article/front/article-meta/contrib-group/contrib[1]",
            result[0]["related"][0]["xpath"],
        )

    def test_reviewer_report_is_a_separate_document(self):
        sub = (
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
            "<front-stub><contrib-group>"
            + contrib(name="<anonymous/>", orcid=None, xref="", role='<role specific-use="reviewer">Reviewer</role>')
            + contrib(
                name="<name><surname>Silva</surname></name>",
                orcid="0000-0002-1694-233X",
                role='<role specific-use="editor">Editor</role>',
            )
            + "</contrib-group></front-stub></sub-article>"
        )
        self.assertEqual([], problems(validate(article(sub_articles=sub))))



SAUSOC = """<article article-type="research-article" xml:lang="pt">
<front><article-meta>
<contrib-group>
<contrib contrib-type="author">
<contrib-id contrib-id-type="orcid">0000-0003-3343-414X</contrib-id>
<name><surname>Silva</surname><given-names>Ana</given-names></name>
<role>contribui com a conceituação</role>
<xref ref-type="aff" rid="aff1"/>
</contrib>
</contrib-group>
<aff id="aff1"><institution>USP</institution></aff>
</article-meta></front>
<sub-article article-type="translation" id="s1" xml:lang="en">
<front-stub>
<contrib-group>
<contrib contrib-type="author">
<contrib-id contrib-id-type="orcid">0000-0003-3343-414X</contrib-id>
<name><surname>Silva</surname><given-names>Ana</given-names></name>
<role content-type="https://credit.niso.org/contributor-roles/conceptualization/">contributed to the conceptualization</role>
<xref ref-type="aff" rid="aff1"/>
</contrib>
</contrib-group>
</front-stub>
</sub-article>
</article>"""


def credit_role(slug, text="Role"):
    return f'<role content-type="https://credit.niso.org/contributor-roles/{slug}/">{text}</role>'


def translation(contribs, id="s1", lang="pt"):
    return (
        f'<sub-article article-type="translation" id="{id}" xml:lang="{lang}">\n'
        f"<front-stub><contrib-group>{''.join(contribs)}</contrib-group></front-stub>\n"
        "</sub-article>\n"
    )


class TranslationCreditConsistencyTest(unittest.TestCase):
    TITLE = "CRediT taxonomy consistency - translation"

    def test_only_translation_uses_credit(self):
        # revisão do #1596: 0104-1290-sausoc-35-01-e250472.xml (e
        # 1982-5765-aval-31-e026011.xml): o original não usa CRediT e a
        # tradução usa
        results = validate(SAUSOC)
        result = problems(results, self.TITLE)
        self.assertEqual(1, len(result))
        result = result[0]
        self.assertEqual(RULES["credit_consistency_error_level"], result["response"])
        self.assertEqual(7, result["line"])
        self.assertEqual("/article/front/article-meta/contrib-group/contrib/role", result["xpath"])
        self.assertEqual("article", result["parent"])
        self.assertEqual(
            "Line 7: The contributors of the original (pt) do not use the CRediT taxonomy "
            "in <role>, but those of the translation (en) use it (line 19)",
            result["message"],
        )
        self.assertEqual(
            "Use the CRediT taxonomy in the original (pt) as in the translation (en): add to "
            "each <role> of the original the @content-type with the URI of the corresponding "
            "CRediT term. Example: "
            '<role content-type="https://credit.niso.org/contributor-roles/conceptualization/">'
            "Conceptualization</role>",
            result["advice"],
        )
        self.assertEqual(
            ["/article/sub-article/front-stub/contrib-group/contrib/role"],
            [r["xpath"] for r in result["related"]],
        )
        # cada versão, sozinha, é consistente
        self.assertEqual(
            [], problems(results, "CRediT taxonomy consistency - document level")
        )

    def test_only_original_uses_credit(self):
        sub = translation([contrib(role="<role>Conceituação</role>")])
        result = problems(validate(article(sub_articles=sub)), self.TITLE)
        self.assertEqual(1, len(result))
        self.assertEqual("s1", result[0]["parent_id"])
        self.assertEqual("/article/sub-article/front-stub/contrib-group/contrib/role", result[0]["xpath"])
        self.assertEqual(
            "Line 7: The contributors of the translation (pt) do not use the CRediT taxonomy "
            "in <role>, but those of the original (en) use it (line 3)",
            result[0]["message"],
        )

    def test_both_use_credit(self):
        results = validate(article(sub_articles=translation([contrib()])))
        consistency = [r for r in results if r["title"] == self.TITLE]
        self.assertEqual(["OK"], [r["response"] for r in consistency])

    def test_translation_without_roles_is_not_compared(self):
        sub = translation([contrib(role="")])
        results = validate(article(sub_articles=sub))
        self.assertEqual([], [r for r in results if r["title"] == self.TITLE])

    def test_reviewer_report_is_not_compared_with_article(self):
        report = (
            '<sub-article article-type="reviewer-report" id="s2" xml:lang="en">'
            "<front-stub><contrib-group>"
            + contrib(
                name="<name><surname>Silva</surname></name>",
                orcid="0000-0002-1694-233X",
                role='<role specific-use="reviewer">Reviewer</role>',
            )
            + "</contrib-group></front-stub>"
            + translation(
                [
                    contrib(
                        name="<name><surname>Silva</surname></name>",
                        orcid="0000-0002-1694-233X",
                        role='<role specific-use="reviewer">Parecerista</role>',
                    )
                ],
                id="s3",
            )
            + "</sub-article>"
        )
        results = validate(article(sub_articles=translation([contrib()]) + report))
        # o artigo é comparado com a sua tradução (s1) e o parecer, com a
        # tradução dele (s3); o parecer sem CRediT não é comparado com o artigo
        consistency = [r for r in results if r["title"] == self.TITLE]
        self.assertEqual(
            [("OK", "s1"), ("OK", "s3")],
            [(r["response"], r["parent_id"]) for r in consistency],
        )


class TranslationCreditRolesTest(unittest.TestCase):
    TITLE = "CRediT roles - translation"

    def test_same_terms(self):
        roles = credit_role("conceptualization") + credit_role("methodology")
        # mesma URI com http e sem a barra final
        other = (
            '<role content-type="http://credit.niso.org/contributor-roles/methodology">Metodologia</role>'
            + credit_role("conceptualization")
        )
        results = validate(
            article([contrib(role=roles)], sub_articles=translation([contrib(role=other)]))
        )
        self.assertEqual(["OK"], [r["response"] for r in results if r["title"] == self.TITLE])

    def test_different_terms(self):
        original = contrib(role=credit_role("conceptualization") + credit_role("methodology"))
        translated = contrib(
            role=credit_role("conceptualization") + credit_role("writing-review-editing")
        )
        result = problems(
            validate(article([original], sub_articles=translation([translated]))), self.TITLE
        )
        self.assertEqual(1, len(result))
        result = result[0]
        self.assertEqual(RULES["credit_consistency_error_level"], result["response"])
        self.assertEqual("s1", result["parent_id"])
        self.assertEqual("/article/sub-article/front-stub/contrib-group/contrib", result["xpath"])
        self.assertEqual(7, result["line"])
        self.assertEqual(
            'Line 7: <contrib contrib-type="author"> (John Smith) has different CRediT terms in '
            "the original (en, line 3) and in the translation (pt). Only in the original: "
            "Methodology. Only in the translation: Writing – review & editing",
            result["message"],
        )
        self.assertEqual(
            'Check the roles of <contrib contrib-type="author"> (John Smith) and use the same '
            "CRediT terms (@content-type of <role>) in the original and in the translation",
            result["advice"],
        )
        self.assertEqual(
            ["/article/front/article-meta/contrib-group/contrib"],
            [r["xpath"] for r in result["related"]],
        )

    def test_different_people_are_not_compared(self):
        original = contrib(role=credit_role("methodology"))
        other = contrib(
            name="<name><surname>Silva</surname><given-names>Ana</given-names></name>",
            orcid="0000-0002-1694-233X",
            role=credit_role("software"),
        )
        results = validate(article([original], sub_articles=translation([other])))
        self.assertEqual([], [r for r in results if r["title"] == self.TITLE])

    def test_same_name_without_orcid(self):
        original = contrib(orcid=None, role=credit_role("methodology"))
        translated = contrib(orcid=None, role=credit_role("software"))
        result = problems(
            validate(article([original], sub_articles=translation([translated]))), self.TITLE
        )
        self.assertEqual([RULES["credit_consistency_error_level"]], [r["response"] for r in result])

class SubArticleIdTest(unittest.TestCase):
    def test_repeated_id(self):
        sub = (
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
            "<front-stub><contrib-group>"
            + contrib(attrs=' id="c1"', role='<role specific-use="reviewer"/>')
            + "</contrib-group></front-stub></sub-article>"
        )
        xml = article([contrib(attrs=' id="c1"')], sub_articles=sub)
        result = problems(validate(xml))
        self.assertEqual(["contrib @id uniqueness in sub-article"], [r["title"] for r in result])
        self.assertEqual("s1", result[0]["parent_id"])
        self.assertEqual(
            "/article/front/article-meta/contrib-group/contrib",
            result[0]["related"][0]["xpath"],
        )
        self.assertEqual(6, result[0]["line"])
        self.assertEqual(
            'Line 6: The @id of <contrib contrib-type="author" id="c1"> in '
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="en"> repeats '
            "a value already used in the main article (line 3): c1",
            result[0]["message"],
        )
        self.assertEqual(
            'Each @id must be unique in the XML. Use another value, for example "c1-s1"',
            result[0]["advice"],
        )

    def test_repeated_rid_of_collab_in_translation(self):
        """#1515: a orientação de @rid também fala de <contrib>, sem a frase da unicidade."""
        collab = '<collab>Grupo de Pesquisa</collab>'
        sub = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt">'
            "<front-stub><contrib-group>"
            + contrib(name=collab, orcid=None, attrs=' rid="collab"')
            + "</contrib-group></front-stub></sub-article>"
        )
        xml = article(
            [contrib(name=collab, orcid=None, attrs=' rid="collab"')], sub_articles=sub
        )
        result = problems(validate(xml), "contrib @rid uniqueness in sub-article")
        self.assertEqual(1, len(result))
        self.assertEqual(RULES["subarticle_collab_id_error_level"], result[0]["response"])
        self.assertEqual(6, result[0]["line"])
        self.assertEqual(
            'Line 6: The @rid of <contrib contrib-type="author" rid="collab"> in '
            '<sub-article article-type="translation" id="s1" xml:lang="pt"> repeats '
            "a value already used in the main article (line 3): collab",
            result[0]["message"],
        )
        self.assertEqual(
            'Use another value, for example "collab-s1"',
            result[0]["advice"],
        )

    def test_repeated_id_and_rid_of_same_contrib(self):
        sub = (
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="en">'
            "<front-stub><contrib-group>"
            + contrib(attrs=' id="c1" rid="x1"', role='<role specific-use="reviewer"/>')
            + "</contrib-group></front-stub></sub-article>"
        )
        xml = article([contrib(attrs=' id="c1" rid="x1"')], sub_articles=sub)
        result = [r for r in problems(validate(xml)) if "uniqueness in sub-article" in r["title"]]
        self.assertEqual(
            [
                'Each @id must be unique in the XML. Use another value, for example "c1-s1"',
                'Use another value, for example "x1-s1"',
            ],
            [r["advice"] for r in result],
        )


class SubArticleTest(unittest.TestCase):
    def test_nested_sub_article_counted_once(self):
        nested = (
            '<sub-article article-type="reviewer-report" id="s2" xml:lang="en">'
            "<front-stub><contrib-group>"
            + contrib(role="<role>Reviewer</role>", orcid="0000-0002-1694-233X")
            + "</contrib-group></front-stub></sub-article>"
        )
        sub = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt">'
            f"<front-stub/>{nested}</sub-article>"
        )
        xml = article(sub_articles=sub)
        results = validate(xml)
        result = problems(results)
        self.assertEqual(["contributor role type"], [r["title"] for r in result])
        self.assertEqual("s2", result[0]["parent_id"])
        self.assertEqual(
            1, len([r for r in results if r["title"] == "@contrib-type" and r["parent_id"] == "s2"])
        )

    def test_translation_inherits_orcid_exemption(self):
        sub = (
            '<sub-article article-type="translation" id="s1" xml:lang="pt">'
            "<front-stub><contrib-group>"
            + contrib(orcid=None)
            + "</contrib-group></front-stub></sub-article>"
        )
        xml = article([contrib(orcid=None)], article_type="correction", sub_articles=sub)
        self.assertEqual([], problems(validate(xml), "ORCID format"))


class ValidateContribTest(unittest.TestCase):
    def test_rules_not_modified(self):
        rules = {"contrib_type_list": ["author"]}
        node = etree.fromstring(article()).find(".//contrib")
        list(validate_contrib(node, rules))
        self.assertEqual({"contrib_type_list": ["author"]}, rules)


class XMLValidationsTest(unittest.TestCase):
    def test_validate_article_contribs_with_default_rules(self):
        from packtools.sps.validation.xml_validations import validate_article_contribs

        params = all_rules()
        before = dict(params["article_contribs_rules"])
        results = list(validate_article_contribs(etree.fromstring(article()), params))
        self.assertEqual([], problems(results))
        self.assertEqual(before, params["article_contribs_rules"])


if __name__ == "__main__":
    unittest.main()
