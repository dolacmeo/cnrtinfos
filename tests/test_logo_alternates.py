#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_logo_alternates 采纳流程的离线测试：全部在临时目录里跑，不碰真实图片与状态。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import apply_logo_alternates  # noqa: E402

PNG_OURS = b"\x89PNG\r\n\x1a\nOURS"
PNG_ALT = b"\x89PNG\r\n\x1a\nCANDIDATE"


class AdoptPicksTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.raw = self.root / "raw"
        self.alt = self.root / "alternates"
        self.raw.mkdir()
        self.alt.mkdir()
        (self.raw / "0000000001.png").write_bytes(PNG_OURS)
        (self.raw / "0000000003.png").write_bytes(PNG_OURS)
        (self.alt / "0000000001--guangbomi.png").write_bytes(PNG_ALT)
        (self.alt / "0000000003--guangbomi.png").write_bytes(PNG_ALT)
        (self.alt / "meta.tsv").write_text(
            "# 测试用候选清单\n"
            "number\tname\tsite\tsourceUrl\toursSize\taltSize\treason\tfetchedAt\n"
            "0000000001\tCCTV-1 综合\tguangbomi\thttps://example.com/a.png\t640x320\t400x400\t候选更大\t2026-12-02\n"
            "0000000003\tCCTV-3 综艺\tguangbomi\thttps://example.com/b.png\t640x320\t400x400\t候选更大\t2026-12-02\n",
            encoding="utf-8",
        )
        (self.root / "channels.json").write_text(json.dumps({
            "channels": [
                {"number": "0000000001", "name": "CCTV-1 综合", "refs": {"logoSource": "https://old/1.png"}},
                {"number": "0000000003", "name": "CCTV-3 综艺", "refs": {}},
            ]
        }, ensure_ascii=False), encoding="utf-8")
        (self.root / "state.json").write_text(json.dumps({
            "schema": "cnrtinfos/review/v1",
            "items": {
                "img:images/channels/raw/0000000001.png": {
                    "state": "replace", "pick": "guangbomi", "by": "t", "at": "2026-12-02 00:00"},
                "img:images/channels/raw/0000000003.png": {
                    "state": "replace", "by": "t", "at": "2026-12-02 00:00"},
            },
        }, ensure_ascii=False), encoding="utf-8")
        self._saved = {k: getattr(apply_logo_alternates, k) for k in ("RAW", "ALT", "META", "CHANNELS", "STATE")}
        apply_logo_alternates.RAW = self.raw
        apply_logo_alternates.ALT = self.alt
        apply_logo_alternates.META = self.alt / "meta.tsv"
        apply_logo_alternates.CHANNELS = self.root / "channels.json"
        apply_logo_alternates.STATE = self.root / "state.json"

    def tearDown(self):
        for k, v in self._saved.items():
            setattr(apply_logo_alternates, k, v)
        self._tmp.cleanup()

    def test_adopt_pick_and_legacy_replace(self):
        result = apply_logo_alternates.adopt_picks(self.root / "state.json", by="tester", regen=False)
        self.assertEqual(result["adopted"], ["0000000001", "0000000003"])
        self.assertEqual(result["skipped"], [])
        self.assertEqual((self.raw / "0000000001.png").read_bytes(), PNG_ALT)
        self.assertFalse((self.alt / "0000000001--guangbomi.png").exists())
        self.assertFalse((self.alt / "0000000003--guangbomi.png").exists())

        meta = (self.alt / "meta.tsv").read_text(encoding="utf-8")
        self.assertIn("number\tname\tsite", meta)
        self.assertNotIn("0000000001\tCCTV-1", meta)
        self.assertNotIn("0000000003\tCCTV-3", meta)

        doc = json.loads((self.root / "channels.json").read_text(encoding="utf-8"))
        by_num = {c["number"]: c for c in doc["channels"]}
        self.assertEqual(by_num["0000000001"]["refs"]["logoSource"], "https://example.com/a.png")
        self.assertEqual(by_num["0000000003"]["refs"]["logoSource"], "https://example.com/b.png")

        state = json.loads((self.root / "state.json").read_text(encoding="utf-8"))
        rec = state["items"]["img:images/channels/raw/0000000001.png"]
        self.assertEqual(rec["state"], "approved")
        self.assertNotIn("pick", rec)
        self.assertIn("采用候选", rec["note"])
        self.assertEqual(rec["by"], "tester")

    def test_ids_filter_keeps_other_pick(self):
        result = apply_logo_alternates.adopt_picks(self.root / "state.json", ids=["0000000003"], regen=False)
        self.assertEqual(result["adopted"], ["0000000003"])
        self.assertEqual((self.raw / "0000000001.png").read_bytes(), PNG_OURS)
        self.assertTrue((self.alt / "0000000001--guangbomi.png").exists())

    def test_missing_candidate_is_skipped(self):
        (self.alt / "0000000001--guangbomi.png").unlink()
        result = apply_logo_alternates.adopt_picks(self.root / "state.json", regen=False)
        self.assertEqual(result["adopted"], ["0000000003"])
        self.assertTrue(any("0000000001" in s for s in result["skipped"]))


if __name__ == "__main__":
    unittest.main()