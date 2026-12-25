#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""台号号段规则（恒 10 位、块 ↔ 区划、800 / 900 段）的离线单元测试。

对应 docs/id-spec.md：台号 = [区划6][类型1][编号3]；中央 / 大陆 / 港澳台恒 10 位；
港澳台不设 800 / 900 段；11 位台号一律拒收（境外 9 号段已于 2026-12-04 撤回）。
"""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build  # noqa: E402
import build_number  # noqa: E402
import validate  # noqa: E402


def channel(**overrides):
    """一条港澳台（香港 TVB 翡翠台）记录作基线；改字段用 overrides。"""
    ch = {
        "id": "tvbjade.cn",
        "number": "8100000001",
        "name": "翡翠台",
        "nameHans": "翡翠台",
        "group": "電視廣播有限公司",
        "groupHans": "电视广播有限公司",
        "mediaType": "tv",
        "category": "general",
        "level": "province",
        "status": "active",
        "region": {"province": "香港", "gb": "810000"},
    }
    ch.update(overrides)
    return ch


class BlockTest(unittest.TestCase):
    def test_block_of(self):
        cases = {
            "0000000001": "central",
            "1100000001": "domestic",
            "4190010001": "domestic",
            "6500000001": "domestic",
            "8100000001": "hmt",
            "7100000001": "hmt",
            "8200000001": "hmt",
        }
        for number, want in cases.items():
            self.assertEqual(validate.block_of(number), want, number)

    def test_block_of_invalid(self):
        for number in (
            "90008100001",    # 11 位：台号恒 10 位，境外 9 号段已撤回
            "7100010001",     # 7 开头但不是三个港澳台省级码
            "8100010001",     # 8 开头但不是港澳台省级码
            "0001000001",     # 0 开头但不是 000000
            "9000810001",     # 9 开头的 10 位也不属任何号段
            "900081000011",   # 12 位
            "130000001",      # 9 位
            "13a0000001",     # 非数字
            "",
        ):
            self.assertEqual(validate.block_of(number), "invalid", number)

    def test_block_of_region(self):
        self.assertEqual(validate.block_of_region("000000"), "central")
        self.assertEqual(validate.block_of_region("130000"), "domestic")
        self.assertEqual(validate.block_of_region("710000"), "hmt")
        self.assertEqual(validate.block_of_region("710001"), "invalid")
        self.assertEqual(validate.block_of_region("000100"), "invalid")
        self.assertEqual(validate.block_of_region("900044"), "invalid")   # 9 号段已撤回

    def test_level_of(self):
        self.assertEqual(validate.level_of("000000"), "central")
        self.assertEqual(validate.level_of("130000"), "province")
        self.assertEqual(validate.level_of("130100"), "city")
        self.assertEqual(validate.level_of("419001"), "county")
        self.assertEqual(validate.level_of("810000"), "province")


class ValidateChannelsTest(unittest.TestCase):
    def setUp(self):
        validate.errors.clear()
        validate.warnings.clear()

    def run_check(self, *channels):
        validate.check_channels({"channels": list(channels)})
        return list(validate.errors)

    def test_hmt_ok(self):
        self.assertEqual(self.run_check(channel()), [])

    def test_hmt_ok_without_segment(self):
        # 港澳台不设 800 / 900 段：编号 801 的购物频道照常通过
        ch = channel(number="8100000801", name="香港购物频道", id="hkshop.cn",
                     category="shopping")
        self.assertEqual(self.run_check(ch), [])

    def test_hmt_missing_group_warns(self):
        ch = channel()
        ch.pop("group")
        self.assertEqual(self.run_check(ch), [])
        self.assertTrue(any("group" in w for w in validate.warnings), validate.warnings)

    def test_hmt_missing_hans_error(self):
        ch = channel()
        ch.pop("nameHans")
        errors = self.run_check(ch)
        self.assertTrue(any("nameHans" in e for e in errors), errors)

    def test_11_digits_rejected(self):
        # 11 位台号一律拒收：台号恒 10 位，不再有境外 9 号段
        errors = self.run_check(channel(number="81000000011"))
        self.assertTrue(any("台号格式错误" in e for e in errors), errors)

    def test_region_must_match_block_prefix(self):
        # 台号是港澳台，区划却写国内省码
        errors = self.run_check(channel(region={"province": "河北", "gb": "130000"}))
        self.assertTrue(any("区划码与台号不一致" in e for e in errors), errors)

    def test_region_outside_all_blocks(self):
        # 区划不在任何号段内（7 开头但不是三个港澳台省级码）
        errors = self.run_check(channel(number="1300000001",
                                        region={"province": "未知", "gb": "710001"}))
        self.assertTrue(any("区划码不在任何号段内" in e for e in errors), errors)

    def test_domestic_segment_rules_kept(self):
        ch = channel(number="1300000800", name="错位 800 段", id="bad800.cn",
                     category="other", region={"province": "河北", "gb": "130000"})
        errors = self.run_check(ch)
        self.assertTrue(any("800 段应为 shopping" in e for e in errors), errors)

    def test_domestic_normal_segment_rejects_paid(self):
        ch = channel(number="1300000501", name="错位付费", id="badpaid.cn",
                     category="paid", region={"province": "河北", "gb": "130000"})
        errors = self.run_check(ch)
        self.assertTrue(any("普通段不应出现 paid" in e for e in errors), errors)

    def test_iptv_records_ignore_segment_rules(self):
        # 境内 IPTV 名录（refs.iptv）：三位编号 001-999 全部可用，不分普通 / 800 / 900 段
        ch = channel(number="1300000800", name="IPTV 轮播", id="iptvlb.cn",
                     category="other", region={"province": "河北", "gb": "130000"},
                     refs={"iptv": {"kind": "轮播", "operator": "测试"}})
        self.assertEqual(self.run_check(ch), [])
        ch2 = channel(number="0000000038", name="IPTV 专有", id="iptvzy.cn",
                      category="paid", level="central",
                      region={"province": "中央", "gb": "000000"},
                      refs={"iptv": {"kind": "IPTV专有", "operator": "测试"}})
        self.assertEqual(self.run_check(ch2), [])

    def test_duplicate_numbers(self):
        errors = self.run_check(
            channel(),
            channel(id="tvbjade2.cn", name="翡翠台 2"),
        )
        self.assertTrue(any("台号重复" in e for e in errors), errors)


class BuildNumberTest(unittest.TestCase):
    def test_domestic_10(self):
        self.assertEqual(build_number.build("130000", "tv", 1), "1300000001")
        self.assertEqual(build_number.build("000000", "radio", 1), "0000001001")
        self.assertEqual(build_number.build("310000", "tv", 800, "shopping"), "3100000800")

    def test_hmt_10(self):
        self.assertEqual(build_number.build("810000", "tv", 1), "8100000001")
        self.assertEqual(build_number.build("710000", "radio", 999), "7100001999")
        self.assertEqual(build_number.build("810000", "tv", 801), "8100000801")
        self.assertEqual(build_number.level_of("820000"), "province")

    def test_hmt_no_segment(self):
        with self.assertRaises(ValueError):
            build_number.build("810000", "tv", 801, "shopping")
        with self.assertRaises(ValueError):
            build_number.build("810000", "tv", 1000)

    def test_domestic_segment_still_enforced(self):
        with self.assertRaises(ValueError):
            build_number.build("130000", "tv", 900, "normal")
        with self.assertRaises(ValueError):
            build_number.build("130000", "tv", 700, "shopping")

    def test_iptv_segment_uses_full_range(self):
        self.assertEqual(build_number.build("000000", "tv", 38, "iptv"), "0000000038")
        self.assertEqual(build_number.build("000000", "tv", 977, "iptv"), "0000000977")
        self.assertEqual(build_number.build("110000", "tv", 999, "iptv"), "1100000999")
        with self.assertRaises(ValueError):
            build_number.build("130000", "tv", 1000, "iptv")

    def test_describe_10_digits(self):
        text = build_number.describe("8100000001")
        self.assertIn("810000", text)
        self.assertIn("香港", text)
        self.assertIn("province", text)
        self.assertTrue(text.endswith("编号 001"), text)


class SchemaTest(unittest.TestCase):
    def setUp(self):
        self.schema = build.channel_schema()
        self.number_re = re.compile(self.schema["properties"]["number"]["pattern"])

    def test_number_pattern_10(self):
        for good in ("0000000001", "8100000001"):
            self.assertTrue(self.number_re.fullmatch(good), good)
        for bad in ("130000001", "90008100001", "900081000011", "", "900081000a"):
            self.assertFalse(self.number_re.fullmatch(bad), bad)

    def test_level_enum_has_no_overseas(self):
        self.assertNotIn("overseas", self.schema["properties"]["level"]["enum"])
        self.assertIn("province", self.schema["properties"]["level"]["enum"])

    def test_group_is_optional_string(self):
        self.assertIn("group", self.schema["properties"])
        self.assertEqual(self.schema["properties"]["group"]["type"], "string")
        self.assertNotIn("group", self.schema["required"])

    def test_id_rule_mentions_10_digits(self):
        self.assertIn("10 位", build.ID_RULE)
        self.assertNotIn("11 位", build.ID_RULE)

    def test_jsonschema_accepts_hmt_record(self):
        try:
            import jsonschema
        except ModuleNotFoundError:
            self.skipTest("未安装 jsonschema")
        payload = {
            "schema": "cnrtinfos/v1",
            "generatedAt": "2026-12-03",
            "channels": [channel()],
        }
        jsonschema.validate(payload, build.build_schema())

    def test_jsonschema_accepts_domestic_record(self):
        try:
            import jsonschema
        except ModuleNotFoundError:
            self.skipTest("未安装 jsonschema")
        domestic = channel(id="hbtv.cn", number="1300000001", name="河北卫视",
                           mediaType="tv", category="general", level="province",
                           region={"province": "河北", "gb": "130000"})
        domestic.pop("group")
        domestic.pop("groupHans")
        payload = {
            "schema": "cnrtinfos/v1",
            "generatedAt": "2026-12-03",
            "channels": [domestic],
        }
        jsonschema.validate(payload, build.build_schema())


if __name__ == "__main__":
    unittest.main()
