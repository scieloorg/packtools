from unittest import TestCase
from unittest.mock import MagicMock, Mock, patch

from lxml import etree

from packtools.sps.models.article_contribs import XMLContribs
from packtools.sps.validation.xml_validator_rules import get_default_rules
from packtools.sps.validation.article_contribs import (
    CollabGroupValidation,
    CollabListValidation,
    ContribRoleValidation,
    ContribValidation,
    DocumentCreditConsistencyValidation,
    SubArticleCollabIDValidation,
    TextContribsValidation,
    XMLContribsValidation,
)

import unittest
from unittest.mock import Mock, patch
from lxml import etree


class TestContribValidation(unittest.TestCase):
    def setUp(self):
        self.sample_xml = """<?xml version="1.0" encoding="utf-8"?>
        <article article-type="research-article">
            <front>
                <article-meta>
                    <contrib-group>
                        <contrib contrib-type="author">
                            <name>
                                <surname>Smith</surname>
                                <given-names>John</given-names>
                            </name>
                            <role content-type="https://credit.niso.org/contributor-roles/writing-original-draft/">
                                Writing – original draft
                            </role>
                            <xref ref-type="aff" rid="aff1"/>
                            <contrib-id contrib-id-type="orcid">0000-0002-1825-0097</contrib-id>
                        </contrib>
                        <contrib contrib-type="author">
                            <collab>Research Group A</collab>
                        </contrib>
                        <aff id="aff1">
                            <institution>University Example</institution>
                        </aff>
                    </contrib-group>
                </article-meta>
            </front>
        </article>
        """
        self.xmltree = etree.fromstring(self.sample_xml.encode('utf-8'))
        self.contrib_data = {
            "contrib_full_name": "Smith, John",
            "contrib_name": {"surname": "Smith", "given-names": "John"},
            "contrib_type": "author",
            "contrib_ids": {"orcid": "0000-0002-1825-0097"},
            "contrib_role": [{
                "content-type": "https://credit.niso.org/contributor-roles/writing-original-draft/",
                "text": "Writing – original draft"
            }],
            "affs": [{"id": "aff1"}]
        }
        self.validator = ContribValidation(self.contrib_data, {})

    def test_validate_contrib_type_success(self):
        """Test validate_contrib_type with valid contrib-type"""
        results = list(self.validator.validate_contrib_type())
        errors = [r for r in results if r['response'] != 'OK']
        self.assertEqual(len(errors), 0)

    def test_validate_contrib_type_missing(self):
        """Test validate_contrib_type with missing contrib-type"""
        contrib_data = self.contrib_data.copy()
        del contrib_data["contrib_type"]
        validator = ContribValidation(contrib_data, {})

        results = list(validator.validate_contrib_type())
        errors = [r for r in results if r['response'] != 'OK']

        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]['title'], '@contrib-type attribute')

    def test_validate_contrib_type_invalid(self):
        """Test validate_contrib_type with invalid contrib-type"""
        contrib_data = self.contrib_data.copy()
        contrib_data["contrib_type"] = "invalid"
        validator = ContribValidation(contrib_data, {})

        results = list(validator.validate_contrib_type())
        errors = [r for r in results if r['response'] != 'OK']

        # Deve retornar 2 erros: valor inválido + não é "author" (mandatório)
        self.assertEqual(len(errors), 2)
        self.assertEqual(errors[0]['title'], '@contrib-type value')
        self.assertEqual(errors[1]['title'], '@contrib-type mandatory value')

    def test_validate_role_success(self):
        """Test validate_role with valid contributor role"""
        results = list(self.validator.validate_role())
        errors = [r for r in results if r['response'] != 'OK']
        self.assertEqual(len(errors), 0)

    def test_validate_role_missing(self):
        """Test validate_role with missing role"""
        contrib_data = self.contrib_data.copy()
        del contrib_data["contrib_role"]
        validator = ContribValidation(contrib_data, {
            "parent": "article",
            "parent_article_type": "research-article"
        })
        
        results = list(validator.validate_role())
        errors = [r for r in results if r['response'] != 'OK']
        
        self.assertEqual(len(errors), 1)
        responses = [error['response'] for error in errors]
        advices = [error['advice'] for error in errors]
        
        expected_responses = ['ERROR']
        expected_advices = ['Smith, John : Mark the contrib role. Consult SPS documentation for detailed instructions']
        
        self.assertEqual(responses, expected_responses)
        self.assertEqual(advices, expected_advices)

    def test_validate_orcid_format_success(self):
        """Test validate_orcid_format with valid ORCID"""
        results = list(self.validator.validate_orcid_format())
        errors = [r for r in results if r['response'] != 'OK']
        self.assertEqual(len(errors), 0)

    def test_validate_orcid_format_invalid(self):
        """Test validate_orcid_format with invalid ORCID"""
        contrib_data = self.contrib_data.copy()
        contrib_data["contrib_ids"] = {"orcid": "invalid-orcid"}
        validator = ContribValidation(contrib_data, {})
        
        results = list(validator.validate_orcid_format())
        errors = [r for r in results if r['response'] != 'OK']
        
        self.assertEqual(len(errors), 1)
        responses = [error['response'] for error in errors]
        advices = [error['advice'] for error in errors]
        
        expected_responses = ['ERROR']
        expected_advices = ['Fix ORCID format <contrib-id contrib-id-type="orcid">invalid-orcid</contrib-id>']
        
        self.assertEqual(responses, expected_responses)
        self.assertEqual(advices, expected_advices)

    def test_validate_orcid_format_url_detected(self):
        """Test validate_orcid_format with URL instead of identifier"""
        contrib_data = self.contrib_data.copy()
        contrib_data["contrib_ids"] = {"orcid": "https://orcid.org/0000-0002-1825-0097"}
        validator = ContribValidation(contrib_data, {})

        results = list(validator.validate_orcid_format())
        errors = [r for r in results if r['response'] != 'OK']

        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]['title'], 'ORCID format - URL detected')
        self.assertIn('Do not use URLs', errors[0]['advice'])

    def _orcid_format_results(self, orcid):
        contrib_data = self.contrib_data.copy()
        contrib_data["contrib_ids"] = {"orcid": orcid}
        validator = ContribValidation(contrib_data, {})
        return list(validator.validate_orcid_format())

    def test_validate_orcid_format_valid_with_uppercase_x(self):
        results = self._orcid_format_results("0000-0002-1694-233X")
        self.assertEqual(["OK"], [r["response"] for r in results])

    def test_validate_orcid_format_letter_in_numeric_position(self):
        results = self._orcid_format_results("000A-0002-1694-233X")
        self.assertEqual(["ERROR"], [r["response"] for r in results])
        self.assertEqual(
            "Smith, John: Fix ORCID 000A-0002-1694-233X: use only digits, "
            "except the last character, which can be a digit or uppercase X",
            results[0]["adv_text"].format(**results[0]["adv_params"]),
        )

    def test_validate_orcid_format_lowercase_x(self):
        results = self._orcid_format_results("0000-0002-1694-233x")
        self.assertEqual(["ERROR"], [r["response"] for r in results])
        self.assertEqual(
            "Smith, John: Replace the lowercase x with uppercase X in "
            "ORCID 0000-0002-1694-233x",
            results[0]["adv_text"].format(**results[0]["adv_params"]),
        )

    def test_validate_orcid_format_invalid_check_digit(self):
        results = self._orcid_format_results("0000-0003-3923-1698")
        self.assertEqual(["ERROR"], [r["response"] for r in results])
        self.assertEqual(
            "Smith, John: ORCID 0000-0003-3923-1698 has an invalid check "
            "digit. Confirm the correct ORCID with the author",
            results[0]["adv_text"].format(**results[0]["adv_params"]),
        )
        self.assertEqual(
            "ORCID 0000-0003-3923-1698 is invalid; the check digit does not match",
            results[0]["msg_text"].format(**results[0]["msg_params"]),
        )

    def test_validate_orcid_format_lowercase_x_with_invalid_check_digit(self):
        results = self._orcid_format_results("0000-0002-1694-234x")
        self.assertIn("invalid check digit", results[0]["advice"])

    def test_validate_orcid_format_en_dash_separator(self):
        results = self._orcid_format_results("0000–0002-1694-233X")
        self.assertEqual(["ERROR"], [r["response"] for r in results])
        self.assertIn("Fix ORCID format", results[0]["advice"])

    def _missing_orcid_results(self, article_type, orcid=None):
        contrib_data = self.contrib_data.copy()
        contrib_data["contrib_ids"] = {"orcid": orcid} if orcid else {}
        contrib_data["parent_article_type"] = article_type
        validator = ContribValidation(contrib_data, {})
        return [r["response"] for r in validator.validate_orcid_format()]

    def test_validate_orcid_format_missing_orcid_in_exempt_article_types(self):
        for article_type in (
            "addendum",
            "correction",
            "expression-of-concern",
            "partial-retraction",
            "retraction",
        ):
            with self.subTest(article_type=article_type):
                self.assertEqual([], self._missing_orcid_results(article_type))

    def test_validate_orcid_format_missing_orcid_in_reviewer_report(self):
        self.assertEqual(["ERROR"], self._missing_orcid_results("reviewer-report"))

    def test_validate_orcid_format_invalid_orcid_in_exempt_article_type(self):
        self.assertEqual(
            ["ERROR"], self._missing_orcid_results("correction", "invalid-orcid")
        )

    def test_validate_orcid_format_exempt_article_types_from_rules(self):
        rules = get_default_rules()["article_contribs_rules"]
        xmltree = etree.fromstring(
            '<article article-type="correction" xml:lang="pt"><front><article-meta>'
            '<contrib-group><contrib contrib-type="author">'
            "<name><surname>Smith</surname><given-names>John</given-names></name>"
            "</contrib></contrib-group></article-meta></front>"
            '<sub-article article-type="translation" id="s2" xml:lang="en">'
            '<front-stub><contrib-group><contrib contrib-type="author">'
            "<name><surname>Smith</surname><given-names>John</given-names></name>"
            "</contrib></contrib-group></front-stub></sub-article>"
            '<sub-article article-type="reviewer-report" id="s1" xml:lang="pt">'
            '<front-stub><contrib-group><contrib contrib-type="author">'
            "<name><surname>Silva</surname><given-names>Ana</given-names></name>"
            "</contrib></contrib-group></front-stub></sub-article></article>"
        )
        results = {
            (r["parent_article_type"], r["response"])
            for r in XMLContribsValidation(xmltree, rules).validate()
            if r["title"] == "ORCID format"
        }
        self.assertEqual({("reviewer-report", "CRITICAL")}, results)

    def test_validate_orcid_format_uses_configured_error_level(self):
        contrib_data = self.contrib_data.copy()
        contrib_data["contrib_ids"] = {"orcid": "0000-0003-3923-1698"}
        validator = ContribValidation(
            contrib_data, {"orcid_format_error_level": "CRITICAL"}
        )
        results = list(validator.validate_orcid_format())
        self.assertEqual(["CRITICAL"], [r["response"] for r in results])

    def test_validate_orcid_is_registered_without_checker(self):
        results = list(self.validator.validate_orcid_is_registered())
        self.assertEqual([], results)

    def test_validate_orcid_is_registered_success(self):
        """Test validate_orcid_is_registered with registered ORCID"""
        mock_orcid_validator = Mock(return_value={"status": "registered"})
        self.validator.data["is_orcid_registered"] = mock_orcid_validator
        
        results = list(self.validator.validate_orcid_is_registered())
        errors = [r for r in results if r['response'] != 'OK']
        self.assertEqual(len(errors), 0)

    def test_validate_orcid_is_registered_not_found(self):
        """Test validate_orcid_is_registered with unregistered ORCID"""
        mock_orcid_validator = Mock(return_value={"status": "not_found"})
        self.validator.data["is_orcid_registered"] = mock_orcid_validator
        
        results = list(self.validator.validate_orcid_is_registered())
        errors = [r for r in results if r['response'] != 'OK']
        
        self.assertEqual(len(errors), 1)
        responses = [error['response'] for error in errors]
        advices = [error['advice'] for error in errors]
        
        expected_responses = ['ERROR']
        expected_advices = ['Smith, John : Unable to automatically check the 0000-0002-1825-0097. Check it manually']
        
        self.assertEqual(responses, expected_responses)
        self.assertEqual(advices, expected_advices)
        self.assertEqual("Smith, John", errors[0]["adv_params"]["info"])
        self.assertEqual(
            "Smith, John: Unable to automatically check the "
            "0000-0002-1825-0097. Check it manually",
            errors[0]["adv_text"].format(**errors[0]["adv_params"]),
        )

    def test_validate_affiliations_success(self):
        """Test validate_affiliations with valid affiliation"""
        results = list(self.validator.validate_affiliations())
        errors = [r for r in results if r['response'] != 'OK']
        self.assertEqual(len(errors), 0)

    def test_validate_affiliations_missing(self):
        """Test validate_affiliations with missing affiliation"""
        contrib_data = self.contrib_data.copy()
        contrib_data["affs"] = []
        validator = ContribValidation(contrib_data, {})

        results = list(validator.validate_affiliations())
        errors = [r for r in results if r['response'] != 'OK']

        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]['title'], 'affiliation')


