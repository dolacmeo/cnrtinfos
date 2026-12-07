#!/usr/bin/env python3
"""仅产物模式：只有 dist/ + images/ + scripts/、没有 data/ 时 validate.py 仍可当门禁。

下游（doplayer 等）按最小嵌入清单解压后跑 validate.py，退出码 0 即产物可用；
这条测试把这个契约固定下来（复制约 38 MB 产物到临时目录，不写仓库）。
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ArtifactOnlyValidateTest(unittest.TestCase):
    def test_validate_without_data_dir(self):
        if not (ROOT / "dist" / "cnrtinfos.json").is_file():
            self.skipTest("缺少 dist，先跑 python scripts/build.py")
        with tempfile.TemporaryDirectory() as tmp:
            embed = Path(tmp) / "embed"
            (embed / "scripts").mkdir(parents=True)
            (embed / "images").mkdir(parents=True)
            shutil.copytree(ROOT / "dist", embed / "dist")
            for sub in ("vendors", "websites", "devices"):
                source = ROOT / "images" / sub
                if source.is_dir():
                    shutil.copytree(source, embed / "images" / sub)
            shutil.copy2(ROOT / "scripts" / "validate.py", embed / "scripts" / "validate.py")
            env = dict(os.environ)
            env["PYTHONIOENCODING"] = "utf-8"
            proc = subprocess.run([sys.executable, str(embed / "scripts" / "validate.py")],
                                  capture_output=True, text=True, encoding="utf-8", env=env)
            self.assertEqual(0, proc.returncode,
                             (proc.stdout or "")[-800:] + (proc.stderr or "")[-400:])
            self.assertIn("仅产物模式", proc.stdout)
            # 仅产物模式会核对最小嵌入清单里的 x256 / 雪碧图（测试夹具未带这些目录，应出 WARN）
            self.assertIn("images/channels/x256", proc.stdout)


if __name__ == "__main__":
    unittest.main()
