import unittest
from datetime import date
from unittest.mock import Mock, MagicMock, patch
from lxml import etree

from packtools.sps.models.dates import ArticleDates, Date, FulltextDates, get_days


class TestDate(unittest.TestCase):
    """Testes originais da classe Date"""
    
    def setUp(self):
        # Basic date XML
        self.basic_date_xml = """
            <pub-date date-type="pub">
                <year>2024</year>
                <month>01</month>
                <day>15</day>
            </pub-date>
        """
        self.basic_date_node = etree.fromstring(self.basic_date_xml)

        # Season date XML
        self.season_date_xml = """
            <pub-date date-type="collection">
                <year>2024</year>
                <season>Spring</season>
            </pub-date>
        """
        self.season_date_node = etree.fromstring(self.season_date_xml)

        # Partial date XML (missing day)
        self.partial_date_xml = """
            <pub-date pub-type="epub">
                <year>2024</year>
                <month>01</month>
            </pub-date>
        """
        self.partial_date_node = etree.fromstring(self.partial_date_xml)

        # Invalid date XML
        self.invalid_date_xml = """
            <pub-date date-type="pub">
                <year>2024</year>
                <month>13</month>
                <day>32</day>
            </pub-date>
        """
        self.invalid_date_node = etree.fromstring(self.invalid_date_xml)

    def test_basic_date_initialization(self):
        date_obj = Date(self.basic_date_node)
        self.assertEqual(date_obj.year, "2024")
        self.assertEqual(date_obj.month, "01")
        self.assertEqual(date_obj.day, "15")
        self.assertEqual(date_obj.type, "pub")
        self.assertIsNone(date_obj.season)

    def test_season_date_initialization(self):
        date_obj = Date(self.season_date_node)
        self.assertEqual(date_obj.year, "2024")
        self.assertEqual(date_obj.season, "Spring")
        self.assertEqual(date_obj.type, "collection")
        self.assertIsNone(date_obj.month)
        self.assertIsNone(date_obj.day)

    def test_pub_type_initialization(self):
        date_obj = Date(self.partial_date_node)
        self.assertEqual(date_obj.type, "pub")

        # Test default collection type
        node = etree.fromstring("<pub-date><year>2024</year></pub-date>")
        date_obj = Date(node)
        self.assertEqual(date_obj.type, "collection")

    def test_date_data_property(self):
        date_obj = Date(self.basic_date_node)
        expected_data = {
            "year": "2024",
            "month": "01",
            "day": "15",
            "season": None,
            "type": "pub",
            "display": "2024-01-15",
            "is_complete": True,
        }
        self.assertEqual(date_obj.data, expected_data)

        # Test partial date
        partial_date_obj = Date(self.partial_date_node)
        expected_partial_data = {
            "year": "2024",
            "month": "01",
            "day": None,
            "season": None,
            "type": "pub",
            "display": "2024-01",
            "is_complete": False,
        }
        self.assertEqual(partial_date_obj.data, expected_partial_data)

    def test_display(self):
        self.assertEqual(Date(self.basic_date_node).display, "2024-01-15")
        self.assertEqual(Date(self.season_date_node).display, "Spring/2024")
        self.assertEqual(Date(self.partial_date_node).display, "2024-01")

    def test_get_date_complete(self):
        """Testa get_date com data completa"""
        date_obj = Date(self.basic_date_node)
        result = date_obj.get_date()
        
        self.assertIn("date", result)
        self.assertNotIn("estimated", result)
        self.assertEqual(result["date"], date(2024, 1, 15))

    def test_get_date_missing_day(self):
        """Testa get_date com dia faltando"""
        date_obj = Date(self.partial_date_node)
        result = date_obj.get_date()
        
        self.assertIn("date", result)
        self.assertIn("estimated", result)
        self.assertTrue(result["estimated"])
        self.assertEqual(result["date"], date(2024, 1, 15))  # usa default_day=15

    def test_get_date_missing_month_and_day(self):
        """Testa get_date com mês e dia faltando"""
        node = etree.fromstring("<pub-date><year>2024</year></pub-date>")
        date_obj = Date(node)
        result = date_obj.get_date()
        
        self.assertIn("date", result)
        self.assertIn("estimated", result)
        self.assertTrue(result["estimated"])
        self.assertEqual(result["date"], date(2024, 6, 15))  # usa defaults

    def test_get_date_custom_defaults(self):
        """Testa get_date com valores padrão customizados"""
        node = etree.fromstring("<pub-date><year>2024</year></pub-date>")
        date_obj = Date(node)
        result = date_obj.get_date(default_day=1, default_month=12)
        
        self.assertIn("date", result)
        self.assertTrue(result["estimated"])
        self.assertEqual(result["date"], date(2024, 12, 1))

    def test_get_date_complete(self):
        """Testa get_date com data completa"""
        date_obj = Date(self.basic_date_node)
        result = date_obj.get_date()["date"]
        
        self.assertEqual(result, date(2024, 1, 15))

    def test_get_date_missing_day(self):
        """Testa get_date sem dia"""
        date_obj = Date(self.partial_date_node)
        result = date_obj.get_date(default_day=10)["date"]
        
        self.assertEqual(result, date(2024, 1, 10))

    def test_get_date_missing_month_and_day(self):
        """Testa get_date sem mês e dia"""
        node = etree.fromstring("<pub-date><year>2024</year></pub-date>")
        date_obj = Date(node)
        result = date_obj.get_date(default_day=25, default_month=8)["date"]
        
        self.assertEqual(result, date(2024, 8, 25))

    def test_get_date_invalid(self):
        """Testa get_date com data inválida"""
        date_obj = Date(self.invalid_date_node)
        result = date_obj.get_date()["date"]
        
        self.assertIsNone(result)