class TestContribRoleValidation(unittest.TestCase):
    def setUp(self):
        self.contrib_data = {
            "contrib_full_name": "Smith, John",
            "contrib_type": "author"
        }
        self.role_data = {
            "content-type": "https://credit.niso.org/contributor-roles/writing-original-draft/",
            "text": "Writing – original draft"
        }
        self.validator = ContribRoleValidation(self.contrib_data, self.role_data, {})

    def test_validate_credit_success(self):
        """Test validate_credit with valid CRediT taxonomy"""
        results = list(self.validator.validate_credit())
        errors = [r for r in results if r['response'] != 'OK']
        self.assertEqual(len(errors), 0)

    def test_validate_credit_invalid_uri(self):
        """Test validate_credit with invalid URI"""
        role_data = self.role_data.copy()
        role_data["content-type"] = "invalid-uri"
        validator = ContribRoleValidation(self.contrib_data, role_data, {})

        results = list(validator.validate_credit())

        self.assertEqual(1, len(results))
        self.assertEqual("CRediT taxonomy URI", results[0]["title"])
        self.assertEqual("ERROR", results[0]["response"])
        self.assertEqual(
            'Smith, John: check if <role content-type="invalid-uri">'
            "Writing – original draft</role> has corresponding CRediT URI",
            results[0]["adv_text"].format(**results[0]["adv_params"]),
        )

    def test_validate_credit_translated_text(self):
        for text in ("Escrita – rascunho original", "Redacción – borrador original", "writing"):
            with self.subTest(text=text):
                role_data = self.role_data.copy()
                role_data["text"] = text
                validator = ContribRoleValidation(self.contrib_data, role_data, {})

                results = list(validator.validate_credit())

                self.assertEqual(["OK"], [r["response"] for r in results])

    def test_validate_credit_http_scheme_and_trailing_slash(self):
        for uri in (
            "http://credit.niso.org/contributor-roles/writing-original-draft/",
            "https://credit.niso.org/contributor-roles/writing-original-draft",
            "http://credit.niso.org/contributor-roles/writing-original-draft",
        ):
            with self.subTest(uri=uri):
                role_data = self.role_data.copy()
                role_data["content-type"] = uri
                validator = ContribRoleValidation(self.contrib_data, role_data, {})

                results = list(validator.validate_credit())

                self.assertEqual(["OK"], [r["response"] for r in results])

    def test_validate_credit_without_content_type(self):
        for text in ("Writing – original draft", "Methodology", "approved the final version"):
            with self.subTest(text=text):
                validator = ContribRoleValidation(self.contrib_data, {"text": text}, {})

                self.assertEqual([], list(validator.validate_credit()))

    def test_validate_credit_suggests_uri(self):
        expected_uri = "https://credit.niso.org/contributor-roles/writing-original-draft/"
        for uri in (
            "https://credit.niso.org/contributor-roles/Writing-Original-Draft/",
            "https://credit.niso.org/contributor-roles/writing–original-draft/",
            "http://credit.niso.org/contributor-roles/writing–original-draft",
        ):
            with self.subTest(uri=uri):
                role_data = self.role_data.copy()
                role_data["content-type"] = uri
                validator = ContribRoleValidation(self.contrib_data, role_data, {})

                results = list(validator.validate_credit())

                self.assertEqual(1, len(results))
                self.assertEqual("ERROR", results[0]["response"])
                self.assertEqual(expected_uri, results[0]["expected_value"])
                self.assertEqual(
                    f'Smith, John: replace <role content-type="{uri}"> '
                    f'by <role content-type="{expected_uri}">',
                    results[0]["adv_text"].format(**results[0]["adv_params"]),
                )

    def test_validate_role_specific_use_success(self):
        """Test validate_role_specific_use with valid role"""
        role_data = self.role_data.copy()
        role_data["specific-use"] = "reviewer"
        validator = ContribRoleValidation(self.contrib_data, role_data, {})

        results = list(validator.validate_role_specific_use())
        errors = [r for r in results if r['response'] != 'OK']
        self.assertEqual(len(errors), 0)

    def test_validate_role_specific_use_invalid(self):
        """Test validate_role_specific_use with invalid role"""
        role_data = self.role_data.copy()
        role_data["specific-use"] = "invalid-role"
        validator = ContribRoleValidation(self.contrib_data, role_data, {})
        
        results = list(validator.validate_role_specific_use())
        errors = [r for r in results if r['response'] != 'OK']
        
        self.assertEqual(len(errors), 1)
        responses = [error['response'] for error in errors]
        advices = [error['advice'] for error in errors]
        
        expected_responses = ['ERROR']
        # Novo formato após correção da lógica de validação
        expected_advices = ['Smith, John : replace <role specific-use="invalid-role"> with editor or reviewer']
        
        self.assertEqual(responses, expected_responses)
        self.assertEqual(advices, expected_advices)


