import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest

from app.documents.classification import classify
from app.documents.upload_validation import validate_upload
from app.documents.xml_parser import parse_xml


class TestDocumentParsing(unittest.TestCase):
    def test_executable_rejected(self):
        self.assertTrue(validate_upload("evil.exe", b"MZ...."))

    def test_fake_pdf_rejected(self):
        self.assertTrue(validate_upload("x.pdf", b"not a pdf"))

    def test_real_pdf_header_accepted(self):
        self.assertEqual(validate_upload("x.pdf", b"%PDF-1.7 body"), [])

    def test_xxe_blocked(self):
        with self.assertRaises(ValueError):
            parse_xml(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e "boom">]><x>&e;</x>')

    def test_simple_xml(self):
        data = parse_xml(b"<inv><no>1</no></inv>")
        self.assertEqual(data["no"]["_text"], "1")

    def test_classification(self):
        self.assertEqual(classify("statement.pdf", "Bank Statement October"), "bank_statement")
        self.assertEqual(classify("random.bin", "nothing here"), "other")


if __name__ == "__main__":
    unittest.main()
