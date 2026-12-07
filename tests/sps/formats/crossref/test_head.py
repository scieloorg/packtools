from unittest import TestCase
from unittest.mock import patch

from lxml import etree as ET

from packtools.sps.formats.crossref.head import add_head, doi_batch


class DoiBatchTest(TestCase):
    def test_doi_batch(self):
        expected = (
            '<doi_batch xmlns:ai="http://www.crossref.org/AccessIndicators.xsd" '
            'xmlns:fr="http://www.crossref.org/fundref.xsd" '
            'xmlns:jats="http://www.ncbi.nlm.nih.gov/JATS1" '
            'xmlns:rel="http://www.crossref.org/relations.xsd" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" version="5.5.0" '
            'xmlns="http://www.crossref.org/schema/5.5.0" '
            'xsi:schemaLocation="http://www.crossref.org/schema/5.5.0 '
            'https://data.crossref.org/schemas/crossref5.5.0.xsd"/>'
        )
        self.assertEqual(expected, ET.tostring(doi_batch(), encoding="unicode"))


@patch("packtools.sps.formats.crossref.head.get_timestamp", return_value="20230405112328")
@patch("packtools.sps.formats.crossref.head.get_doi_batch_id", return_value="49d374553c5d48c0bdd54d25080e0045")
class AddHeadTest(TestCase):
    def test_add_head(self, *mocks):
        root = ET.Element("doi_batch")
        data = {
            "depositor_name": "depositor",
            "depositor_email_address": "name@domain.com",
            "registrant": "registrant",
        }
        head = add_head(root, data)
        self.assertIs(head, root.find("head"))
        self.assertEqual(
            "<head>"
            "<doi_batch_id>49d374553c5d48c0bdd54d25080e0045</doi_batch_id>"
            "<timestamp>20230405112328</timestamp>"
            "<depositor>"
            "<depositor_name>depositor</depositor_name>"
            "<email_address>name@domain.com</email_address>"
            "</depositor>"
            "<registrant>registrant</registrant>"
            "</head>",
            ET.tostring(head, encoding="unicode"),
        )

    def test_add_head_without_data(self, *mocks):
        head = add_head(ET.Element("doi_batch"), {})
        self.assertEqual(
            ["49d374553c5d48c0bdd54d25080e0045", "20230405112328", None, None, None],
            [e.text for e in head.iter() if len(e) == 0],
        )
