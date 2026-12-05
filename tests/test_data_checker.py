import csv
import glob
import os
import tempfile
import unittest

from packtools.data_checker import XMLDataChecker


XML = """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) Journal Publishing DTD v1.1 20151215//EN" "https://jats.nlm.nih.gov/publishing/1.1/JATS-journalpublishing1.dtd">
<article xmlns:xlink="http://www.w3.org/1999/xlink" dtd-version="1.1" specific-use="sps-1.9" article-type="research-article" xml:lang="en">
<front><article-meta><title-group><article-title>T</article-title></title-group></article-meta></front>
<body><sec><p>Itens:</p>
<list>
<list-item><p>um</p></list-item>
</list></sec></body>
</article>
"""


class XMLDataCheckerCSVTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.xml_path = os.path.join(self.dir.name, "a.xml")
        with open(self.xml_path, "w") as fp:
            fp.write(XML)

    def tearDown(self):
        self.dir.cleanup()

    def _list_rows(self, csv_path):
        with open(csv_path, newline="") as fp:
            return [row for row in csv.DictReader(fp) if row["context"] == "list"]

    def test_report_has_location_title_and_message(self):
        csv_path = os.path.join(self.dir.name, "errors.csv")
        checker = XMLDataChecker(
            csv_path, os.path.join(self.dir.name, "exceptions.jsonl"), self.xml_path
        )
        checker.validate({}, csv_per_xml=False)

        rows = self._list_rows(csv_path)
        row = [r for r in rows if r["title"] == "@list-type presence"][0]
        self.assertEqual(self.xml_path, row["xml"])
        self.assertEqual("CRITICAL", row["response"])
        # linha do arquivo, contando a declaração e o DOCTYPE
        self.assertEqual("6", row["line"])
        self.assertEqual("/article/body/sec/list", row["xpath"])
        self.assertEqual("<list>", row["element"])
        self.assertEqual(
            "Line 6: <list> does not have the attribute @list-type", row["message"]
        )
        self.assertIn("list-type", row["advice"])

    def test_csv_per_xml_has_same_columns_without_file_path(self):
        checker = XMLDataChecker(
            os.path.join(self.dir.name, "errors.csv"),
            os.path.join(self.dir.name, "exceptions.jsonl"),
            self.xml_path,
        )
        checker.validate({}, csv_per_xml=True)

        csv_path = glob.glob(os.path.join(self.dir.name, "a.xml.csv"))[0]
        with open(csv_path, newline="") as fp:
            header = next(csv.reader(fp))
        self.assertEqual(
            ["response", "context", "line", "xpath", "element", "title",
             "message", "advice", "detail"],
            header,
        )
        rows = self._list_rows(csv_path)
        self.assertEqual({"6"}, {r["line"] for r in rows})


if __name__ == "__main__":
    unittest.main()
