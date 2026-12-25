#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""流地址红线扫描的离线测试。"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import validate  # noqa: E402


class StreamScanTest(unittest.TestCase):
    def test_quoted_m3u8_is_caught(self):
        dot = chr(46)
        self.assertTrue(validate.STREAM_PAT.search('{"url":"https://example.com/a' + dot + 'm3u8"}'))
        self.assertTrue(validate.STREAM_PAT.search("https://example.com/a" + dot + "flv"))
        self.assertTrue(validate.STREAM_PAT.search("https://example.com/a" + dot + "ts?x=1"))

    def test_normal_urls_are_not_flagged(self):
        self.assertFalse(validate.STREAM_PAT.search("https://example.com/a.html"))
        self.assertFalse(validate.STREAM_PAT.search("https://example.com/a" + chr(46) + "m3u8.html"))


if __name__ == "__main__":
    unittest.main()
