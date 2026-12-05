#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自检：scripts/ 下每个脚本都能被导入，依赖不缺。

CI 第一步跑它。历史上 `requirements.txt` 漏配过 Pillow 与 resvg-py，
要靠后面某一步的深层报错才暴露；这里直接 import 一遍，缺什么就报什么：

    python scripts/selfcheck_imports.py           # 全量检查
    python scripts/selfcheck_imports.py --list    # 只列将检查的文件

注意：脚本导入时不得产生副作用（写文件 / 联网）。本仓库的脚本都遵守，
新增脚本若在模块级做 I/O，请改成函数内执行。
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent


def check() -> list[tuple[str, str]]:
    """返回 [(脚本名, 错误)]；空列表表示全部可导入。"""
    problems: list[tuple[str, str]] = []
    sys.path.insert(0, str(SCRIPTS))
    for path in sorted(SCRIPTS.glob("*.py")):
        spec = importlib.util.spec_from_file_location(f"_selfcheck_{path.stem}", path)
        if spec is None or spec.loader is None:
            problems.append((path.name, "无法构造 import 规范"))
            continue
        module = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(module)
        except BaseException as exc:  # noqa: BLE001 - 缺依赖、语法错都要报
            problems.append((path.name, f"{type(exc).__name__}: {exc}"))
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true", help="只列出将检查的脚本")
    args = ap.parse_args()
    files = sorted(SCRIPTS.glob("*.py"))
    if args.list:
        for path in files:
            print(path.name)
        return 0
    problems = check()
    for name, err in problems:
        print(f"FAIL {name}: {err}")
    if problems:
        print(f"\n{len(problems)} 个脚本无法导入（多为 requirements.txt 缺依赖）")
        return 1
    print(f"ok: {len(files)} 个脚本全部可导入")
    return 0


if __name__ == "__main__":
    sys.exit(main())
