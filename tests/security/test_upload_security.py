import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""Upload security: executables, faked content types, zip bombs rejected."""
import io
import unittest
import zipfile

from app.documents.upload_validation import validate_upload


def _zip(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name in entries:
            zf.writestr(name, b"x")
    return buf.getvalue()


class TestUploadSecurity(unittest.TestCase):
    def test_executable_rejected(self):
        self.assertTrue(validate_upload("tool.exe", b"MZ"))

    def test_script_rejected(self):
        self.assertTrue(validate_upload("run.sh", b"#!/bin/sh"))

    def test_overstuffed_archive_rejected(self):
        data = _zip([f"f{i}.txt" for i in range(2005)])
        self.assertTrue(validate_upload("book.xlsx", data))


if __name__ == "__main__":
    unittest.main()
