import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.version import DOCTYPE, xml_pmc_version


class PmcVersionTest(unittest.TestCase):
    def test_any_version_becomes_jats_1_3(self):
        for version in ("1.0", "1.1", None):
            with self.subTest(version=version):
                root = ET.fromstring(f'<article dtd-version="{version}"/>' if version else "<article/>")
                self.assertEqual(xml_pmc_version(root), DOCTYPE)
                self.assertEqual(root.get("dtd-version"), "1.3")
        self.assertIn("Journal Publishing DTD v1.3 20210610", DOCTYPE)
        self.assertIn("https://jats.nlm.nih.gov/publishing/1.3/JATS-journalpublishing1-3.dtd", DOCTYPE)