class TestXMLContribsValidation(unittest.TestCase):
    def setUp(self):
        self.sample_xml = """<?xml version="1.0" encoding="utf-8"?>
        <article article-type="research-article">
            <front>
                <article-meta>
                    <contrib-group>
                        <contrib contrib-type="author">
                            <name>
                                <surname>Smith</surname>
                                <given-names>John</given-names>
                            </name>
                            <contrib-id contrib-id-type="orcid">0000-0002-1234-5678</contrib-id>
                        </contrib>
                        <contrib contrib-type="author">
                            <name>
                                <surname>Johnson</surname>
                                <given-names>Mary</given-names>
                            </name>
                            <contrib-id contrib-id-type="orcid">0000-0002-8765-4321</contrib-id>
                        </contrib>
                    </contrib-group>
                </article-meta>
            </front>
        </article>
        """
        self.xmltree = etree.fromstring(self.sample_xml.encode('utf-8'))
        self.validator = XMLContribsValidation(self.xmltree, {})

    def test_validate_orcid_is_unique_success(self):
        """Test validate_orcid_is_unique with unique ORCIDs"""
        results = list(self.validator.validate_orcid_is_unique())
        errors = [r for r in results if r['response'] != 'OK']
        self.assertEqual(len(errors), 0)

    def test_validate_orcid_is_unique_duplicate(self):
        """Test validate_orcid_is_unique with duplicate ORCIDs"""
        xml_with_duplicate = """<?xml version="1.0" encoding="utf-8"?>
        <article article-type="research-article">
            <front>
                <article-meta>
                    <contrib-group>
                        <contrib contrib-type="author">
                            <name>
                                <surname>Smith</surname>
                                <given-names>John</given-names>
                            </name>
                            <contrib-id contrib-id-type="orcid">0000-0002-1234-5678</contrib-id>
                        </contrib>
                        <contrib contrib-type="author">
                            <name>
                                <surname>Johnson</surname>
                                <given-names>Mary</given-names>
                            </name>
                            <contrib-id contrib-id-type="orcid">0000-0002-1234-5678</contrib-id>
                        </contrib>
                    </contrib-group>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_with_duplicate.encode('utf-8'))
        validator = XMLContribsValidation(xmltree, {})
        
        results = list(validator.validate_orcid_is_unique())
        errors = [r for r in results if r['response'] != 'OK']
        
        self.assertEqual(len(errors), 1)
        responses = [error['response'] for error in errors]
        advices = [error['advice'] for error in errors]
        
        expected_responses = ['ERROR']
        expected_advices = ['ORCID must be unique. 0000-0002-1234-5678 is assigned to [\'John Smith\', \'Mary Johnson\']']
        
        self.assertEqual(responses, expected_responses)
        self.assertEqual(advices, expected_advices)


    def test_validate_with_sub_article_without_front_stub_validates_other_contribs(self):
        xml = """
        <article article-type="research-article" xml:lang="en">
            <front><article-meta><contrib-group>
                <contrib contrib-type="author">
                    <name><surname>Smith</surname><given-names>John</given-names></name>
                </contrib>
            </contrib-group></article-meta></front>
            <sub-article article-type="translation" id="s1" xml:lang="pt">
                <body><p>texto</p></body>
            </sub-article>
            <sub-article article-type="reviewer-report" id="r1" xml:lang="en">
                <front-stub><contrib-group>
                    <contrib contrib-type="author">
                        <name><surname>Doe</surname><given-names>Jane</given-names></name>
                    </contrib>
                </contrib-group></front-stub>
            </sub-article>
        </article>
        """
        validator = XMLContribsValidation(etree.fromstring(xml), {})

        results = list(validator.validate())

        validated_parents = {
            r["parent_id"] for r in results if r["title"] == "contributor"
        }
        self.assertEqual(validated_parents, {None, "r1"})


class TestContribAffiliationInPipeline(unittest.TestCase):
    XML = """
    <article article-type="research-article" xml:lang="en">
        <front><article-meta>
            <contrib-group>
                <contrib contrib-type="author">
                    <name><surname>Smith</surname><given-names>John</given-names></name>
                    <xref ref-type="aff" rid="aff1">1</xref>
                </contrib>
                <contrib contrib-type="author">
                    <name><surname>Johnson</surname><given-names>Mary</given-names></name>
                    <xref ref-type="aff" rid="aff9">9</xref>
                </contrib>
            </contrib-group>
            <aff id="aff1"><institution content-type="orgname">Universidade A</institution></aff>
        </article-meta></front>
        <sub-article article-type="translation" id="s1" xml:lang="pt">
            <front-stub>
                <contrib-group>
                    <contrib contrib-type="author">
                        <name><surname>Silva</surname><given-names>Ana</given-names></name>
                        <xref ref-type="aff" rid="aff2">1</xref>
                    </contrib>
                </contrib-group>
                <aff id="aff2"><institution content-type="orgname">Universidade A</institution></aff>
            </front-stub>
        </sub-article>
    </article>
    """

    def _affiliation_responses(self, results):
        return {
            r["data"]["contrib_full_name"]: r["response"]
            for r in results
            if r["title"] == "affiliation"
        }

    def test_validate_with_xref_to_existing_aff_returns_ok(self):
        validator = XMLContribsValidation(etree.fromstring(self.XML), {})

        responses = self._affiliation_responses(validator.validate())

        self.assertEqual(responses["John Smith"], "OK")
        self.assertEqual(responses["Ana Silva"], "OK")

    def test_validate_with_xref_to_missing_aff_returns_error(self):
        validator = XMLContribsValidation(etree.fromstring(self.XML), {})

        responses = self._affiliation_responses(validator.validate())

        self.assertEqual(responses["Mary Johnson"], "ERROR")

    def test_text_contribs_validation_of_sub_article_resolves_aff_from_document(self):
        sub_article = etree.fromstring(self.XML).find("sub-article")
        validator = TextContribsValidation(sub_article, {})

        responses = self._affiliation_responses(validator.validate())

        self.assertEqual(responses, {"Ana Silva": "OK"})


class TestCollabGroupValidation(unittest.TestCase):
    def setUp(self):
        self.sample_xml = """<?xml version="1.0" encoding="utf-8"?>
        <article article-type="research-article">
            <front>
                <article-meta>
                    <contrib-group>
                        <contrib contrib-type="author" id="collab">
                            <collab>The Research Group</collab>
                        </contrib>
                    </contrib-group>
                    <contrib-group content-type="collab-list">
                        <contrib contrib-type="author" rid="collab">
                            <name>
                                <surname>Smith</surname>
                                <given-names>John</given-names>
                            </name>
                            <contrib-id contrib-id-type="orcid">0000-0002-1234-5678</contrib-id>
                            <xref ref-type="aff" rid="aff1"/>
                        </contrib>
                    </contrib-group>
                    <aff id="aff1">
                        <institution>University Example</institution>
                    </aff>
                </article-meta>
            </front>
        </article>
        """
        self.xmltree = etree.fromstring(self.sample_xml.encode('utf-8'))

    def test_validate_collab_members_complete(self):
        """Test validate_collab_members_completeness with complete member info"""
        validator = CollabGroupValidation(self.xmltree.find("."), {})
        results = list(validator.validate_collab_members_completeness())
        errors = [r for r in results if r['response'] != 'OK']

        # XML tem: nome, ORCID, e afiliação via <xref ref-type="aff">
        # Após correção do bug de afiliações, não deve haver erros
        self.assertEqual(len(errors), 0)


    def test_validate_collab_members_missing_name(self):
        """Test validate_collab_members_completeness with missing name"""
        xml_missing_name = """<?xml version="1.0" encoding="utf-8"?>
        <article article-type="research-article">
            <front>
                <article-meta>
                    <contrib-group>
                        <contrib contrib-type="author" id="collab">
                            <collab>The Research Group</collab>
                        </contrib>
                    </contrib-group>
                    <contrib-group content-type="collab-list">
                        <contrib contrib-type="author" rid="collab">
                            <contrib-id contrib-id-type="orcid">0000-0002-1234-5678</contrib-id>
                        </contrib>
                    </contrib-group>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_missing_name.encode('utf-8'))
        validator = CollabGroupValidation(xmltree.find("."), {})

        results = list(validator.validate_collab_members_completeness())
        errors = [r for r in results if r['response'] != 'OK']

        # Deve haver erro de nome faltando
        name_errors = [e for e in errors if e['title'] == 'collab member name']
        self.assertGreater(len(name_errors), 0)

    def test_validate_collab_members_missing_orcid(self):
        """Test validate_collab_members_completeness with missing ORCID"""
        xml_missing_orcid = """<?xml version="1.0" encoding="utf-8"?>
        <article article-type="research-article">
            <front>
                <article-meta>
                    <contrib-group>
                        <contrib contrib-type="author" id="collab">
                            <collab>The Research Group</collab>
                        </contrib>
                    </contrib-group>
                    <contrib-group content-type="collab-list">
                        <contrib contrib-type="author" rid="collab">
                            <name>
                                <surname>Smith</surname>
                                <given-names>John</given-names>
                            </name>
                        </contrib>
                    </contrib-group>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_missing_orcid.encode('utf-8'))
        validator = CollabGroupValidation(xmltree.find("."), {})

        results = list(validator.validate_collab_members_completeness())
        errors = [r for r in results if r['response'] != 'OK']

        # Deve haver erro de ORCID faltando
        orcid_errors = [e for e in errors if e['title'] == 'collab member ORCID']
        self.assertGreater(len(orcid_errors), 0)


class TestDocumentCreditConsistencyValidation(unittest.TestCase):
    def test_validate_credit_consistency_success(self):
        """Test validate_credit_consistency with consistent CRediT usage"""
        xml_consistent = """<?xml version="1.0" encoding="utf-8"?>
        <article article-type="research-article">
            <front>
                <article-meta>
                    <contrib-group>
                        <contrib contrib-type="author">
                            <name>
                                <surname>Smith</surname>
                                <given-names>John</given-names>
                            </name>
                            <role content-type="https://credit.niso.org/contributor-roles/writing-original-draft/">
                                Writing – original draft
                            </role>
                        </contrib>
                        <contrib contrib-type="author">
                            <name>
                                <surname>Johnson</surname>
                                <given-names>Mary</given-names>
                            </name>
                            <role content-type="https://credit.niso.org/contributor-roles/validation/">
                                Validation
                            </role>
                        </contrib>
                    </contrib-group>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_consistent.encode('utf-8'))
        validator = DocumentCreditConsistencyValidation(xmltree, {})

        results = list(validator.validate_credit_consistency())
        errors = [r for r in results if r['response'] != 'OK']
        self.assertEqual(len(errors), 0)

    def test_validate_credit_consistency_mixed_document(self):
        """Test validate_credit_consistency with mixed CRediT usage across document"""
        xml_mixed = """<?xml version="1.0" encoding="utf-8"?>
        <article article-type="research-article">
            <front>
                <article-meta>
                    <contrib-group>
                        <contrib contrib-type="author">
                            <name>
                                <surname>Smith</surname>
                                <given-names>John</given-names>
                            </name>
                            <role content-type="https://credit.niso.org/contributor-roles/writing-original-draft/">
                                Writing – original draft
                            </role>
                        </contrib>
                        <contrib contrib-type="author">
                            <name>
                                <surname>Johnson</surname>
                                <given-names>Mary</given-names>
                            </name>
                            <role>Writing</role>
                        </contrib>
                    </contrib-group>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_mixed.encode('utf-8'))
        validator = DocumentCreditConsistencyValidation(xmltree, {})

        results = list(validator.validate_credit_consistency())
        errors = [r for r in results if r['response'] != 'OK']

        # Deve haver erro de inconsistência
        self.assertGreater(len(errors), 0)
        consistency_errors = [e for e in errors if 'consistency' in e['title'].lower()]
        self.assertGreater(len(consistency_errors), 0)

    def test_validate_credit_consistency_mixed_roles(self):
        """Test validate_credit_consistency with mixed CRediT in same contributor"""
        xml_mixed_roles = """<?xml version="1.0" encoding="utf-8"?>
        <article article-type="research-article">
            <front>
                <article-meta>
                    <contrib-group>
                        <contrib contrib-type="author">
                            <name>
                                <surname>Smith</surname>
                                <given-names>John</given-names>
                            </name>
                            <role content-type="https://credit.niso.org/contributor-roles/writing-original-draft/">
                                Writing – original draft
                            </role>
                            <role>Methodology</role>
                        </contrib>
                    </contrib-group>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_mixed_roles.encode('utf-8'))
        validator = DocumentCreditConsistencyValidation(xmltree, {})

        results = list(validator.validate_credit_consistency())
        errors = [r for r in results if r['response'] != 'OK']

        # Deve haver erro de mistura no mesmo contrib
        self.assertGreater(len(errors), 0)
        mixed_errors = [e for e in errors if 'mixed roles' in e['title'].lower()]
        self.assertGreater(len(mixed_errors), 0)


