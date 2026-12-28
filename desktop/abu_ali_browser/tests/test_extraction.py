import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import unittest

from desktop.abu_ali_browser.data_extraction.extractors import extract_links, extract_tables
from desktop.abu_ali_browser.data_extraction.structured import tables_to_records, wrap

TABLE_HTML = """<table><tr><th>المدينة</th><th>الإيراد</th></tr>
<tr><td>الرياض</td><td>50000</td></tr>
<tr><td>جدة</td><td>32000</td></tr></table>"""

LINK_HTML = """<a href="/rooms">الغرف</a> <a href="https://example.com/x">رابط</a>"""


class TestExtraction(unittest.TestCase):
    def test_tables_parsed(self):
        tables = extract_tables(TABLE_HTML)
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0][1], ["الرياض", "50000"])

    def test_records_with_headers(self):
        records = tables_to_records(extract_tables(TABLE_HTML)[0])
        self.assertEqual(records[0]["المدينة"], "الرياض")
        self.assertEqual(records[1]["الإيراد"], "32000")

    def test_links_resolved_against_base(self):
        links = extract_links(LINK_HTML, base_url="https://hotel.example.sa/")
        hrefs = [link["href"] for link in links]
        self.assertIn("https://hotel.example.sa/rooms", hrefs)

    def test_provenance(self):
        result = wrap([{"a": 1}], "https://x.example/p", "table_parse")
        payload = result.to_dict()
        self.assertEqual(payload["source_url"], "https://x.example/p")
        self.assertEqual(payload["method"], "table_parse")
        self.assertIn("extracted_at", payload)


if __name__ == "__main__":
    unittest.main()
