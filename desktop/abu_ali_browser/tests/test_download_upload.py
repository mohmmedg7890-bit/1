import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import tempfile
import unittest
from pathlib import Path

from desktop.abu_ali_browser.download_manager.manager import DownloadManager, sanitize_filename
from desktop.abu_ali_browser.upload_manager.manager import validate_upload


class TestDownloads(unittest.TestCase):
    def test_sanitize_traversal(self):
        self.assertEqual(sanitize_filename("../../etc/passwd"), "passwd")
        self.assertEqual(sanitize_filename(".."), "download")

    def test_confinement_and_register(self):
        with tempfile.TemporaryDirectory() as tmp:
            manager = DownloadManager(root=tmp)
            target = manager.target_path("report.pdf")
            target.write_bytes(b"%PDF-fake")
            self.assertTrue(manager.is_within(target))
            self.assertEqual(manager.validate(target), [])
            record = manager.register(target)
            self.assertEqual(record["size_bytes"], 9)
            outside = Path(tmp) / ".." / "outside.txt"
            self.assertFalse(manager.is_within(outside))


class TestUploads(unittest.TestCase):
    def test_executable_blocked(self):
        self.assertTrue(validate_upload("tool.exe", b"MZ"))
        self.assertTrue(validate_upload("run.sh", b"#!/bin/sh"))

    def test_fake_pdf_rejected(self):
        self.assertTrue(validate_upload("x.pdf", b"not a pdf"))

    def test_real_pdf_header_ok(self):
        self.assertEqual(validate_upload("x.pdf", b"%PDF-1.7 body"), [])


if __name__ == "__main__":
    unittest.main()
