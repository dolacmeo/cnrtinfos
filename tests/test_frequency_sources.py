#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""频率源表 / 弱来源清单的离线校验。"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import gen_frequency_verify  # noqa: E402
import gen_frequencies  # noqa: E402


class FrequencyVerifyTest(unittest.TestCase):
    def test_weak_list_matches_current_data(self):
        rows = gen_frequency_verify.build_rows(gen_frequency_verify.load_channels())
        self.assertEqual(len(rows), 430)
        self.assertEqual(rows, gen_frequency_verify.read_existing())
        self.assertEqual(len({r[0] for r in rows}), len(rows))
        self.assertTrue(all(r[5] in ("2", "3") for r in rows))

    def test_drift_baseline_header_ignored(self):
        drift = gen_frequencies.load_drift()
        self.assertNotIn("number", drift)
        self.assertEqual(len(drift), 0)


if __name__ == "__main__":
    unittest.main()