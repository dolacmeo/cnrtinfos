#!/usr/bin/env python3
"""核验清单门禁：清单内的文件视为「已人工核验 = 锁定」。

用法：
    python scripts/check_verified.py                 # 校验清单与实际文件，有错退出 1
    python scripts/check_verified.py --report        # 只统计已锁定文件
    python scripts/check_verified.py --seal <路径>…  # 打印当前 sha256，人工核验通过后粘进清单

清单：data/verified/manifest.tsv（TSV，列固定 6 个，行首 # 为注释）
    path \t sha256 \t kind \t verified_by \t verified_at \t note
    kind 约定：logo / carrier / vendor / device / data / doc

规矩见 docs/workflow.md 第 3 节：已上单的文件只能由人工核验后改动 ——
改动时同步更新 sha256、verified_by、verified_at，并在 note 写清重新核验的依据。
"""
import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "verified" / "manifest.tsv"
COLS = ("path", "sha256", "kind", "verified_by", "verified_at", "note")
HEX = set("0123456789abcdef")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_manifest() -> tuple[list[dict], list[str]]:
    rows: list[dict] = []
    errors: list[str] = []
    if not MANIFEST.exists():
        return rows, [f"缺少核验清单：{MANIFEST.relative_to(ROOT).as_posix()}"]
    seen: set[str] = set()
    for no, line in enumerate(MANIFEST.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != len(COLS):
            errors.append(f"manifest.tsv:{no} 列数 {len(parts)}，应为 {len(COLS)}")
            continue
        row = {k: v.strip() for k, v in zip(COLS, parts)}
        if len(row["sha256"]) != 64 or not set(row["sha256"]) <= HEX:
            errors.append(f"manifest.tsv:{no} sha256 不是 64 位小写十六进制: {row['sha256']!r}")
        if not row["verified_by"] or not row["verified_at"]:
            errors.append(f"manifest.tsv:{no} 缺少 verified_by / verified_at")
        if row["path"] in seen:
            errors.append(f"manifest.tsv:{no} 重复登记: {row['path']}")
        seen.add(row["path"])
        rows.append(row)
    return rows, errors


def verify(rows: list[dict]) -> list[str]:
    errors: list[str] = []
    for row in rows:
        target = ROOT / row["path"]
        if not target.is_file():
            errors.append(f"已核验文件缺失: {row['path']}")
            continue
        actual = sha256_of(target)
        if actual != row["sha256"]:
            errors.append(
                f"已核验文件被改动，需重新核验: {row['path']}\n"
                f"      清单 {row['sha256']}\n"
                f"      实际 {actual}"
            )
    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true", help="按类型统计已锁定的文件")
    ap.add_argument("--seal", nargs="+", metavar="PATH", help="打印当前 sha256，便于填单")
    ap.add_argument("--strict", action="store_true", help="CI 显式声明用；与默认行为一致")
    args = ap.parse_args()

    if args.seal:
        for raw in args.seal:
            path = Path(raw)
            path = path if path.is_absolute() else ROOT / path
            if not path.is_file():
                print(f"# 跳过（不存在）{raw}")
                continue
            try:
                rel = path.resolve().relative_to(ROOT).as_posix()
            except ValueError:
                rel = path.as_posix()
            print(f"{rel}\t{sha256_of(path)}\t<kind>\t<维护者>\t<YYYY-MM-DD>\t<依据>")
        return 0

    rows, errors = read_manifest()
    errors += verify(rows)
    if args.report:
        kinds: dict[str, int] = {}
        for row in rows:
            kinds[row["kind"]] = kinds.get(row["kind"], 0) + 1
        print(f"已锁定 {len(rows)} 个文件：{dict(sorted(kinds.items())) or '（空）'}")
    for err in errors:
        print("ERROR", err)
    print(f"check_verified: {len(rows)} 个已核验文件，{len(errors)} 个问题")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
