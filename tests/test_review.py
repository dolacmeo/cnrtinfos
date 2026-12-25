#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_review 审核状态写入的离线单元测试（不启动服务、不碰真实 state.json）。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import apply_review  # noqa: E402


class ApplyReviewTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.state_path = Path(self._tmp.name) / "state.json"
        self.state_path.write_text(
            json.dumps({"schema": "cnrtinfos/review/v1", "updated": "", "items": {}}, ensure_ascii=False),
            encoding="utf-8",
        )

    def tearDown(self):
        self._tmp.cleanup()

    def read_state(self):
        return json.loads(self.state_path.read_text(encoding="utf-8"))

    def test_apply_and_revert(self):
        stats, _, warnings = apply_review.apply_operations(self.state_path, [
            {"kind": "img", "id": "images/a.png", "state": "approved", "note": ""},
            {"kind": "img", "id": "images/b.png", "state": "todo", "note": "缺来源"},
        ], by="tester")
        self.assertEqual(stats["approved"], 1)
        self.assertEqual(stats["todo"], 1)
        self.assertEqual(warnings, [])
        items = self.read_state()["items"]
        self.assertEqual(items["img:images/a.png"]["state"], "approved")
        self.assertEqual(items["img:images/a.png"]["by"], "tester")
        self.assertEqual(items["img:images/b.png"]["note"], "缺来源")

        stats, _, warnings = apply_review.apply_operations(self.state_path, [
            {"kind": "img", "id": "images/a.png", "state": "", "note": ""},
        ], by="tester")
        self.assertEqual(stats["reverted"], 1)
        self.assertEqual(warnings, [])
        self.assertNotIn("img:images/a.png", self.read_state()["items"])

    def test_revert_missing_is_warning(self):
        _, _, warnings = apply_review.apply_operations(self.state_path, [
            {"kind": "img", "id": "images/none.png", "state": "", "note": ""},
        ], by="tester")
        self.assertEqual(len(warnings), 1)
        self.assertIn("没有标记", warnings[0])

    def test_dry_run_does_not_write(self):
        before = self.state_path.read_text(encoding="utf-8")
        stats, _, _ = apply_review.apply_operations(self.state_path, [
            {"kind": "img", "id": "images/a.png", "state": "doubt", "note": ""},
        ], by="tester", dry_run=True)
        self.assertEqual(stats["doubt"], 1)
        self.assertEqual(self.state_path.read_text(encoding="utf-8"), before)

    def test_parse_batch(self):
        base, ops, errors = apply_review.parse_batch("=== CNRT-REVIEW v1 ===\n基线: abcd1234\n+ img images/a.png\n! img images/b.png 缺图\n=== end ===\n")
        self.assertEqual(base, "abcd1234")
        self.assertEqual(errors, [])
        self.assertEqual([(o["op"], o["kind"], o["id"]) for o in ops],
                         [("+", "img", "images/a.png"), ("!", "img", "images/b.png")])
        self.assertEqual(ops[1]["note"], "缺图")

    def test_edits_and_choice_recorded(self):
        stats, _, _ = apply_review.apply_operations(self.state_path, [
            {"kind": "channel", "id": "0000000001", "state": "", "note": "",
             "edits": {"name": "CCTV-1 综合频道"}, "choice": ""},
        ], by="tester")
        entry = self.read_state()["items"]["channel:0000000001"]
        self.assertEqual(entry["state"], "")
        self.assertEqual(entry["edits"], {"name": "CCTV-1 综合频道"})
        self.assertEqual(stats["edited"], 1)

    def test_parse_batch_extras(self):
        _, ops, errors = apply_review.parse_batch(
            '=\tchannel\t0000000001\t改名\t{"edits":{"name":"新名"}}\n')
        self.assertEqual(errors, [])
        self.assertEqual(ops[0]["op"], "=")
        self.assertEqual(ops[0]["edits"], {"name": "新名"})

    def test_parse_batch_tabs_with_spaces(self):
        _, ops, errors = apply_review.parse_batch("===\n+\talias\t0000000012|CCTV-4中文国际 欧\t人工核验\n")
        self.assertEqual(errors, [])
        self.assertEqual(ops[0]["op"], "+")
        self.assertEqual(ops[0]["kind"], "alias")
        self.assertEqual(ops[0]["id"], "0000000012|CCTV-4中文国际 欧")
        self.assertEqual(ops[0]["note"], "人工核验")

    def test_parse_batch_pick(self):
        _, ops, errors = apply_review.parse_batch("~ img images/b.png pick=guangbomi 换个大的\n+ img images/c.png\n")
        self.assertEqual(errors, [])
        self.assertEqual(ops[0]["pick"], "guangbomi")
        self.assertEqual(ops[0]["note"], "换个大的")
        self.assertNotIn("pick", ops[1])

    def test_pick_lifecycle(self):
        key = "img:images/channels/raw/0000000001.png"
        apply_review.apply_operations(self.state_path, [
            {"kind": "img", "id": "images/channels/raw/0000000001.png", "state": "replace",
             "note": "", "pick": "guangbomi"},
        ], by="tester")
        self.assertEqual(self.read_state()["items"][key]["pick"], "guangbomi")

        # 「需更换」不带 pick：沿用已有选择
        apply_review.apply_operations(self.state_path, [
            {"kind": "img", "id": "images/channels/raw/0000000001.png", "state": "replace", "note": "再确认"},
        ], by="tester")
        self.assertEqual(self.read_state()["items"][key]["pick"], "guangbomi")

        # 其它判定不带 pick：视为不换图，清掉选择
        apply_review.apply_operations(self.state_path, [
            {"kind": "img", "id": "images/channels/raw/0000000001.png", "state": "approved", "note": ""},
        ], by="tester")
        self.assertNotIn("pick", self.read_state()["items"][key])

    def test_pick_rejects_bad_value(self):
        with self.assertRaises(ValueError):
            apply_review.apply_operations(self.state_path, [
                {"kind": "img", "id": "images/a.png", "state": "replace", "note": "", "pick": "bad site!"},
            ])

    def test_state_picks(self):
        import apply_logo_alternates
        self.state_path.write_text(json.dumps({
            "schema": "cnrtinfos/review/v1",
            "items": {
                "img:images/channels/raw/0000000001.png": {"state": "replace", "pick": "guangbomi"},
                "img:images/channels/raw/0000000003.png": {"state": "replace"},
                "img:images/channels/raw/0000000004.png": {"state": "approved"},
            },
        }, ensure_ascii=False), encoding="utf-8")
        picks, legacy = apply_logo_alternates.state_picks(self.state_path)
        self.assertEqual(picks, {"0000000001": "guangbomi"})
        self.assertEqual(legacy, {"0000000003"})




