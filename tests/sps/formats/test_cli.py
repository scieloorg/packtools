import os
import re
import tempfile
from unittest import TestCase

from packtools.sps.formats import cli, crossref, pmc, pubmed
from packtools.sps.utils import xml_utils


def stable(text):
    # doi_batch_id e timestamp mudam a cada geração
    text = re.sub(r"<doi_batch_id>[^<]*</doi_batch_id>", "<doi_batch_id/>", text)
    return re.sub(r"<timestamp>[^<]*</timestamp>", "<timestamp/>", text)


XML = os.path.join(os.path.dirname(__file__), "..", "..", "samples", "0034-8910-rsp-48-2-0347.xml")


class CliTest(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.tmp.name, "saida.xml")

    def tearDown(self):
        self.tmp.cleanup()

    def read(self):
        with open(self.out, encoding="utf-8") as fp:
            return fp.read()

    def test_crossref(self):
        cli.main(["crossref", "-i", XML, "-o", self.out, "-n", "dep", "-e", "d@x.org", "-r", "reg"])
        expected = crossref.pipeline_crossref(
            xml_utils.get_xml_tree(XML),
            {"depositor_name": "dep", "depositor_email_address": "d@x.org", "registrant": "reg"},
        )
        self.assertEqual(stable(expected), stable(self.read()))
        self.assertIn("<depositor_name>dep</depositor_name>", self.read())

    def test_pubmed(self):
        cli.main(["pubmed", "-i", XML, "--xml_pubmed", self.out])
        self.assertEqual(pubmed.pipeline_pubmed(xml_utils.get_xml_tree(XML)), self.read())

    def test_pmc(self):
        cli.main(["pmc", "-i", XML, "-o", self.out])
        self.assertEqual(pmc.pipeline_pmc(xml_utils.get_xml_tree(XML)), self.read())
        self.assertIn("<citation-alternatives>", self.read())

    def test_requires_format(self):
        with self.assertRaises(SystemExit):
            cli.main(["-i", XML, "-o", self.out])
