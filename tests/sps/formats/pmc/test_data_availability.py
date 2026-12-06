import unittest

from lxml import etree as ET

from packtools.sps.formats.pmc.data_availability import xml_pmc_data_availability


def convert(xml):
    xml_tree = ET.fromstring(xml)
    xml_pmc_data_availability(xml_tree)
    return ET.tostring(xml_tree, encoding="unicode")


DAS = (
    '<fn fn-type="data-availability" specific-use="data-available" id="fn5">'
    '<label>Data availability</label><p>Dados em <ext-link ext-link-type="uri">http://x.org</ext-link>.</p></fn>'
)
SEC = (
    '<sec sec-type="data-availability" id="fn5" specific-use="data-available">'
    '<title>Data availability</title><p>Dados em <ext-link ext-link-type="uri">http://x.org</ext-link>.</p></sec>'
)


class PmcDataAvailabilityTest(unittest.TestCase):
    def test_fn_becomes_sec_and_empty_fn_group_is_removed(self):
        self.assertEqual(
            convert(f'<article><back><ref-list/><fn-group>{DAS}</fn-group></back></article>'),
            f'<article><back><ref-list/>{SEC}</back></article>',
        )

    def test_other_fn_stay_in_fn_group(self):
        other = '<fn fn-type="other" id="fn1"><p>Outra.</p></fn>'
        self.assertEqual(
            convert(f'<article><back><fn-group>{other}{DAS}</fn-group></back></article>'),
            f'<article><back>{SEC}<fn-group>{other}</fn-group></back></article>',
        )

    def test_fn_outside_back_is_kept(self):
        xml = f'<article><front><article-meta><author-notes>{DAS}</author-notes></article-meta></front></article>'
        self.assertEqual(convert(xml), xml)
