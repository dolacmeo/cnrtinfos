#!/usr/bin/env python3
"""创建 / 更新 GitHub Release 并上传附件。

鉴权：
    GITHUB_TOKEN 环境变量，或 --use-git-credential（调用 git credential fill，不落盘、不打印）。

用法：
    python scripts/publish_github.py --tag v1.0.0 --version 1.0.0 --assets tmp/release/*.zip
    python scripts/publish_github.py --tag v1.0.0 --dry-run
"""
import argparse
import glob
import json
import os
import subprocess
import sys
from pathlib import Path

try:
    import requests
except ImportError:  # 只有发布时需要；构建/校验环境不必装
    requests = None

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.github.com"
UPLOADS = "https://uploads.github.com"
HEADERS = {"Accept": "application/vnd.github+json",
           "X-GitHub-Api-Version": "2022-11-28",
           "User-Agent": "cnrtinfos-release"}


def require_requests() -> None:
    if requests is None:
        raise SystemExit("需要 requests 才能发布 Release：pip install -r requirements.txt")


def token(args) -> str:
    value = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if value:
        return value.strip()
    if args.use_git_credential:
        result = subprocess.run(["git", "credential", "fill"],
                                input="protocol=https\nhost=github.com\n\n",
                                capture_output=True, text=True, check=True)
        fields = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
        value = fields.get("password")
        if value:
            return value
    raise SystemExit("缺少 GITHUB_TOKEN；或使用 --use-git-credential")


def auth(token_value: str) -> dict:
    headers = dict(HEADERS)
    headers["Authorization"] = "Bearer " + token_value
    return headers


def get_release(repo: str, tag: str, headers: dict):
    url = "%s/repos/%s/releases/tags/%s" % (API, repo, tag)
    response = requests.get(url, headers=headers, timeout=30)
    if response.status_code == 200:
        return response.json()
    if response.status_code == 404:
        return None
    raise SystemExit("查询 Release 失败：HTTP %s %s" % (response.status_code, response.text[:200]))


def create_release(repo: str, tag: str, name: str, body: str, headers: dict):
    response = requests.post("%s/repos/%s/releases" % (API, repo), headers=headers,
                             json={"tag_name": tag, "name": name, "body": body,
                                   "draft": False, "prerelease": False, "generate_release_notes": False},
                             timeout=60)
    if response.status_code not in (200, 201):
        raise SystemExit("创建 Release 失败：HTTP %s %s" % (response.status_code, response.text[:300]))
    return response.json()


def update_body(repo: str, release_id: int, name: str, body: str, headers: dict):
    response = requests.patch("%s/repos/%s/releases/%d" % (API, repo, release_id), headers=headers,
                              json={"name": name, "body": body}, timeout=60)
    if response.status_code != 200:
        raise SystemExit("更新 Release 失败：HTTP %s %s" % (response.status_code, response.text[:300]))


def delete_asset(repo: str, asset_id: int, headers: dict) -> None:
    requests.delete("%s/repos/%s/releases/assets/%d" % (API, repo, asset_id), headers=headers, timeout=30)


def upload_asset(repo: str, release_id: int, path: Path, headers: dict) -> dict:
    upload_headers = dict(headers)
    upload_headers["Content-Type"] = "application/zip"
    url = "%s/repos/%s/releases/%d/assets?name=%s" % (UPLOADS, repo, release_id, path.name)
    with path.open("rb") as fh:
        response = requests.post(url, headers=upload_headers, data=fh,
                                 timeout=(20, 7200))
    if response.status_code not in (200, 201):
        raise SystemExit("上传 %s 失败：HTTP %s %s" % (path.name, response.status_code, response.text[:300]))
    return response.json()