class TestArticleDates(unittest.TestCase):
    """Testes originais da classe ArticleDates"""
    
    def setUp(self):
        self.article_xml = """
        <article article-type="research-article" xml:lang="pt">
            <front>
                <article-meta>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>01</month>
                        <day>15</day>
                    </pub-date>
                    <pub-date date-type="collection">
                        <year>2024</year>
                        <month>03</month>
                    </pub-date>
                    <history>
                        <date date-type="received">
                            <year>2023</year>
                            <month>12</month>
                            <day>01</day>
                        </date>
                    </history>
                </article-meta>
            </front>
            <sub-article article-type="translation" id="en" xml:lang="en">
                <front-stub>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>02</month>
                        <day>01</day>
                    </pub-date>
                </front-stub>
            </sub-article>
            <sub-article article-type="reviewer-report" id="suppl1" xml:lang="en">
                <front-stub>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>03</month>
                        <day>01</day>
                    </pub-date>
                    <history>
                        <date date-type="received">
                            <year>2024</year>
                            <month>01</month>
                            <day>20</day>
                        </date>
                        <date date-type="rev-recd">
                            <year>2024</year>
                            <month>02</month>
                            <day>15</day>
                        </date>
                        <date date-type="rev-request">
                            <year>2024</year>
                            <month>01</month>
                            <day>25</day>
                        </date>
                        <date date-type="accepted">
                            <year>2024</year>
                            <month>02</month>
                            <day>20</day>
                        </date>
                    </history>
                </front-stub>
            </sub-article>
        </article>
        """
        self.xmltree = etree.fromstring(self.article_xml)
        self.article_dates = ArticleDates(self.xmltree)

    def test_article_dates_is_root_fulltext_dates(self):
        self.assertIsInstance(self.article_dates, FulltextDates)
        self.assertEqual("article", self.article_dates.tag)
        self.assertEqual(["received"], list(self.article_dates.history_dates_dict))
        with self.assertRaises(AttributeError):
            _ = self.article_dates.nonexistent_attribute

    def test_sub_article_dates(self):
        nodes = self.xmltree.xpath(". | .//sub-article")
        self.assertEqual(
            ["15", "01", "01"],
            [FulltextDates(node).article_date["day"] for node in nodes],
        )
        self.assertIsNone(FulltextDates(nodes[1]).collection_date)


