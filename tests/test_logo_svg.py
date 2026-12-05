#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SVG 直入 raw 与 x256 透明画布规则。"""
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_logos  # noqa: E402

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 80">
<rect width="200" height="80" fill="#e11"/>
</svg>"""


class SvgLogoTest(unittest.TestCase):
    def test_svg_x256_transparent_padding(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "test.svg"
            dst = Path(td) / "test.png"
            src.write_text(SVG, encoding="utf-8")
            self.assertEqual(build_logos.x256_one(src, dst), "ok")
            im = Image.open(dst).convert("RGBA")
            self.assertEqual(im.size, (256, 256))
            self.assertEqual(im.getpixel((0, 0))[3], 0)
            bbox = im.getbbox()
            self.assertIsNotNone(bbox)
            self.assertGreaterEqual(bbox[0], 5)
            self.assertGreaterEqual(bbox[1], 5)
            self.assertLessEqual(bbox[2], 251)
            self.assertLessEqual(bbox[3], 251)
            self.assertGreater(im.getpixel((128, 128))[3], 0)


if __name__ == "__main__":
    unittest.main()