def point_tag(repo: str, tag: str, target_tag: str, headers: dict) -> None:
    """把 tag 指向 target_tag 所在的提交（不存在则创建）。"""
    def ref_sha(name: str):
        response = requests.get("%s/repos/%s/git/ref/tags/%s" % (API, repo, name),
                                headers=headers, timeout=30)
        if response.status_code != 200:
            raise SystemExit("读取标签 %s 失败：HTTP %s" % (name, response.status_code))
        data = response.json()
        if data["object"]["type"] == "tag":
            response = requests.get(data["object"]["url"], headers=headers, timeout=30)
            return response.json()["object"]["sha"]
        return data["object"]["sha"]

    sha = ref_sha(target_tag)
    current = requests.get("%s/repos/%s/git/ref/tags/%s" % (API, repo, tag), headers=headers, timeout=30)
    if current.status_code == 200:
        response = requests.patch("%s/repos/%s/git/refs/tags/%s" % (API, repo, tag),
                                  headers=headers, json={"sha": sha, "force": True}, timeout=30)
        action = "updated"
    else:
        response = requests.post("%s/repos/%s/git/refs" % (API, repo), headers=headers,
                                 json={"ref": "refs/tags/" + tag, "sha": sha}, timeout=30)
        action = "created"
    if response.status_code not in (200, 201):
        raise SystemExit("更新标签 %s 失败：HTTP %s %s" % (tag, response.status_code, response.text[:200]))
    print("%s tag %s -> %s (%s)" % (action, tag, target_tag, sha[:7]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="dolacmeo/cnrtinfos")
    ap.add_argument("--tag", default="20261206")
    ap.add_argument("--version", default="20261206")
    ap.add_argument("--name", default=None)
    ap.add_argument("--body-file", default="tmp/release/RELEASE_NOTES.md")
    ap.add_argument("--assets", nargs="*", default=[])
    ap.add_argument("--overwrite", action="store_true", help="同名附件先删除再上传")
    ap.add_argument("--prune", action="store_true", help="删除本次未列出、但 Release 上仍存在的旧附件")
    ap.add_argument("--latest-tag", default="", help="兼容旧参数；标签现在由 build_cdn.py 打在 dist 分支上")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--use-git-credential", action="store_true")
    args = ap.parse_args()

    require_requests()
    name = args.name or ("CNRTINFOS " + args.version)
    body_path = ROOT / args.body_file
    if body_path.exists():
        body = body_path.read_text(encoding="utf-8")
    else:
        sys.path.insert(0, str(ROOT / "scripts"))
        import release_notes
        body = release_notes.build(args.version)
    assets = []
    for pattern in args.assets:
        matched = sorted(glob.glob(str(ROOT / pattern)) if not os.path.isabs(pattern) else glob.glob(pattern))
        assets.extend(Path(p) for p in matched)
    assets = [p for p in assets if p.is_file()]

    print("release: %s (%s), assets=%d" % (name, args.tag, len(assets)))
    for path in assets:
        print("  asset %s (%.1f MB)" % (path.name, path.stat().st_size / 1024 / 1024))
    if args.dry_run:
        print("dry-run: 未创建、未上传")
        return 0
    if not assets:
        raise SystemExit("没有可上传的附件")

    headers = auth(token(args))
    release = get_release(args.repo, args.tag, headers)
    if release is None:
        release = create_release(args.repo, args.tag, name, body, headers)
        print("created release id=%s url=%s" % (release["id"], release["html_url"]))
    else:
        print("release exists id=%s url=%s" % (release["id"], release["html_url"]))
        if body:
            update_body(args.repo, release["id"], name, body, headers)
            print("updated release body")

    existing = {item["name"]: item["id"] for item in release.get("assets", [])}
    for path in assets:
        if path.name in existing:
            if not args.overwrite:
                print("skip existing %s（加 --overwrite 覆盖）" % path.name)
                continue
            delete_asset(args.repo, existing[path.name], headers)
            print("deleted existing %s" % path.name)
        print("uploading %s ..." % path.name)
        asset = upload_asset(args.repo, release["id"], path, headers)
        print("uploaded %s (%d bytes) url=%s" % (asset["name"], asset["size"], asset["browser_download_url"]))

    if args.prune:
        keep = {p.name for p in assets}
        release = get_release(args.repo, args.tag, headers) or release
        for asset in release.get("assets", []):
            if asset["name"] not in keep:
                delete_asset(args.repo, asset["id"], headers)
                print("pruned stale asset %s" % asset["name"])

    if args.latest_tag and args.latest_tag != args.tag:
        point_tag(args.repo, args.latest_tag, args.tag, headers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