class TestSubArticleCollabIDValidation(unittest.TestCase):
    def test_validate_unique_ids_success(self):
        """Test validate with unique IDs between article and sub-article"""
        xml_unique = """<?xml version="1.0" encoding="utf-8"?>
        <article article-type="research-article">
            <front>
                <article-meta>
                    <contrib-group>
                        <contrib contrib-type="author" id="collab">
                            <collab>Research Group</collab>
                        </contrib>
                    </contrib-group>
                </article-meta>
            </front>
            <sub-article article-type="translation" id="s1">
                <front-stub>
                    <contrib-group>
                        <contrib contrib-type="author" id="collab1">
                            <collab>Grupo de Pesquisa</collab>
                        </contrib>
                    </contrib-group>
                </front-stub>
            </sub-article>
        </article>
        """
        xmltree = etree.fromstring(xml_unique.encode('utf-8'))
        validator = SubArticleCollabIDValidation(xmltree, {})

        results = list(validator.validate())
        errors = [r for r in results if r['response'] != 'OK']
        self.assertEqual(len(errors), 0)

    def test_validate_duplicate_id(self):
        """Test validate with duplicate @id between article and sub-article"""
        xml_duplicate = """<?xml version="1.0" encoding="utf-8"?>
        <article article-type="research-article">
            <front>
                <article-meta>
                    <contrib-group>
                        <contrib contrib-type="author" id="collab">
                            <collab>Research Group</collab>
                        </contrib>
                    </contrib-group>
                </article-meta>
            </front>
            <sub-article article-type="translation" id="s1">
                <front-stub>
                    <contrib-group>
                        <contrib contrib-type="author" id="collab">
                            <collab>Grupo de Pesquisa</collab>
                        </contrib>
                    </contrib-group>
                </front-stub>
            </sub-article>
        </article>
        """
        xmltree = etree.fromstring(xml_duplicate.encode('utf-8'))
        validator = SubArticleCollabIDValidation(xmltree, {})

        results = list(validator.validate())
        errors = [r for r in results if r['response'] != 'OK']

        # Deve haver erro de ID duplicado
        self.assertGreater(len(errors), 0)
        id_errors = [e for e in errors if '@id' in e['sub_item']]
        self.assertGreater(len(id_errors), 0)

    def test_validate_duplicate_rid(self):
        """Test validate with duplicate @rid between article and sub-article"""
        xml_duplicate_rid = """<?xml version="1.0" encoding="utf-8"?>
        <article article-type="research-article">
            <front>
                <article-meta>
                    <contrib-group>
                        <contrib contrib-type="author" id="collab">
                            <collab>Main Group</collab>
                        </contrib>
                    </contrib-group>
                    <contrib-group content-type="collab-list">
                        <contrib contrib-type="author" rid="collab">
                            <name>
                                <surname>Smith</surname>
                                <given-names>John</given-names>
                            </name>
                        </contrib>
                    </contrib-group>
                </article-meta>
            </front>
            <sub-article article-type="translation" id="s1">
                <front-stub>
                    <contrib-group>
                        <contrib contrib-type="author" id="collab-trans">
                            <collab>Grupo Principal</collab>
                        </contrib>
                    </contrib-group>
                    <contrib-group content-type="collab-list">
                        <contrib contrib-type="author" rid="collab">
                            <name>
                                <surname>Smith</surname>
                                <given-names>John</given-names>
                            </name>
                        </contrib>
                    </contrib-group>
                </front-stub>
            </sub-article>
        </article>
        """
        xmltree = etree.fromstring(xml_duplicate_rid.encode('utf-8'))
        validator = SubArticleCollabIDValidation(xmltree, {})

        results = list(validator.validate())
        errors = [r for r in results if r['response'] != 'OK']

        # Deve haver erro de RID duplicado
        self.assertGreater(len(errors), 0)
        rid_errors = [e for e in errors if '@rid' in e['sub_item']]
        self.assertGreater(len(rid_errors), 0)


