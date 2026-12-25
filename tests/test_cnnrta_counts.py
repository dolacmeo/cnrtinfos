#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NRTA 统计列差异登记与 check 行为。"""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import gen_cnnrta  # noqa: E402


class CountExceptionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((ROOT / "data" / "cnnrta" / "2026-11.json").read_text(encoding="utf-8"))

    def test_suzhou_exception_is_registered(self):
        mismatches = gen_cnnrta.count_mismatches(self.doc)
        self.assertEqual(len(mismatches), 1)
        self.assertEqual(mismatches[0]["name"], "宿州广播电视台")
        unexpected, errors = gen_cnnrta.count_errors("2026-11", self.doc)
        self.assertEqual(unexpected, [])
        self.assertEqual(errors, [])

    def test_new_unregistered_mismatch_is_reported(self):
        doc = copy.deepcopy(self.doc)
        row = next(x for x in doc["prefecture"]
                   if x["name"] != "宿州广播电视台" and len(x.get("radio") or []) > 0)
        row["radioCount"] = (row.get("radioCount") or 0) + 1
        unexpected, errors = gen_cnnrta.count_errors("2026-11", doc)
        self.assertEqual(len(unexpected), 1)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
