import unittest
from lxml import etree as ET
from packtools.sps.utils import xml_utils

from packtools.sps.formats.pubmed import (
    xml_pubmed_title_reference_list,
    xml_pubmed_citations,
)


class PipelinePubmed(unittest.TestCase):
    maxDiff = None

    def test_xml_pubmed_title_reference_list(self):
        expected = (
            '<Article>'
            '<ReferenceList>'
            '<Title>REFERENCES</Title>'
            '</ReferenceList>'
            '</Article>'
        )
        xml_pubmed = ET.fromstring(
            '<Article />'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<back>'
            '<ref-list>'
            '<title>REFERENCES</title>'
            '</ref-list>'
            '</back>'
            '</article>'
        )

        xml_pubmed_title_reference_list(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_without_title_reference_list(self):
        expected = (
            '<Article/>'
        )
        xml_pubmed = ET.fromstring(
            '<Article/>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<back>'
            '<ref-list/>'
            '</back>'
            '</article>'
        )

        xml_pubmed_title_reference_list(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_citations(self):
        self.maxDiff = None
        expected = (
            '<Article>'
            '<ReferenceList>'
            '<Reference>'
            '<Citation>'
            'ALLAN JD. 1976. The University of Chicago life history patterns in zooplankton. Am Nat 110: 165-180. '
            'https://10.2307/2459885.'
            '</Citation>'
            '<ArticleIdList>'
            '<ArticleId IdType="pubmed">00000000</ArticleId>'
            '<ArticleId IdType="pmcid">11111111</ArticleId>'
            '</ArticleIdList>'
            '</Reference>'
            '<Reference>'
            '<Citation>'
            '2. Kwon JA, Jeon W, Park EC, Kim JH, Kim SJ, Yoo KB, et al. Effects of disease detection on changes in '
            'smoking behavior. '
            'Yonsei Med J. 2015;56(4): 1143-9. DOI:https://doi.org/10.3349/ymj.2015.56.4.1143'
            '</Citation>'
            '<ArticleIdList>'
            '<ArticleId IdType="pubmed">22222222</ArticleId>'
            '<ArticleId IdType="pmcid">33333333</ArticleId>'
            '</ArticleIdList>'
            '</Reference>'
            '</ReferenceList>'
            '</Article>'
        )
        xml_pubmed = ET.fromstring(
            '<Article>'
            '<ReferenceList/>'
            '</Article>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<back>'
            '<ref-list>'
            '<title>REFERENCES</title>'
            '<ref id="B1">'
            '<label>1.</label>'
            '<mixed-citation>ALLAN JD. 1976. The University of Chicago life history patterns in zooplankton. Am Nat 110: 165-180. https://10.2307/2459885.</mixed-citation>'
            '<element-citation publication-type="journal">'
            '<person-group person-group-type="author">'
            '<name>'
            '<surname>ALLAN</surname>'
            '<given-names>JD</given-names>'
            '</name>'
            '</person-group>'
            '<article-title>The University of Chicago life history patterns in zooplankton</article-title>'
            '<source>Am Nat</source>'
            '<year>1976</year>'
            '<volume>110</volume>'
            '<page-range>165-180</page-range>'
            '<pub-id pub-id-type="pmid">00000000</pub-id>'
            '<pub-id pub-id-type="pmcid">11111111</pub-id>'
            '</element-citation>'
            '</ref>'
            '<ref id="B2">'
            '<label>2.</label>'
            '<mixed-citation>'
            '2. Kwon JA, Jeon W, Park EC, Kim JH, Kim SJ, Yoo KB, et al. Effects of disease detection on changes in smoking behavior. Yonsei Med J. 2015;56(4): 1143-9. DOI:'
            '<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.3349/ymj.2015.56.4.1143">https://doi.org/10.3349/ymj.2015.56.4.1143</ext-link>'
            '</mixed-citation>'
            '<element-citation publication-type="journal">'
            '<person-group person-group-type="author">'
            '<name>'
            '<surname>Kwon</surname>'
            '<given-names>JA</given-names>'
            '</name>'
            '<name>'
            '<surname>Jeon</surname>'
            '<given-names>W</given-names>'
            '</name>'
            '<name>'
            '<surname>Park</surname>'
            '<given-names>EC</given-names>'
            '</name>'
            '<name>'
            '<surname>Kim</surname>'
            '<given-names>JH</given-names>'
            '</name>'
            '<name>'
            '<surname>Kim</surname>'
            '<given-names>SJ</given-names>'
            '</name>'
            '<name>'
            '<surname>Yoo</surname>'
            '<given-names>KB</given-names>'
            '</name>'
            '<etal/>'
            '</person-group>'
            '<article-title>Effects of disease detection on changes in smoking behavior</article-title>'
            '<source>Yonsei Med J.</source>'
            '<year>2015</year>'
            '<volume>56</volume>'
            '<issue>4</issue>'
            '<fpage>1143</fpage>'
            '<lpage>9</lpage>'
            '<pub-id pub-id-type="pmid">22222222</pub-id>'
            '<pub-id pub-id-type="pmcid">33333333</pub-id>'
            '<comment>'
            'DOI:'
            '<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.3349/ymj.2015.56.4.1143">https://doi.org/10.3349/ymj.2015.56.4.1143</ext-link>'
            '</comment>'
            '</element-citation>'
            '</ref>'
            '</ref-list>'
            '</back>'
            '</article>'
        )

        xml_pubmed_citations(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_without_citations(self):
        expected = (
            '<Article>'
            '<ReferenceList/>'
            '</Article>'
        )
        xml_pubmed = ET.fromstring(
            '<Article>'
            '<ReferenceList/>'
            '</Article>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<back/>'
            '</article>'
        )

        xml_pubmed_citations(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_citations_without_article_list_id(self):
        expected = (
            '<Article>'
            '<ReferenceList>'
            '<Reference>'
            '<Citation>'
            'ALLAN JD. 1976. The University of Chicago life history patterns in zooplankton. Am Nat 110: 165-180. '
            'https://10.2307/2459885.'
            '</Citation>'
            '</Reference>'
            '<Reference>'
            '<Citation>'
            '2. Kwon JA, Jeon W, Park EC, Kim JH, Kim SJ, Yoo KB, et al. Effects of disease detection on changes in '
            'smoking behavior. '
            'Yonsei Med J. 2015;56(4): 1143-9. DOI:https://doi.org/10.3349/ymj.2015.56.4.1143'
            '</Citation>'
            '</Reference>'
            '</ReferenceList>'
            '</Article>'
        )
        xml_pubmed = ET.fromstring(
            '<Article>'
            '<ReferenceList/>'
            '</Article>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<back>'
            '<ref-list>'
            '<title>REFERENCES</title>'
            '<ref id="B1">'
            '<label>1.</label>'
            '<mixed-citation>ALLAN JD. 1976. The University of Chicago life history patterns in zooplankton. Am Nat 110: 165-180. https://10.2307/2459885.</mixed-citation>'
            '<element-citation publication-type="journal">'
            '<person-group person-group-type="author">'
            '<name>'
            '<surname>ALLAN</surname>'
            '<given-names>JD</given-names>'
            '</name>'
            '</person-group>'
            '<article-title>The University of Chicago life history patterns in zooplankton</article-title>'
            '<source>Am Nat</source>'
            '<year>1976</year>'
            '<volume>110</volume>'
            '<page-range>165-180</page-range>'
            '</element-citation>'
            '</ref>'
            '<ref id="B2">'
            '<label>2.</label>'
            '<mixed-citation>'
            '2. Kwon JA, Jeon W, Park EC, Kim JH, Kim SJ, Yoo KB, et al. Effects of disease detection on changes in smoking behavior. Yonsei Med J. 2015;56(4): 1143-9. DOI:'
            '<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.3349/ymj.2015.56.4.1143">https://doi.org/10.3349/ymj.2015.56.4.1143</ext-link>'
            '</mixed-citation>'
            '<element-citation publication-type="journal">'
            '<person-group person-group-type="author">'
            '<name>'
            '<surname>Kwon</surname>'
            '<given-names>JA</given-names>'
            '</name>'
            '<name>'
            '<surname>Jeon</surname>'
            '<given-names>W</given-names>'
            '</name>'
            '<name>'
            '<surname>Park</surname>'
            '<given-names>EC</given-names>'
            '</name>'
            '<name>'
            '<surname>Kim</surname>'
            '<given-names>JH</given-names>'
            '</name>'
            '<name>'
            '<surname>Kim</surname>'
            '<given-names>SJ</given-names>'
            '</name>'
            '<name>'
            '<surname>Yoo</surname>'
            '<given-names>KB</given-names>'
            '</name>'
            '<etal/>'
            '</person-group>'
            '<article-title>Effects of disease detection on changes in smoking behavior</article-title>'
            '<source>Yonsei Med J.</source>'
            '<year>2015</year>'
            '<volume>56</volume>'
            '<issue>4</issue>'
            '<fpage>1143</fpage>'
            '<lpage>9</lpage>'
            '<comment>'
            'DOI:'
            '<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.3349/ymj.2015.56.4.1143">https://doi.org/10.3349/ymj.2015.56.4.1143</ext-link>'
            '</comment>'
            '</element-citation>'
            '</ref>'
            '</ref-list>'
            '</back>'
            '</article>'
        )

        xml_pubmed_citations(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)


class PubmedCitationsNestedRefListTest(unittest.TestCase):
    def test_citations_from_nested_ref_list(self):
        xml_tree = ET.fromstring(
            '<article article-type="research-article" xml:lang="en"><back>'
            '<ref-list><title>References</title>'
            '<ref-list><ref id="B1"><mixed-citation>B1. Ref.</mixed-citation><element-citation publication-type="journal"><source>Source B1</source><year>2020</year></element-citation></ref><ref id="B2"><mixed-citation>B2. Ref.</mixed-citation><element-citation publication-type="journal"><source>Source B2</source><year>2020</year></element-citation></ref></ref-list>'
            '</ref-list>'
            '</back></article>'
        )
        xml_pubmed = ET.fromstring("<Article><ReferenceList/></Article>")

        xml_pubmed_citations(xml_pubmed, xml_tree)

        self.assertEqual(
            ["B1. Ref.", "B2. Ref."],
            [c.text for c in xml_pubmed.findall(".//Citation")],
        )


class PubmedRefListWithoutTitleTest(unittest.TestCase):
    def test_citations_without_ref_list_title(self):
        xml_tree = ET.fromstring(
            '<article xml:lang="en"><back><ref-list>'
            '<ref id="B1"><mixed-citation>B1. Ref.</mixed-citation></ref>'
            '</ref-list></back></article>'
        )
        xml_pubmed = ET.Element("Article")

        xml_pubmed_title_reference_list(xml_pubmed, xml_tree)
        xml_pubmed_citations(xml_pubmed, xml_tree)

        self.assertEqual(
            '<Article><ReferenceList><Reference><Citation>B1. Ref.</Citation>'
            '</Reference></ReferenceList></Article>',
            ET.tostring(xml_pubmed, encoding="unicode"),
        )


if __name__ == '__main__':
    unittest.main()
