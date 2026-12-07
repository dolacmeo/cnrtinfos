#!/usr/bin/env python3
"""文档数字比对（doplayer-fixlist R-1）：README / TODO / docs 里的统计数字必须与 dist 一致。

只读文档与 dist，不重建。数据变了要同步改文档，否则这里失败；改文档前先跑
python scripts/doc_stats.py 看权威数字。
"""
import collections
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def fmt(value: int) -> str:
    return "{:,}".format(value)


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


class DocNumbersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for name in ("cnrtinfos.json", "devices.json", "websites.json"):
            if not (DIST / name).is_file():
                raise unittest.SkipTest("缺少 dist/%s，先跑 python scripts/build.py" % name)
        full = load(DIST / "cnrtinfos.json")
        cls.channels = full["stats"]["channels"]
        cls.tv = full["stats"]["tv"]
        cls.radio = full["stats"]["radio"]
        cls.logos = full["stats"]["logos"]
        cls.logo_missing = cls.channels - cls.logos
        radios = [c for c in full["channels"] if c.get("mediaType") == "radio"]
        with_freq = [c for c in radios if c.get("frequencies")]
        cls.freq_channels = len(with_freq)
        cls.freq_entries = sum(len(c.get("frequencies") or []) for c in radios)
        cls.freq_tiers = collections.Counter(
            (c.get("refs") or {}).get("frequencySourceTier") for c in with_freq)
        cls.freq_missing = len(radios) - len(with_freq)
        devices = load(DIST / "devices.json")
        cls.brands = devices["stats"]["brands"]
        cls.brand_models = devices["stats"]["models"]
        cls.detail_brands = devices["detail"]["stats"]["brands"]
        cls.detail_models = devices["detail"]["stats"]["models"]
        cls.detail_images = devices["detail"]["stats"]["withImages"]
        cls.sites = load(DIST / "websites.json")["stats"]["sites"]
        manifest = load(ROOT / "tools" / "review-data" / "manifest.json")
        cls.review_total = manifest["totals"]["total"]

    def test_readme(self):
        text = read("README.md")
        for fragment in (
            "%s 条频道记录" % fmt(self.channels),
            "台标原始版 %s 张" % fmt(self.logos),
            "广播频率 %s 条，覆盖 %s 个广播频道" % (fmt(self.freq_entries), fmt(self.freq_channels)),
            "%s 个站点" % fmt(self.sites),
        ):
            self.assertIn(fragment, text)

    def test_todo(self):
        text = read("TODO.md")
        for fragment in (
            "| 频道记录 | %s" % fmt(self.channels),
            "| 网站目录 | %s 个站点" % fmt(self.sites),
        ):
            self.assertIn(fragment, text)

    def test_data_model(self):
        text = read("docs/data-model.md")
        for fragment in (
            "%s 个频道 / %s 条" % (fmt(self.freq_channels), fmt(self.freq_entries)),
            "\"channels\": %d" % self.channels,
        ):
            self.assertIn(fragment, text)

    def test_web_assets(self):
        text = read("docs/web-assets.md")
        rate = self.freq_channels * 100.0 / self.radio
        for fragment in (
            "| 频道记录 | %s | %s | %s |" % (fmt(self.tv), fmt(self.radio), fmt(self.channels)),
            "%s / %s = **%.2f%%**" % (fmt(self.freq_channels), fmt(self.radio), rate),
        ):
            self.assertIn(fragment, text)

    def test_logo_spec(self):
        self.assertIn("当前缺口 %s" % fmt(self.logo_missing), read("docs/logo-spec.md"))

    def test_devices_and_sites(self):
        self.assertIn("%s 个品牌 / %s 个机型" % (fmt(self.detail_brands), fmt(self.detail_models)),
                      read("docs/devices-sources.md"))
        self.assertIn("共 %s 个站点" % fmt(self.sites), read("docs/websites.md"))

    def test_review_scope(self):
        self.assertIn("8 个类目 / %s 条" % fmt(self.review_total), read("docs/review.md"))

    def test_guangbomi(self):
        text = read("docs/guangbomi.md")
        self.assertIn("%s 个广播频道有频率（层级 1 %s / 层级 2 %s / 层级 3 %s）"
                      % (fmt(self.freq_channels), fmt(self.freq_tiers[1]),
                         fmt(self.freq_tiers[2]), fmt(self.freq_tiers[3])), text)
        self.assertIn("仍无频率 %s 个" % fmt(self.freq_missing), text)


if __name__ == "__main__":
    unittest.main()
