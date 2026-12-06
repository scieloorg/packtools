from unittest import TestCase

from lxml import etree as ET

from packtools.sps.formats.crossref import (
    xml_crossref_article_citations_pipe,
    xml_crossref_crossmark_pipe,
)


class PipelineCrossref(TestCase):

    def test_xml_article_citations_pipe(self):
        self.maxDiff = None
        xml_tree = ET.fromstring(
            """
            <article xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">
            <back>
            <ref-list>
            <title>REFERENCES</title>
            <ref id="B1">
            <label>1</label>
            <mixed-citation>
            1. Tran B, Falster MO, Douglas K, Blyth F, Jorm LR. Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in older ages. Drug Alcohol Depend. 2015;150:85-91. DOI:
            <ext-link ext-link-type="uri" xlink:href="https://doi.org/10.1016/j.drugalcdep.2015.02.028">https://doi.org/10.1016/j.drugalcdep.2015.02.028</ext-link>
            </mixed-citation>
            <element-citation publication-type="journal">
            <person-group person-group-type="author">
            <name>
            <surname>Tran</surname>
            <given-names>B</given-names>
            </name>
            <name>
            <surname>Falster</surname>
            <given-names>MO</given-names>
            </name>
            <name>
            <surname>Douglas</surname>
            <given-names>K</given-names>
            </name>
            <name>
            <surname>Blyth</surname>
            <given-names>F</given-names>
            </name>
            <name>
            <surname>Jorm</surname>
            <given-names>LR</given-names>
            </name>
            </person-group>
            <article-title>Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in older ages</article-title>
            <source>Drug Alcohol Depend.</source>
            <year>2015</year>
            <volume>150</volume>
            <fpage>85</fpage>
            <lpage>91</lpage>
            <comment>
            DOI:
            <ext-link ext-link-type="uri" xlink:href="https://doi.org/10.1016/j.drugalcdep.2015.02.028">https://doi.org/10.1016/j.drugalcdep.2015.02.028</ext-link>
            </comment>
            </element-citation>
            </ref>
            <ref id="B2">
            <label>2</label>
            <mixed-citation>
            2. Kwon JA, Jeon W, Park EC, Kim JH, Kim SJ, Yoo KB, et al. Effects of disease detection on changes in smoking behavior. Yonsei Med J. 2015;56(4): 1143-9. DOI:
            <ext-link ext-link-type="uri" xlink:href="https://doi.org/10.3349/ymj.2015.56.4.1143">https://doi.org/10.3349/ymj.2015.56.4.1143</ext-link>
            </mixed-citation>
            <element-citation publication-type="journal">
            <person-group person-group-type="author">
            <name>
            <surname>Kwon</surname>
            <given-names>JA</given-names>
            </name>
            <name>
            <surname>Jeon</surname>
            <given-names>W</given-names>
            </name>
            <name>
            <surname>Park</surname>
            <given-names>EC</given-names>
            </name>
            <name>
            <surname>Kim</surname>
            <given-names>JH</given-names>
            </name>
            <name>
            <surname>Kim</surname>
            <given-names>SJ</given-names>
            </name>
            <name>
            <surname>Yoo</surname>
            <given-names>KB</given-names>
            </name>
            <etal/>
            </person-group>
            <article-title>Effects of disease detection on changes in smoking behavior</article-title>
            <source>Yonsei Med J.</source>
            <year>2015</year>
            <volume>56</volume>
            <issue>4</issue>
            <fpage>1143</fpage>
            <lpage>9</lpage>
            <comment>
            DOI:
            <ext-link ext-link-type="uri" xlink:href="https://doi.org/10.3349/ymj.2015.56.4.1143">https://doi.org/10.3349/ymj.2015.56.4.1143</ext-link>
            </comment>
            </element-citation>
            </ref>
            </ref-list>
            </back>
            <sub-article article-type="translation" id="s1" xml:lang="pt">
            </sub-article>
            </article>
            """
        )

        expected = (
            '<body>'
            '<journal>'
            '<journal_article language="en" publication_type="research-article" reference_distribution_opts="any">'
            '<citation_list>'
            '<citation key="ref1">'
            '<journal_title>Drug Alcohol Depend.</journal_title>'
            '<author>Tran B</author>'
            '<volume>150</volume>'
            '<first_page>85</first_page>'
            '<cYear>2015</cYear>'
            '<article_title>Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in older ages</article_title>'
            '</citation>'
            '<citation key="ref2">'
            '<journal_title>Yonsei Med J.</journal_title>'
            '<author>Kwon JA</author>'
            '<volume>56</volume>'
            '<issue>4</issue>'
            '<first_page>1143</first_page>'
            '<cYear>2015</cYear>'
            '<article_title>Effects of disease detection on changes in smoking behavior</article_title>'
            '</citation>'
            '</citation_list>'
            '</journal_article>'
            '<journal_article language="pt" publication_type="translation" reference_distribution_opts="any">'
            '<citation_list>'
            '<citation key="ref1">'
            '<journal_title>Drug Alcohol Depend.</journal_title>'
            '<author>Tran B</author>'
            '<volume>150</volume>'
            '<first_page>85</first_page>'
            '<cYear>2015</cYear>'
            '<article_title>Smoking and potentially preventable hospitalisation: the benefit of smoking cessation in older ages</article_title>'
            '</citation>'
            '<citation key="ref2">'
            '<journal_title>Yonsei Med J.</journal_title>'
            '<author>Kwon JA</author>'
            '<volume>56</volume>'
            '<issue>4</issue>'
            '<first_page>1143</first_page>'
            '<cYear>2015</cYear>'
            '<article_title>Effects of disease detection on changes in smoking behavior</article_title>'
            '</citation>'
            '</citation_list>'
            '</journal_article>'
            '</journal>'
            '</body>'
        )

        xml_crossref = ET.fromstring(
            '<doi_batch><body><journal>'
            '<journal_article language="en" publication_type="research-article" reference_distribution_opts="any"/>'
            '<journal_article language="pt" publication_type="translation" reference_distribution_opts="any"/>'
            '</journal></body></doi_batch>'
        )

        xml_crossref_article_citations_pipe(xml_crossref, xml_tree)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertIn(expected, obtained)

    # def test_xml_pipe_line_crossref(self):
    #     xmltree = xml_utils.get_xml_tree('tests/samples/scielo_format_example.xml')
    #     data = {
    #         "depositor_name": "depositor",
    #         "depositor_email_address": "name@domain.com",
    #         "registrant": "registrant"
    #     }
    #     xml_crossref = pipeline_crossref(xmltree, data)
    #     obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")
    #
    #     xml_crossref_expected = xml_utils.get_xml_tree('tests/samples/crossref_format_example.xml')
    #     expected = ET.tostring(xml_crossref_expected, encoding="utf-8").decode("utf-8")
    #
    #     self.assertEqual(expected, obtained)


