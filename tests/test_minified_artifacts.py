#!/usr/bin/env python3
"""压缩产物一致性测试：min CSS / JS 与完整版等价，且 JS 语法有效。"""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"


class MinifiedArtifactsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = DIST / "cnrtinfos.css"
        cls.min_css = DIST / "cnrtinfos.min.css"
        cls.js = DIST / "cnrtinfos.js"
        cls.min_js = DIST / "cnrtinfos.min.js"
        if not cls.min_css.exists() or not cls.min_js.exists():
            raise unittest.SkipTest("缺少压缩产物，先跑 python scripts/build_web.py")

    def test_css_rule_count_matches(self):
        full = self.css.read_text(encoding="utf-8")
        mini = self.min_css.read_text(encoding="utf-8")
        self.assertEqual(full.count("{"), mini.count("{"))
        self.assertEqual(full.count("{"), mini.count("}"))

    def test_css_channel_rules_preserved(self):
        full = set(re.findall(r"\.cnrt-ch-(\d{10})\{", self.css.read_text(encoding="utf-8")))
        mini = set(re.findall(r"\.cnrt-ch-(\d{10})\{", self.min_css.read_text(encoding="utf-8")))
        self.assertEqual(full, mini)
        # 期望条数由台标索引现算，避免数据变动后写死常量过期。
        expected = 0
        for name in ("logos-tv.json", "logos-radio.json"):
            doc = json.loads((DIST / name).read_text(encoding="utf-8"))
            expected += len(doc.get("logos") or {})
        self.assertGreater(expected, 0)
        self.assertEqual(expected, len(mini))

    def test_css_image_refs_preserved(self):
        # 只比对 url() 里的图片路径，避开注释文字
        pattern = r"url\([\"']?(\.\./images/[^\"')]+)"
        full = set(re.findall(pattern, self.css.read_text(encoding="utf-8")))
        mini = set(re.findall(pattern, self.min_css.read_text(encoding="utf-8")))
        self.assertEqual(full, mini)
        self.assertGreaterEqual(len(mini), 1800)

    def test_min_is_smaller(self):
        self.assertLess(self.min_css.stat().st_size, self.css.stat().st_size)
        self.assertLess(self.min_js.stat().st_size, self.js.stat().st_size)

    def test_js_syntax_valid(self):
        result = subprocess.run(["node", "--check", str(self.min_js)],
                                capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr[:400])

    def test_js_keeps_public_api(self):
        mini = self.min_js.read_text(encoding="utf-8")
        for token in ("CNRTINFOS", "data-cnrt-logo", "data-cnrt-channel", "tv.json", "radio.json"):
            self.assertIn(token, mini)


if __name__ == "__main__":
    unittest.main()