if __name__ == '__main__':
    unittest.main()


class TestCreditTranslatedRoleInPipeline(unittest.TestCase):
    def test_translated_role_with_credit_uri(self):
        from packtools.sps.validation.xml_validations import validate_article_contribs
        from packtools.sps.validation.xml_validator_rules import get_default_rules

        xmltree = etree.fromstring(
            '<article article-type="research-article" xml:lang="pt">'
            "<front><article-meta><contrib-group>"
            '<contrib contrib-type="author">'
            "<name><surname>Silva</surname><given-names>Ana</given-names></name>"
            '<role content-type="https://credit.niso.org/contributor-roles/conceptualization/">Conceituação</role>'
            '<role content-type="http://credit.niso.org/contributor-roles/methodology/">Metodologia</role>'
            "</contrib>"
            "</contrib-group></article-meta></front></article>"
        )

        results = [
            r for r in validate_article_contribs(xmltree, get_default_rules())
            if r and "CRediT" in r["title"]
        ]

        self.assertEqual(
            [("CRediT taxonomy URI", "OK"), ("CRediT taxonomy URI", "OK")],
            [(r["title"], r["response"]) for r in results],
        )


class TestResponseContribsValidation(unittest.TestCase):
    def test_response_contribs_are_validated_in_response_context(self):
        xml = """
        <article article-type="letter" xml:lang="en">
            <front><article-meta><contrib-group>
                <contrib contrib-type="author"><name><surname>Main</surname><given-names>A</given-names></name></contrib>
            </contrib-group></article-meta></front>
            <response response-type="reply" id="R1" xml:lang="en">
                <front-stub><contrib-group>
                    <contrib contrib-type="author"><name><surname>Resp</surname><given-names>B</given-names></name></contrib>
                </contrib-group></front-stub>
            </response>
        </article>
        """
        results = list(XMLContribsValidation(etree.fromstring(xml), {}).validate())
        response_results = [r for r in results if r["parent"] == "response"]
        self.assertTrue(response_results)
        self.assertEqual({"R1"}, {r["parent_id"] for r in response_results})
        self.assertIn(
            "contributor", {r["title"] for r in response_results}
        )

    def test_response_without_front_stub_does_not_stop_validation(self):
        xml = """
        <article article-type="letter" xml:lang="en">
            <front><article-meta><contrib-group>
                <contrib contrib-type="author"><name><surname>Main</surname><given-names>A</given-names></name></contrib>
            </contrib-group></article-meta></front>
            <response response-type="reply" id="R1" xml:lang="en"><body><p>x</p></body></response>
        </article>
        """
        results = list(XMLContribsValidation(etree.fromstring(xml), {}).validate())
        self.assertTrue([r for r in results if r["parent"] == "article"])
        self.assertEqual([], [r for r in results if r["parent"] == "response"])


