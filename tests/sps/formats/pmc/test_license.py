import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.license import canonical_cc_url, xml_pmc_license

NS = 'xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:ali="http://www.niso.org/schemas/ali/1.0/"'


class PmcLicenseTest(unittest.TestCase):
    def test_canonical_cc_url(self):
        for url, expected in (
            ("http://creativecommons.org/licenses/by/4.0/deed.pt", "https://creativecommons.org/licenses/by/4.0/"),
            ("https://creativecommons.org/licenses/by-nc/3.0", "https://creativecommons.org/licenses/by-nc/3.0/"),
            ("http://example.org/license", None),
            (None, None),
        ):
            with self.subTest(url=url):
                self.assertEqual(canonical_cc_url(url), expected)

    def test_license_ref_and_free_to_read(self):
        xml_tree = ET.fromstring(
            f'<article {NS}><permissions><copyright-year>2020</copyright-year>'
            '<license license-type="open-access" xlink:href="http://creativecommons.org/licenses/by/4.0/deed.pt" xml:lang="pt">'
            '<license-p>Licença <ext-link ext-link-type="uri" xlink:href="http://creativecommons.org/licenses/by/4.0/deed.pt">CC BY</ext-link></license-p>'
            '</license></permissions></article>'
        )
        self.assertTrue(xml_pmc_license(xml_tree))
        url = "https://creativecommons.org/licenses/by/4.0/"
        self.assertEqual(
            ET.tostring(xml_tree, encoding="unicode"),
            f'<article {NS}><permissions><copyright-year>2020</copyright-year><ali:free_to_read/>'
            f'<license license-type="open-access" xlink:href="{url}" xml:lang="pt">'
            f'<ali:license_ref>{url}</ali:license_ref>'
            f'<license-p>Licença <ext-link ext-link-type="uri" xlink:href="{url}">CC BY</ext-link></license-p>'
            '</license></permissions></article>',
        )

    def test_without_cc_license_nothing_changes(self):
        xml = '<article><permissions><copyright-year>2020</copyright-year></permissions></article>'
        xml_tree = ET.fromstring(xml)
        self.assertFalse(xml_pmc_license(xml_tree))
        self.assertEqual(ET.tostring(xml_tree, encoding="unicode"), xml)