class TestFulltextDates(unittest.TestCase):
    """Testes originais da classe FulltextDates"""
    
    def setUp(self):
        self.article_xml = """
        <article article-type="research-article" xml:lang="pt">
            <front>
                <article-meta>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>01</month>
                        <day>15</day>
                    </pub-date>
                    <pub-date date-type="collection">
                        <year>2024</year>
                        <month>03</month>
                    </pub-date>
                    <history>
                        <date date-type="received">
                            <year>2023</year>
                            <month>12</month>
                            <day>01</day>
                        </date>
                        <date date-type="accepted">
                            <year>2024</year>
                            <month>01</month>
                            <day>10</day>
                        </date>
                    </history>
                </article-meta>
            </front>
            <sub-article article-type="translation" id="en" xml:lang="en">
                <front-stub>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>02</month>
                        <day>01</day>
                    </pub-date>
                </front-stub>
            </sub-article>
            <sub-article article-type="translation" id="es" xml:lang="es">
                <front-stub>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>02</month>
                        <day>15</day>
                    </pub-date>
                </front-stub>
            </sub-article>
            <sub-article article-type="reviewer-report" id="s01pt" xml:lang="pt">
                <front-stub>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>03</month>
                        <day>01</day>
                    </pub-date>
                    <history>
                        <date date-type="received">
                            <year>2024</year>
                            <month>11</month>
                            <day>20</day>
                        </date>
                    </history>
                </front-stub>
            </sub-article>
        </article>
        """
        self.xmltree = etree.fromstring(self.article_xml)
        self.fulltext_dates = FulltextDates(self.xmltree.find("."))

    def test_sub_articles(self):
        sub_articles = [FulltextDates(node) for node in self.fulltext_dates.sub_articles]
        self.assertEqual(
            [("en", "translation", "02"), ("es", "translation", "02"), ("s01pt", "reviewer-report", "03")],
            [(item.id, item.article_type, item.article_date["month"]) for item in sub_articles],
        )
        self.assertEqual("research-article", sub_articles[0].original_article_type)
        self.assertEqual({}, sub_articles[0].history_dates_dict)
        self.assertEqual(["received"], list(sub_articles[2].history_dates_dict))

    def test_history_dates(self):
        history = self.fulltext_dates.history_dates_dict
        self.assertEqual(["received", "accepted"], list(history))
        self.assertEqual(("2023", "12", "01"), tuple(history["received"][k] for k in ("year", "month", "day")))
        self.assertEqual(("2024", "01", "10"), tuple(history["accepted"][k] for k in ("year", "month", "day")))
        self.assertEqual(list(history.values()), self.fulltext_dates.history_dates)
        self.assertEqual(["received", "accepted"], self.fulltext_dates.date_types_ordered_by_date)

    def test_pub_dates(self):
        self.assertEqual(
            [("collection", "2024-03"), ("pub", "2024-01-15")],
            [(item["type"], item["display"]) for item in self.fulltext_dates.pub_dates],
        )
        self.assertEqual(["pub", "collection"], [item.type for item in self.fulltext_dates.pub_date_models])

    def test_get_peer_reviewed_stats_complete(self):
        """Testa get_peer_reviewed_stats com todas as datas"""
        stats = self.fulltext_dates.get_peer_reviewed_stats()
        
        self.assertEqual(stats["received_date"], date(2023, 12, 1))
        self.assertEqual(stats["accepted_date"], date(2024, 1, 10))
        self.assertEqual(stats["published_date"], date(2024, 1, 15))
        self.assertEqual(stats["days_from_received_to_accepted"], 40)
        self.assertEqual(stats["days_from_accepted_to_published"], 5)
        self.assertEqual(stats["days_from_received_to_published"], 45)
        self.assertFalse(stats.get("estimated_days_from_received_to_accepted", False))
        self.assertFalse(stats.get("estimated_days_from_accepted_to_published", False))
        self.assertFalse(stats.get("estimated_days_from_received_to_published", False))

    def test_get_peer_reviewed_stats_with_estimated_dates(self):
        """Testa get_peer_reviewed_stats com datas estimadas"""
        # Cria XML com datas parciais que precisarão de estimativa
        xml_with_partial_dates = """
        <article>
            <front>
                <article-meta>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>01</month>
                    </pub-date>
                    <history>
                        <date date-type="received">
                            <year>2023</year>
                            <month>12</month>
                        </date>
                        <date date-type="accepted">
                            <year>2024</year>
                            <month>01</month>
                            <day>10</day>
                        </date>
                    </history>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_with_partial_dates)
        fulltext = FulltextDates(xmltree.find("."))
        stats = fulltext.get_peer_reviewed_stats()
        
        # Verifica que as datas estimadas foram marcadas
        self.assertTrue(stats["estimated_days_from_received_to_accepted"])
        self.assertTrue(stats["estimated_days_from_accepted_to_published"])
        self.assertTrue(stats["estimated_days_from_received_to_published"])

    def test_get_peer_reviewed_stats_missing_dates(self):
        """Testa get_peer_reviewed_stats com datas faltando"""
        xml_no_history = """
        <article>
            <front>
                <article-meta>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>01</month>
                        <day>15</day>
                    </pub-date>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_no_history)
        fulltext = FulltextDates(xmltree.find("."))
        stats = fulltext.get_peer_reviewed_stats()
        
        self.assertIsNone(stats["received_date"])
        self.assertIsNone(stats["accepted_date"])
        self.assertEqual(stats["published_date"], date(2024, 1, 15))
        self.assertIsNone(stats["days_from_received_to_accepted"])
        self.assertIsNone(stats["days_from_accepted_to_published"])
        self.assertIsNone(stats["days_from_received_to_published"])

    def test_get_peer_reviewed_stats_custom_defaults(self):
        """Testa get_peer_reviewed_stats com valores padrão customizados"""
        xml_with_partial = """
        <article>
            <front>
                <article-meta>
                    <history>
                        <date date-type="received">
                            <year>2023</year>
                        </date>
                    </history>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_with_partial)
        fulltext = FulltextDates(xmltree.find("."))
        stats = fulltext.get_peer_reviewed_stats(default_month=12, default_day=31)
        
        # Verifica que os valores padrão foram aplicados
        self.assertEqual(stats["received_date"], date(2023, 12, 31))
        self.assertTrue(stats.get("estimated_days_from_received_to_accepted") or 
                       stats.get("estimated_days_from_received_to_accepted") is None)


class TestGetDays(unittest.TestCase):
    """Testes para a função get_days"""
    
    def test_valid_dates(self):
        """Testa cálculo com datas válidas"""
        start = date(2024, 1, 1)
        end = date(2024, 1, 10)
        result = get_days(start, end)
        self.assertEqual(result, 9)
    
    def test_same_date(self):
        """Testa quando as datas são iguais"""
        start = date(2024, 1, 1)
        end = date(2024, 1, 1)
        result = get_days(start, end)
        self.assertEqual(result, 0)
    
    def test_negative_days(self):
        """Testa quando a data final é anterior à inicial"""
        start = date(2024, 1, 10)
        end = date(2024, 1, 1)
        result = get_days(start, end)
        self.assertEqual(result, -9)
    
    def test_none_start_date(self):
        """Testa com data inicial None"""
        end = date(2024, 1, 10)
        result = get_days(None, end)
        self.assertIsNone(result)
    
    def test_none_end_date(self):
        """Testa com data final None"""
        start = date(2024, 1, 1)
        result = get_days(start, None)
        self.assertIsNone(result)
    
    def test_both_none(self):
        """Testa com ambas as datas None"""
        result = get_days(None, None)
        self.assertIsNone(result)
    
    def test_invalid_types(self):
        """Testa com tipos inválidos"""
        result = get_days("2024-01-01", "2024-01-10")
        self.assertIsNone(result)
    
    def test_year_difference(self):
        """Testa cálculo com diferença de anos"""
        start = date(2023, 12, 31)
        end = date(2024, 1, 1)
        result = get_days(start, end)
        self.assertEqual(result, 1)
    
    def test_leap_year(self):
        """Testa cálculo incluindo ano bissexto"""
        start = date(2024, 2, 28)
        end = date(2024, 3, 1)
        result = get_days(start, end)
        self.assertEqual(result, 2)  # 2024 é bissexto
        
        start = date(2023, 2, 28)
        end = date(2023, 3, 1)
        result = get_days(start, end)
        self.assertEqual(result, 1)  # 2023 não é bissexto


class TestPreprintDate(unittest.TestCase):
    """Testes para a data de preprint (history_date_models)"""
    
    def test_preprint_date_exists(self):
        """Testa quando preprint_date existe no XML"""
        xml_with_preprint = """
        <article>
            <front>
                <article-meta>
                    <history>
                        <date date-type="preprint">
                            <year>2023</year>
                            <month>10</month>
                            <day>15</day>
                        </date>
                        <date date-type="received">
                            <year>2023</year>
                            <month>11</month>
                            <day>01</day>
                        </date>
                    </history>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_with_preprint)
        fulltext = FulltextDates(xmltree.find("."))
        
        preprint = next((d for d in fulltext.history_date_models if d.type == "preprint"), None)
        self.assertIsNotNone(preprint)
        self.assertIsInstance(preprint, Date)
        self.assertEqual(preprint.year, "2023")
        self.assertEqual(preprint.month, "10")
        self.assertEqual(preprint.day, "15")
        self.assertEqual(preprint.type, "preprint")
    
    def test_preprint_date_not_exists(self):
        """Testa quando preprint_date não existe no XML"""
        xml_without_preprint = """
        <article>
            <front>
                <article-meta>
                    <history>
                        <date date-type="received">
                            <year>2023</year>
                            <month>11</month>
                            <day>01</day>
                        </date>
                    </history>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_without_preprint)
        fulltext = FulltextDates(xmltree.find("."))
        
        preprint = next((d for d in fulltext.history_date_models if d.type == "preprint"), None)
        self.assertIsNone(preprint)
    
    def test_preprint_date_partial(self):
        """Testa preprint_date com data parcial (sem dia)"""
        xml_with_partial_preprint = """
        <article>
            <front>
                <article-meta>
                    <history>
                        <date date-type="preprint">
                            <year>2023</year>
                            <month>10</month>
                        </date>
                    </history>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_with_partial_preprint)
        fulltext = FulltextDates(xmltree.find("."))
        
        preprint = next((d for d in fulltext.history_date_models if d.type == "preprint"), None)
        self.assertIsNotNone(preprint)
        self.assertEqual(preprint.year, "2023")
        self.assertEqual(preprint.month, "10")
        self.assertIsNone(preprint.day)
        
        # Testa estimativa de data
        estimated = preprint.get_date()["date"]
        self.assertEqual(estimated, date(2023, 10, 15))  # usa default_day=15
    
    def test_multiple_preprint_dates(self):
        """Testa comportamento quando há múltiplas datas de preprint (deve pegar a primeira)"""
        xml_with_multiple_preprints = """
        <article>
            <front>
                <article-meta>
                    <history>
                        <date date-type="preprint">
                            <year>2023</year>
                            <month>08</month>
                            <day>20</day>
                        </date>
                        <date date-type="preprint">
                            <year>2023</year>
                            <month>09</month>
                            <day>10</day>
                        </date>
                    </history>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_with_multiple_preprints)
        fulltext = FulltextDates(xmltree.find("."))
        
        preprint = next((d for d in fulltext.history_date_models if d.type == "preprint"), None)
        self.assertIsNotNone(preprint)
        # Deve pegar a primeira ocorrência
        self.assertEqual(preprint.year, "2023")
        self.assertEqual(preprint.month, "08")
        self.assertEqual(preprint.day, "20")
        # get_peer_reviewed_stats também usa a primeira
        self.assertEqual(date(2023, 8, 20), fulltext.get_peer_reviewed_stats()["preprint_date"])


class TestGetPeerReviewedStatsWithPreprint(unittest.TestCase):
    """Testes para get_peer_reviewed_stats incluindo cenários com preprint"""
    
    def test_complete_peer_review_cycle_with_preprint(self):
        """Testa ciclo completo de revisão incluindo preprint"""
        xml_complete = """
        <article>
            <front>
                <article-meta>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>01</month>
                        <day>15</day>
                    </pub-date>
                    <history>
                        <date date-type="preprint">
                            <year>2023</year>
                            <month>09</month>
                            <day>01</day>
                        </date>
                        <date date-type="received">
                            <year>2023</year>
                            <month>11</month>
                            <day>01</day>
                        </date>
                        <date date-type="accepted">
                            <year>2024</year>
                            <month>01</month>
                            <day>10</day>
                        </date>
                    </history>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_complete)
        fulltext = FulltextDates(xmltree.find("."))
        stats = fulltext.get_peer_reviewed_stats()
        
        # Verifica todas as datas
        self.assertEqual(stats["preprint_date"], date(2023, 9, 1))
        self.assertEqual(stats["received_date"], date(2023, 11, 1))
        self.assertEqual(stats["accepted_date"], date(2024, 1, 10))
        self.assertEqual(stats["published_date"], date(2024, 1, 15))
        
        # Verifica intervalos com preprint
        self.assertEqual(stats["days_from_preprint_to_received"], 61)  # Sep 1 to Nov 1
        self.assertEqual(stats["days_from_preprint_to_published"], 136)  # Sep 1 to Jan 15
        
        # Verifica intervalos tradicionais
        self.assertEqual(stats["days_from_received_to_accepted"], 70)  # Nov 1 to Jan 10
        self.assertEqual(stats["days_from_accepted_to_published"], 5)   # Jan 10 to Jan 15
        self.assertEqual(stats["days_from_received_to_published"], 75)  # Nov 1 to Jan 15
        
        # Verifica que não há estimativas
        self.assertFalse(stats.get("estimated_days_from_preprint_to_received", False))
        self.assertFalse(stats.get("estimated_days_from_preprint_to_published", False))
        self.assertFalse(stats.get("estimated_days_from_received_to_accepted", False))
    
    def test_preprint_with_estimated_dates(self):
        """Testa preprint com datas estimadas"""
        xml_partial = """
        <article>
            <front>
                <article-meta>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>02</month>
                    </pub-date>
                    <history>
                        <date date-type="preprint">
                            <year>2023</year>
                            <month>09</month>
                        </date>
                        <date date-type="received">
                            <year>2023</year>
                            <month>11</month>
                            <day>01</day>
                        </date>
                    </history>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_partial)
        fulltext = FulltextDates(xmltree.find("."))
        stats = fulltext.get_peer_reviewed_stats()
        
        # Verifica datas com estimativa
        self.assertEqual(stats["preprint_date"], date(2023, 9, 15))  # usa default_day=15
        self.assertEqual(stats["received_date"], date(2023, 11, 1))
        self.assertEqual(stats["published_date"], date(2024, 2, 15))  # usa default_day=15
        
        # Verifica flags de estimativa para preprint
        self.assertTrue(stats["estimated_days_from_preprint_to_received"])
        self.assertTrue(stats["estimated_days_from_preprint_to_published"])
        self.assertTrue(stats["estimated_days_from_received_to_published"])
    
    def test_only_preprint_and_published(self):
        """Testa cenário com apenas preprint e data de publicação"""
        xml_minimal = """
        <article>
            <front>
                <article-meta>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>03</month>
                        <day>01</day>
                    </pub-date>
                    <history>
                        <date date-type="preprint">
                            <year>2023</year>
                            <month>12</month>
                            <day>15</day>
                        </date>
                    </history>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_minimal)
        fulltext = FulltextDates(xmltree.find("."))
        stats = fulltext.get_peer_reviewed_stats()
        
        # Verifica datas disponíveis
        self.assertEqual(stats["preprint_date"], date(2023, 12, 15))
        self.assertIsNone(stats["received_date"])
        self.assertIsNone(stats["accepted_date"])
        self.assertEqual(stats["published_date"], date(2024, 3, 1))
        
        # Verifica intervalos
        self.assertIsNone(stats["days_from_preprint_to_received"])
        self.assertEqual(stats["days_from_preprint_to_published"], 77)  # Dec 15 to Mar 1, inclui ano bissexto
        self.assertIsNone(stats["days_from_received_to_accepted"])
        self.assertIsNone(stats["days_from_received_to_published"])
    
    def test_custom_defaults_with_preprint(self):
        """Testa valores padrão customizados com preprint"""
        xml_year_only = """
        <article>
            <front>
                <article-meta>
                    <history>
                        <date date-type="preprint">
                            <year>2023</year>
                        </date>
                        <date date-type="received">
                            <year>2024</year>
                        </date>
                    </history>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_year_only)
        fulltext = FulltextDates(xmltree.find("."))
        stats = fulltext.get_peer_reviewed_stats(default_month=12, default_day=31)
        
        # Verifica que os defaults foram aplicados
        self.assertEqual(stats["preprint_date"], date(2023, 12, 31))
        self.assertEqual(stats["received_date"], date(2024, 12, 31))
        
        # Verifica intervalo com datas estimadas
        self.assertEqual(stats["days_from_preprint_to_received"], 366)  # 2023-12-31 to 2024-12-31, inclui ano bissexto
        self.assertTrue(stats["estimated_days_from_preprint_to_received"])
    
    def test_serialize_dates_with_preprint(self):
        """Testa serialização de datas incluindo preprint"""
        xml_for_serialization = """
        <article>
            <front>
                <article-meta>
                    <pub-date date-type="pub">
                        <year>2024</year>
                        <month>01</month>
                        <day>20</day>
                    </pub-date>
                    <history>
                        <date date-type="preprint">
                            <year>2023</year>
                            <month>10</month>
                            <day>05</day>
                        </date>
                        <date date-type="received">
                            <year>2023</year>
                            <month>11</month>
                            <day>15</day>
                        </date>
                        <date date-type="accepted">
                            <year>2024</year>
                            <month>01</month>
                            <day>12</day>
                        </date>
                    </history>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_for_serialization)
        fulltext = FulltextDates(xmltree.find("."))
        stats = fulltext.get_peer_reviewed_stats(serialize_dates=True)
        
        # Verifica que as datas foram serializadas como strings ISO
        self.assertEqual(stats["preprint_date"], "2023-10-05")
        self.assertEqual(stats["received_date"], "2023-11-15")
        self.assertEqual(stats["accepted_date"], "2024-01-12")
        self.assertEqual(stats["published_date"], "2024-01-20")
        
        # Intervalos continuam como inteiros
        self.assertIsInstance(stats["days_from_preprint_to_received"], int)
        self.assertEqual(stats["days_from_preprint_to_received"], 41)
    
    def test_negative_intervals_with_preprint(self):
        """Testa cenário com intervalos negativos (datas fora de ordem)"""
        xml_out_of_order = """
        <article>
            <front>
                <article-meta>
                    <pub-date date-type="pub">
                        <year>2023</year>
                        <month>06</month>
                        <day>01</day>
                    </pub-date>
                    <history>
                        <date date-type="preprint">
                            <year>2023</year>
                            <month>12</month>
                            <day>01</day>
                        </date>
                        <date date-type="received">
                            <year>2023</year>
                            <month>11</month>
                            <day>01</day>
                        </date>
                    </history>
                </article-meta>
            </front>
        </article>
        """
        xmltree = etree.fromstring(xml_out_of_order)
        fulltext = FulltextDates(xmltree.find("."))
        stats = fulltext.get_peer_reviewed_stats()
        
        # Verifica intervalos negativos
        self.assertEqual(stats["days_from_preprint_to_received"], -30)  # Dec 1 to Nov 1 (backward)
        self.assertEqual(stats["days_from_preprint_to_published"], -183)  # Dec 1 to Jun 1 (backward)
        self.assertEqual(stats["days_from_received_to_published"], -153)  # Nov 1 to Jun 1 (backward)