class TestEachContribValidatedOnce(unittest.TestCase):
    def test_each_contrib_is_validated_once(self):
        contrib = (
            '<contrib-group><contrib contrib-type="author">'
            "<name><surname>A</surname><given-names>B</given-names></name>"
            "</contrib></contrib-group>"
        )
        xml = (
            '<article article-type="research-article" xml:lang="en">'
            f"<front><article-meta>{contrib}</article-meta></front>"
            '<sub-article article-type="translation" id="s1" xml:lang="pt">'
            f"<front-stub>{contrib}</front-stub>"
            '<sub-article article-type="reviewer-report" id="s2" xml:lang="pt">'
            f"<front-stub>{contrib}</front-stub>"
            "</sub-article>"
            "</sub-article>"
            '<response response-type="reply" id="r1" xml:lang="en">'
            f"<front-stub>{contrib}</front-stub>"
            "</response>"
            "</article>"
        )
        results = XMLContribsValidation(etree.fromstring(xml), {}).validate()
        orcid_parents = [
            (r["parent"], r["parent_id"])
            for r in results
            if r and r["title"] == "ORCID format"
        ]
        expected = [
            ("article", None),
            ("sub-article", "s1"),
            ("sub-article", "s2"),
            ("response", "r1"),
        ]
        self.assertEqual(sorted(expected, key=str), sorted(orcid_parents, key=str))
