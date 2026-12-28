import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import struct
import tempfile
import unittest

from desktop.abu_ali_browser.visual_analysis.diff import compare_images
from desktop.abu_ali_browser.visual_analysis.screenshot import png_dimensions, save_screenshot


def _png(width=800, height=600):
    return (b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR"
            + struct.pack(">II", width, height) + b"\x08\x06\x00\x00\x00" + b"xxxx")


class TestVisual(unittest.TestCase):
    def test_png_dimensions(self):
        self.assertEqual(png_dimensions(_png(1024, 768)), (1024, 768))
        self.assertEqual(png_dimensions(b"not png"), (None, None))

    def test_save_screenshot_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = save_screenshot(_png(), tmp)
            self.assertEqual((ref.width, ref.height), (800, 600))
            self.assertEqual(ref.size_bytes, len(_png()))

    def test_compare_identical_and_different(self):
        same = compare_images(_png(), _png())
        self.assertTrue(same["identical"])
        self.assertEqual(same["byte_diff_ratio"], 0.0)
        diff = compare_images(_png(), _png(640, 480))
        self.assertFalse(diff["identical"])
        self.assertGreater(diff["byte_diff_ratio"], 0.0)


if __name__ == "__main__":
    unittest.main()
