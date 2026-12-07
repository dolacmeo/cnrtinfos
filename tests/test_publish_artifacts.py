#!/usr/bin/env python3
"""发布产物一致性测试：dist/devices.json 与 dist/websites.json（只读，不重建）。

重建可复现性由 scripts/build.py --check 负责；这里查产物与真源/图标文件的一致性与稳定文件名。
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
DATA = ROOT / "data"

REQUIRED_FILES = [
    "cnrtinfos.json", "channels.min.json", "schema.json",
    "tv.json", "radio.json", "logos-tv.json", "logos-radio.json",
    "devices.json", "websites.json",
    "cnrtinfos.css", "cnrtinfos.js", "cnrtinfos.min.css", "cnrtinfos.min.js",
]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


class PublishArtifactsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        missing = [name for name in REQUIRED_FILES if not (DIST / name).is_file()]
        if missing:
            raise unittest.SkipTest("缺少产物 %s，先跑 python scripts/build.py" % missing)
        cls.devices = load(DIST / "devices.json")
        cls.websites = load(DIST / "websites.json")
        cls.schema = load(DIST / "schema.json")

    def test_stable_artifact_files(self):
        # decisions.md §9：dist/ 文件名与路径稳定，只增不改
        for name in REQUIRED_FILES:
            self.assertTrue((DIST / name).is_file(), name)

    def test_schema_identifiers_stable(self):
        self.assertEqual("cnrtinfos/v1", load(DIST / "cnrtinfos.json")["schema"])
        self.assertEqual("cnrtinfos/channel-set/v1", load(DIST / "tv.json")["schema"])
        self.assertEqual("cnrtinfos/logos/v1", load(DIST / "logos-tv.json")["schema"])
        self.assertEqual("cnrtinfos/devices/v1", self.devices["schema"])
        self.assertEqual("cnrtinfos/devices/models/v1", self.devices["detail"]["schema"])
        self.assertEqual("cnrtinfos/websites/v1", self.websites["schema"])

    def test_schema_definitions_present(self):
        definitions = self.schema.get("definitions") or {}
        self.assertIn("devices", definitions)
        self.assertIn("websites", definitions)

    def test_devices_match_sources(self):
        brands = load(DATA / "devices" / "brands.json")
        models = load(DATA / "devices" / "models.json")
        self.assertEqual(len(brands["brands"]), len(self.devices["brands"]))
        self.assertEqual(len(brands["models"]), len(self.devices["models"]))
        self.assertEqual(len(models["models"]), len(self.devices["detail"]["models"]))
        self.assertEqual(self.devices["generatedAt"], load(DIST / "cnrtinfos.json")["generatedAt"])

    def test_devices_logos_and_images_exist(self):
        for brand in self.devices["brands"]:
            logo = brand.get("logo")
            if logo:
                self.assertTrue((ROOT / logo).is_file(), logo)
        for model in self.devices["detail"]["models"]:
            for image in model.get("images") or []:
                self.assertTrue((ROOT / image["path"]).is_file(), image["path"])

    def test_devices_references_valid(self):
        codes = {brand["code"] for brand in self.devices["brands"]}
        for model in self.devices["models"]:
            self.assertIn(model["brand"], codes, model["id"])
        detail_codes = {brand["code"] for brand in self.devices["detail"]["brands"]}
        for model in self.devices["detail"]["models"]:
            self.assertIn(model["brand"], detail_codes, model["id"])

    def test_websites_match_sources(self):
        sites = load(DATA / "websites" / "websites.json")["sites"]
        self.assertEqual(len(sites), len(self.websites["sites"]))
        self.assertEqual(len(sites), self.websites["stats"]["sites"])
        ids = [site["id"] for site in self.websites["sites"]]
        domains = [site["domain"] for site in self.websites["sites"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(domains), len(set(domains)))

    def test_websites_logos_exist(self):
        for site in self.websites["sites"]:
            logo = site.get("logo")
            self.assertTrue(logo, site["id"])
            self.assertTrue((ROOT / logo).is_file(), logo)
            self.assertEqual(site.get("logoFormat"), Path(logo).suffix.lower().lstrip("."))

    def test_schema_validates_artifacts(self):
        try:
            import jsonschema
        except ModuleNotFoundError:
            self.skipTest("未安装 jsonschema")
        for key, doc in (("devices", self.devices), ("websites", self.websites)):
            jsonschema.validate(doc, self.schema["definitions"][key])


if __name__ == "__main__":
    unittest.main()