class CrossmarkPipeTest(TestCase):

    def _setup_xml_crossref_with_journal_article(self, lang="pt"):
        xml_crossref = ET.fromstring(
            f'<doi_batch>'
            f'<body>'
            f'<journal>'
            f'<journal_article language="{lang}" publication_type="research-article">'
            f'</journal_article>'
            f'</journal>'
            f'</body>'
            f'</doi_batch>'
        )
        return xml_crossref

    def test_crossmark_pipe_correction_forward(self):
        """Test crossmark pipe with correction-forward related-article type."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<pub-date date-type="pub" publication-format="electronic">'
            '<month>07</month><year>2025</year>'
            '</pub-date>'
            '<history>'
            '<date date-type="corrected">'
            '<month>07</month><year>2025</year>'
            '</date>'
            '</history>'
            '<related-article related-article-type="correction-forward" '
            'xlink:href="10.1590/erratum-doi" ext-link-type="doi"/>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = self._setup_xml_crossref_with_journal_article()
        data = {"crossmark_policy": "https://www.scielo.br/crossmark-policy"}

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertIn('<crossmark>', obtained)
        self.assertIn('<crossmark_version>1</crossmark_version>', obtained)
        self.assertIn(
            '<crossmark_policy>https://www.scielo.br/crossmark-policy</crossmark_policy>',
            obtained,
        )
        self.assertIn('<update type="correction">', obtained)
        self.assertIn('<doi>10.1590/erratum-doi</doi>', obtained)
        self.assertIn('<date media_type="online">', obtained)
        self.assertIn('<month>07</month>', obtained)
        self.assertIn('<year>2025</year>', obtained)

    def test_crossmark_pipe_retraction(self):
        """Test crossmark pipe with retracted-article related-article type."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<pub-date date-type="pub" publication-format="electronic">'
            '<month>01</month><year>2026</year>'
            '</pub-date>'
            '<history>'
            '<date date-type="retracted">'
            '<month>01</month><year>2026</year>'
            '</date>'
            '</history>'
            '<related-article related-article-type="retracted-article" '
            'xlink:href="10.1590/retraction-doi" ext-link-type="doi"/>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = self._setup_xml_crossref_with_journal_article()
        data = {"crossmark_policy": "https://www.scielo.br/crossmark-policy"}

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertIn('<update type="retraction">', obtained)
        self.assertIn('<doi>10.1590/retraction-doi</doi>', obtained)
        self.assertIn('<month>01</month>', obtained)
        self.assertIn('<year>2026</year>', obtained)

    def test_crossmark_pipe_multiple_updates(self):
        """Test crossmark pipe with multiple related-article updates."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<pub-date date-type="pub" publication-format="electronic">'
            '<month>06</month><year>2024</year>'
            '</pub-date>'
            '<history>'
            '<date date-type="corrected">'
            '<month>06</month><year>2024</year>'
            '</date>'
            '<date date-type="retracted">'
            '<month>03</month><year>2025</year>'
            '</date>'
            '</history>'
            '<related-article related-article-type="correction-forward" '
            'xlink:href="10.1590/erratum-2024" ext-link-type="doi"/>'
            '<related-article related-article-type="retraction-forward" '
            'xlink:href="10.1590/retraction-2025" ext-link-type="doi"/>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = self._setup_xml_crossref_with_journal_article()
        data = {"crossmark_policy": "https://www.scielo.br/crossmark-policy"}

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertIn('<update type="correction">', obtained)
        self.assertIn('<doi>10.1590/erratum-2024</doi>', obtained)
        self.assertIn('<update type="retraction">', obtained)
        self.assertIn('<doi>10.1590/retraction-2025</doi>', obtained)

    def test_crossmark_pipe_no_related_articles(self):
        """Test crossmark pipe when there are no mappable related-articles."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<pub-date date-type="pub" publication-format="electronic">'
            '<month>01</month><year>2024</year>'
            '</pub-date>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = self._setup_xml_crossref_with_journal_article()
        data = {"crossmark_policy": "https://www.scielo.br/crossmark-policy"}

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertNotIn('<crossmark>', obtained)

    def test_crossmark_pipe_no_policy_returns_early(self):
        """Test crossmark pipe returns without generating crossmark when crossmark_policy is absent."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<related-article related-article-type="corrected-article" '
            'xlink:href="10.1590/correction-doi" ext-link-type="doi"/>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = self._setup_xml_crossref_with_journal_article()

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, None)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertNotIn('<crossmark>', obtained)

    def test_crossmark_pipe_ignores_unmappable_types(self):
        """Test crossmark pipe ignores related-articles with non-mappable types."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<related-article related-article-type="commentary-article" '
            'xlink:href="10.1590/commentary-doi" ext-link-type="doi"/>'
            '<related-article related-article-type="letter" '
            'xlink:href="10.1590/letter-doi" ext-link-type="doi"/>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = self._setup_xml_crossref_with_journal_article()
        data = {"crossmark_policy": "https://www.scielo.br/crossmark-policy"}

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertNotIn('<crossmark>', obtained)

    def test_crossmark_pipe_custom_policy(self):
        """Test crossmark pipe uses custom crossmark_policy from data dict."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<related-article related-article-type="addendum" '
            'xlink:href="10.1590/addendum-doi" ext-link-type="doi"/>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = self._setup_xml_crossref_with_journal_article()
        data = {"crossmark_policy": "https://custom-journal.org/crossmark-policy"}

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertIn(
            '<crossmark_policy>https://custom-journal.org/crossmark-policy</crossmark_policy>',
            obtained,
        )
        self.assertIn('<update type="addendum">', obtained)

    def test_crossmark_pipe_date_fallback_to_pub_date(self):
        """Test crossmark pipe uses pub date when no matching history date."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<pub-date date-type="pub" publication-format="electronic">'
            '<month>04</month><year>2025</year>'
            '</pub-date>'
            '<related-article related-article-type="addendum" '
            'xlink:href="10.1590/addendum-doi" ext-link-type="doi"/>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = self._setup_xml_crossref_with_journal_article()
        data = {"crossmark_policy": "https://www.scielo.br/crossmark-policy"}

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertIn('<update type="addendum">', obtained)
        self.assertIn('<year>2025</year>', obtained)
        self.assertIn('<month>04</month>', obtained)

    def test_crossmark_pipe_applied_to_all_journal_articles(self):
        """Test crossmark pipe adds crossmark to all journal_article elements."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<related-article related-article-type="corrected-article" '
            'xlink:href="10.1590/correction-doi" ext-link-type="doi"/>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = ET.fromstring(
            '<doi_batch>'
            '<body>'
            '<journal>'
            '<journal_article language="pt" publication_type="research-article">'
            '</journal_article>'
            '<journal_article language="en" publication_type="translation">'
            '</journal_article>'
            '</journal>'
            '</body>'
            '</doi_batch>'
        )
        data = {"crossmark_policy": "https://www.scielo.br/crossmark-policy"}

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)

        journal_articles = xml_crossref.findall(
            "./body/journal//journal_article"
        )
        for ja in journal_articles:
            self.assertIsNotNone(
                ja.find("crossmark"),
                msg=f"crossmark missing in journal_article[@language='{ja.get('language')}']",
            )

    def test_crossmark_pipe_expression_of_concern(self):
        """Test crossmark pipe with expression-of-concern related-article type."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<related-article related-article-type="expression-of-concern" '
            'xlink:href="10.1590/eoc-doi" ext-link-type="doi"/>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = self._setup_xml_crossref_with_journal_article()
        data = {"crossmark_policy": "https://www.scielo.br/crossmark-policy"}

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertIn('<update type="expression_of_concern">', obtained)
        self.assertIn('<doi>10.1590/eoc-doi</doi>', obtained)

    def test_crossmark_pipe_withdrawal(self):
        """Test crossmark pipe with withdrawn-article related-article type."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<related-article related-article-type="withdrawn-article" '
            'xlink:href="10.1590/withdrawal-doi" ext-link-type="doi"/>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = self._setup_xml_crossref_with_journal_article()
        data = {"crossmark_policy": "https://www.scielo.br/crossmark-policy"}

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertIn('<update type="withdrawal">', obtained)
        self.assertIn('<doi>10.1590/withdrawal-doi</doi>', obtained)

    def test_crossmark_pipe_partial_retraction(self):
        """Test crossmark pipe with partial-retraction related-article type."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<related-article related-article-type="partial-retraction" '
            'xlink:href="10.1590/partial-retraction-doi" ext-link-type="doi"/>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = self._setup_xml_crossref_with_journal_article()
        data = {"crossmark_policy": "https://www.scielo.br/crossmark-policy"}

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertIn('<update type="partial_retraction">', obtained)
        self.assertIn('<doi>10.1590/partial-retraction-doi</doi>', obtained)

    def test_crossmark_pipe_date_fallback_epub_pub_type(self):
        """Test crossmark pipe uses pub-type='epub' date when date-type='pub' is absent."""
        xml_tree = ET.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<pub-date pub-type="epub" publication-format="electronic">'
            '<month>09</month><year>2023</year>'
            '</pub-date>'
            '<related-article related-article-type="corrected-article" '
            'xlink:href="10.1590/correction-doi" ext-link-type="doi"/>'
            '</article-meta>'
            '</front>'
            '</article>'
        )
        xml_crossref = self._setup_xml_crossref_with_journal_article()
        data = {"crossmark_policy": "https://www.scielo.br/crossmark-policy"}

        xml_crossref_crossmark_pipe(xml_crossref, xml_tree, data)

        obtained = ET.tostring(xml_crossref, encoding="utf-8").decode("utf-8")

        self.assertIn('<update type="correction">', obtained)
        self.assertIn('<year>2023</year>', obtained)
        self.assertIn('<month>09</month>', obtained)


class CitationsNestedRefListTest(TestCase):
    def test_citations_from_nested_ref_list(self):
        xml_tree = ET.fromstring(
            '<article article-type="research-article" xml:lang="en"><back>'
            '<ref-list><title>References</title>'
            '<ref-list><ref id="B1"><mixed-citation>B1. Ref.</mixed-citation><element-citation publication-type="journal"><source>Source B1</source><year>2020</year></element-citation></ref><ref id="B2"><mixed-citation>B2. Ref.</mixed-citation><element-citation publication-type="journal"><source>Source B2</source><year>2020</year></element-citation></ref></ref-list>'
            '</ref-list>'
            '</back></article>'
        )
        xml_crossref = ET.fromstring(
            "<doi_batch><body><journal><journal_article/></journal></body></doi_batch>"
        )

        xml_crossref_article_citations_pipe(xml_crossref, xml_tree)

        self.assertEqual(
            ["Source B1", "Source B2"],
            [c.findtext("journal_title") for c in xml_crossref.findall(".//citation")],
        )

