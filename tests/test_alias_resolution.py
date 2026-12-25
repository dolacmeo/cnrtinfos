import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import gen_aliases  # noqa: E402


class ResolutionAliasTest(unittest.TestCase):
    """名称不带分辨率、别名带分辨率的写法按别名保留（docs/decisions.md §11）。"""

    def test_resolution_variant_kept_as_alias(self):
        ch = {"number": "0000000977", "name": "NewTV动作电影", "mediaType": "tv",
              "aliases": [], "refs": {}}
        curated = {"0000000977": [("NewTV HD 动作电影", "https://example.invalid/logo.png", "台标原文")]}
        gen_aliases.build([ch], curated)
        self.assertIn("NewTV HD 动作电影", ch["aliases"])
        self.assertEqual(ch["refs"].get("aliasSource"), "curated")
        self.assertEqual(ch["refs"].get("aliasRefs", {}).get("NewTV HD 动作电影"),
                         "https://example.invalid/logo.png")

    def test_non_resolution_equivalent_alias_still_skipped(self):
        ch = {"number": "0000000034", "name": "CCTV-8K 超高清", "mediaType": "tv",
              "aliases": [], "refs": {}}
        curated = {"0000000034": [("CCTV-8K", "https://example.invalid/x", "")]}
        gen_aliases.build([ch], curated)
        self.assertEqual(ch["aliases"], [])


if __name__ == "__main__":
    unittest.main()