if __name__ == '__main__':
    unittest.main()

class TestArticleDatesAppContract(unittest.TestCase):
    """O que core e scms-upload usam de ArticleDates."""

    def setUp(self):
        self.xmltree = etree.fromstring(
            """<article article-type="research-article" xml:lang="en"><front><article-meta>
            <pub-date date-type="pub"><day>20</day><month>03</month><year>2024</year></pub-date>
            <pub-date date-type="collection"><year>2024</year></pub-date>
            <history>
                <date date-type="preprint"><day>01</day><month>09</month><year>2023</year></date>
                <date date-type="received"><day>01</day><month>10</month><year>2023</year></date>
                <date date-type="accepted"><month>02</month><year>2024</year></date>
            </history>
            </article-meta></front></article>"""
        )

    def test_get_peer_reviewed_stats_serialized_whole_dict(self):
        stats = ArticleDates(xmltree=self.xmltree).get_peer_reviewed_stats(serialize_dates=True)
        self.assertEqual(
            {
                "preprint_date": "2023-09-01",
                "received_date": "2023-10-01",
                "accepted_date": "2024-02-15",
                "published_date": "2024-03-20",
                "days_from_preprint_to_received": 30,
                "estimated_days_from_preprint_to_received": None,
                "days_from_received_to_accepted": 137,
                "estimated_days_from_received_to_accepted": True,
                "days_from_accepted_to_published": 34,
                "estimated_days_from_accepted_to_published": True,
                "days_from_preprint_to_published": 201,
                "estimated_days_from_preprint_to_published": None,
                "days_from_received_to_published": 171,
                "estimated_days_from_received_to_published": None,
            },
            stats,
        )

    def test_get_peer_reviewed_stats_without_dates(self):
        stats = ArticleDates(xmltree=etree.fromstring("<article/>")).get_peer_reviewed_stats(
            serialize_dates=True
        )
        self.assertEqual(14, len(stats))
        self.assertEqual({None}, set(stats.values()))

    def test_article_date_and_collection_date(self):
        dates = ArticleDates(self.xmltree)
        self.assertEqual(
            ("20", "03", "2024"), tuple(dates.article_date.get(k) for k in ("day", "month", "year"))
        )
        self.assertEqual(
            (None, None, "2024"), tuple(dates.collection_date.get(k) for k in ("day", "month", "year"))
        )
        self.assertEqual("2024", dates.collection_date["year"])

    def test_article_date_and_collection_date_absent(self):
        dates = ArticleDates(etree.fromstring("<article><front><article-meta/></front></article>"))
        self.assertIsNone(dates.article_date)
        self.assertIsNone(dates.collection_date)