class ApplyEditsTest(unittest.TestCase):
    """apply_review_edits 的纯函数：中文标签映射与嵌套字段写入。"""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
        import apply_review_edits
        cls.mod = apply_review_edits

    def test_channel_edits(self):
        channels = [{"number": "0000000001", "name": "旧名"}]
        self.assertTrue(self.mod.apply_channel({"name": "新名", "category": "新闻", "level": "省级"}, "0000000001", channels))
        self.assertEqual(channels[0]["name"], "新名")
        self.assertEqual(channels[0]["category"], "news")
        self.assertEqual(channels[0]["level"], "province")

    def test_site_and_model_edits(self):
        sites = {"sites": [{"id": "1905"}]}
        self.assertTrue(self.mod.apply_site({"license": "0107199", "ownership": "state"}, "1905", sites))
        self.assertEqual(sites["sites"][0]["networkLicense"]["no"], "0107199")
        models = {"models": [{"id": "huawei-ec6106-v1", "hardware": {"cpu": None}}]}
        self.assertTrue(self.mod.apply_model({"cpu": "Hi3798M", "evidenceLevel": "B"}, "huawei-ec6106-v1", models))
        self.assertEqual(models["models"][0]["hardware"]["cpu"], "Hi3798M")
        self.assertEqual(models["models"][0]["evidenceLevel"], "B")

class ReviewCatalogTest(unittest.TestCase):
    """审核台类目生成：覆盖全部数据线、id 唯一、状态键可对账。"""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
        import gen_review
        cls.gen_review = gen_review
        cls.data = gen_review.build()

    def test_covers_all_data_lines(self):
        keys = {k["key"] for k in self.data["kinds"]}
        for key in ("channel", "alias", "freq", "img", "alt", "model", "brand", "site"):
            self.assertIn(key, keys, key)
        self.assertEqual(len(keys), 8)
        for dropped in ("reg", "snap", "doc", "dist", "broadcaster", "cand_alias"):
            self.assertNotIn(dropped, keys)

    def test_ids_unique_and_state_known(self):
        state, _ = self.gen_review.load_state()
        errors, orphans, _known = self.gen_review.validate(self.data, state)
        self.assertEqual(errors, [])
        self.assertEqual(orphans, [])

    def test_totals_match(self):
        total = sum(len(k["items"]) for k in self.data["kinds"])
        self.assertEqual(total, self.data["totals"]["total"])
        self.assertGreater(total, 7000)

    def test_auto_state_is_separate_from_manual(self):
        state, _ = self.gen_review.load_state()
        manual = sum(1 for v in state.values() if v.get("state") == "approved")
        auto = sum(1 for k in self.data["kinds"] for it in k["items"] if it.get("state") == "auto")
        totals = self.data["totals"]
        self.assertEqual(totals["approved"], manual)
        self.assertEqual(totals["auto"], auto)
        self.assertGreater(totals["auto"], 0)
        self.assertNotIn("auto", {v.get("state") for v in state.values()})
        self.assertEqual(totals["total"], sum(totals[k] for k in
                         ("approved", "auto", "todo", "replace", "doubt", "idle")))


if __name__ == "__main__":
    unittest.main()
