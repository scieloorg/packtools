import os
import re
import tempfile
from unittest import TestCase

from packtools.sps import i18n
from packtools.sps.formats import cli, crossref, pubmed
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
        i18n.set_locale("en")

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

    def test_pubmed_without_required_data_exits_with_message(self):
        xml_tree = xml_utils.get_xml_tree(XML)
        for node in xml_tree.findall(".//issn"):
            node.getparent().remove(node)
        path = os.path.join(self.tmp.name, "sem_issn.xml")
        xml_tree.getroottree().write(path, encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "<issn>"):
            cli.main(["pubmed", "-i", path, "-o", self.out])
        self.assertFalse(os.path.exists(self.out))

    def test_requires_format(self):
        with self.assertRaises(SystemExit):
            cli.main(["-i", XML, "-o", self.out])
