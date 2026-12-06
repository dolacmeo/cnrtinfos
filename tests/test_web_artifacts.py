#!/usr/bin/env python3
"""Web 产物一致性测试：分媒体数据、台标索引、样式表、脚本。

只读 dist/ 与 images/，不重建；重建可复现性由 scripts/build_web.py --check 负责。
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
IMAGES = ROOT / "images"

WEB_JSON = ["tv.json", "radio.json", "logos-tv.json", "logos-radio.json"]
URL_RE = re.compile(r'url\("([^"]+)"\)')


def load(name: str):
    return json.loads((DIST / name).read_text(encoding="utf-8"))


class WebArtifactsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        missing = [n for n in WEB_JSON if not (DIST / n).exists()]
        if missing:
            raise unittest.SkipTest("缺少 Web 产物 %s，先跑 python scripts/build_web.py" % missing)
        cls.tv = load("tv.json")
        cls.radio = load("radio.json")
        cls.logos_tv = load("logos-tv.json")
        cls.logos_radio = load("logos-radio.json")
        cls.css = (DIST / "cnrtinfos.css").read_text(encoding="utf-8")

    def test_split_by_media_type(self):
        self.assertTrue(all(c["mediaType"] == "tv" for c in self.tv["channels"]))
        self.assertTrue(all(c["mediaType"] == "radio" for c in self.radio["channels"]))
        self.assertEqual(self.tv["stats"]["channels"], len(self.tv["channels"]))
        self.assertEqual(self.radio["stats"]["channels"], len(self.radio["channels"]))

    def test_split_matches_full_export(self):
        full = load("cnrtinfos.json")
        merged = {c["number"]: c for c in full["channels"]}
        split = {c["number"]: c for c in self.tv["channels"] + self.radio["channels"]}
        self.assertEqual(set(merged), set(split))
        for number, channel in split.items():
            self.assertEqual(channel, merged[number], number)

    def test_logo_index_matches_channels(self):
        for media, doc in (("tv", self.logos_tv), ("radio", self.logos_radio)):
            channels = {c["number"] for c in (self.tv if media == "tv" else self.radio)["channels"]}
            logos = set(doc["logos"])
            missing = set(doc["missing"])
            self.assertEqual(channels, logos | missing)
            self.assertFalse(logos & missing)
            self.assertEqual(doc["stats"]["withLogo"], len(logos))
            self.assertEqual(doc["stats"]["missing"], len(missing))

    def test_logo_paths_exist(self):
        for doc in (self.logos_tv, self.logos_radio):
            for number, item in doc["logos"].items():
                for key in ("raw", "x256"):
                    if key in item:
                        self.assertTrue((ROOT / item[key]).is_file(), "%s %s" % (number, key))
                if "sprite" in item:
                    group = doc["sprite"]["groups"][item["sprite"]["group"]]
                    self.assertTrue((ROOT / group["file"]).is_file(), number)

    def test_css_rules_and_assets(self):
        numbers = set(self.logos_tv["logos"]) | set(self.logos_radio["logos"])
        rules = set(re.findall(r"\.cnrt-ch-(\d{10})\{", self.css))
        self.assertEqual(numbers, rules)
        missing = []
        for url in set(URL_RE.findall(self.css)):
            if url.startswith("data:"):
                continue
            path = (DIST / url).resolve()
            if not path.is_file():
                missing.append(url)
        self.assertEqual([], missing)
        self.assertEqual(self.css.count("{"), self.css.count("}"))

    def test_placeholder_rules_present(self):
        for rule in (".cnrt-logo--empty", ".cnrt-logo--empty-tv", ".cnrt-logo--empty-radio",
                     ".cnrt-logo--file", ".cnrt-logo--x256"):
            self.assertIn(rule, self.css)

    def test_script_ships(self):
        script = (DIST / "cnrtinfos.js").read_text(encoding="utf-8")
        for token in ("CNRTINFOS", "data-cnrt-logo", "data-cnrt-channel", "tv.json", "radio.json"):
            self.assertIn(token, script)


if __name__ == "__main__":
    unittest.main()
