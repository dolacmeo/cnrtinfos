#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CNRTINFOS 审核页的本地直写服务。

静态模式（双击 tools/review.html）只能生成待复制的批次文本；本服务让页面
直接写 data/review/state.json 并自动重建 tools/review.html。

启动：
    python scripts/review_server.py --open       # 打开 http://127.0.0.1:8765/tools/review.html
    double-click tools/review-server.cmd         # Windows 快捷方式

接口（仅本机 127.0.0.1）：
    GET  /api/health   -> {ok, app, state, page}
    GET  /api/state    -> {ok, base, updated, items}
    POST /api/apply    -> {"base": "...", "ops": [{"kind","id","state","note"}]}
                          state 为空表示退回未审核；成功返回最新 base/items/summary。
    POST /api/logo/apply -> {"base": "..."}
                           按 state.json 里的 pick 采纳候选台标（覆盖 raw/、改 logoSource、删候选），
                           成功返回 adopted/skipped 与最新 base/items。

安全边界：只绑定 127.0.0.1；POST 只接受 application/json；校验 Base 哈希，
页面过期（state.json 已被别的操作改过）默认返回 409，不覆盖新结论。
"""
import argparse
import json
import mimetypes
import subprocess
import sys
import threading
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import apply_review  # noqa: E402  (同目录脚本)
import apply_logo_alternates  # noqa: E402  (同目录脚本)

DEFAULT_STATE = ROOT / "data" / "review" / "state.json"
DEFAULT_PAGE = ROOT / "tools" / "review.html"
GEN = ROOT / "scripts" / "gen_review.py"
ALLOWED_STATES = {"", "approved", "todo", "replace", "doubt"}
MAX_BODY = 4_000_000
APPLY_LOCK = threading.Lock()


def json_bytes(doc) -> bytes:
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class ReviewHandler(BaseHTTPRequestHandler):
    server_version = "CNRTReview/1.0"

    # ---------- 响应工具 ----------
    def _cors(self) -> None:
        origin = self.headers.get("Origin")
        port = self.server.server_address[1]
        allowed = {None, "null", f"http://127.0.0.1:{port}", f"http://localhost:{port}"}
        if origin in allowed:
            if origin:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            if self.headers.get("Access-Control-Request-Private-Network"):
                self.send_header("Access-Control-Allow-Private-Network", "true")

    def _send_json(self, status: int, doc) -> None:
        body = json_bytes(doc)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status: int, code: str, message: str, **extra) -> None:
        doc = {"ok": False, "error": code, "message": message}
        doc.update(extra)
        self._send_json(status, doc)

    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").lower()
        port = self.server.server_address[1]
        return host in (f"127.0.0.1:{port}", f"localhost:{port}")

    def _manifest_kinds(self):
        path = ROOT / "tools" / "review-data" / "manifest.json"
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            return {k.get("key"): k for k in (doc.get("kinds") or [])}
        except Exception:  # noqa: BLE001
            return {}

    def _data_base(self):
        path = ROOT / "tools" / "review-data" / "manifest.json"
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            return str(doc.get("dataBase") or ""), ""
        except Exception as exc:  # noqa: BLE001
            return "", "读取审核数据清单失败: " + str(exc)

    def _check_baselines(self, payload):
        current = apply_review.base_of(self.server.state_path)
        base = payload.get("base")
        if current != "none":
            if base != current:
                self._send_error_json(409, "baseline", "页面已过期：state.json 已变化，请刷新页面后重试", currentBase=current)
                return False
        elif base not in (None, "", "none"):
            self._send_error_json(409, "baseline", "状态文件不存在，请刷新页面后重试", currentBase=current)
            return False
        db, err = self._data_base()
        if err:
            self._send_error_json(500, "manifest_error", err)
            return False
        sent_db = str(payload.get("dataBase") or "")
        if sent_db and db and sent_db != db:
            self._send_error_json(409, "data_baseline", "页面数据已过期：请刷新页面后再提交", currentDataBase=db)
            return False
        return True

    def _regen(self):
        """重建 tools/review.html；返回 (ok, error)。"""
        if self.server.no_regen:
            return True, ""
        try:
            proc = subprocess.run(
                [sys.executable, str(GEN), "--state", str(self.server.state_path)],
                cwd=str(ROOT), capture_output=True, text=True, timeout=180,
            )
            if proc.returncode != 0:
                return False, (proc.stderr or proc.stdout or "").strip()[-500:]
        except Exception as exc:  # noqa: BLE001
            return False, str(exc)
        return True, ""

    # ---------- GET ----------
    def do_GET(self) -> None:
        if not self._host_ok():
            self._send_error_json(403, "forbidden", "仅允许本机访问")
            return
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        if path in ("/", "/index.html"):
            self.send_response(302)
            self.send_header("Location", "/tools/review.html")
            self.send_header("Content-Length", "0")
            self._cors()
            self.end_headers()
            return
        if path == "/api/health":
            self._send_json(200, {
                "ok": True,
                "app": "cnrt-review",
                "state": self.server.state_path.relative_to(ROOT).as_posix()
                if self.server.state_path.is_relative_to(ROOT) else str(self.server.state_path),
                "page": DEFAULT_PAGE.relative_to(ROOT).as_posix(),
            })
            return
        if path == "/api/state":
            with APPLY_LOCK:
                try:
                    state = apply_review.load_state(self.server.state_path)
                except Exception as exc:  # noqa: BLE001
                    self._send_error_json(500, "state_error", f"读取状态失败: {exc}")
                    return
                base = apply_review.base_of(self.server.state_path)
            self._send_json(200, {
                "ok": True,
                "base": base,
                "updated": state.get("updated", ""),
                "items": state.get("items", {}),
            })
            return
        self._serve_static(path)

    def _serve_static(self, path: str) -> None:
        rel = path.lstrip("/")
        target = (ROOT / rel).resolve()
        try:
            target.relative_to(ROOT.resolve())
        except ValueError:
            self._send_error_json(403, "forbidden", "路径越界")
            return
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            self._send_error_json(404, "not_found", "文件不存在")
            return
        data = target.read_bytes()
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        if rel.startswith("tools/") or target.suffix.lower() in (".html", ".htm"):
            self.send_header("Cache-Control", "no-store")
        else:
            self.send_header("Cache-Control", "max-age=3600")
        self._cors()
        self.end_headers()
        self.wfile.write(data)

    # ---------- POST ----------
    def do_OPTIONS(self) -> None:
        if not self._host_ok():
            self._send_error_json(403, "forbidden", "仅允许本机访问")
            return
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self) -> None:
        if not self._host_ok():
            self._send_error_json(403, "forbidden", "仅允许本机访问")
            return
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        if path not in ("/api/apply", "/api/logo/apply"):
            self._send_error_json(404, "not_found", "未知接口")
            return
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            self._send_error_json(415, "unsupported_media_type", "只接受 application/json")
            return
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            length = -1
        if length <= 0 or length > MAX_BODY:
            self._send_error_json(413, "bad_length", "请求体为空或过大")
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("请求体必须是 JSON 对象")
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_error_json(400, "bad_request", str(exc))
            return

        if path == "/api/logo/apply":
            self._post_logo_apply(payload)
            return

        try:
            ops = payload.get("ops")
            if not isinstance(ops, list) or not ops:
                raise ValueError("ops 不能为空")
            if len(ops) > 5000:
                raise ValueError("单次最多提交 5000 条")
            normalized = []
            kinds = self._manifest_kinds()
            for i, o in enumerate(ops):
                if not isinstance(o, dict):
                    raise ValueError(f"第 {i + 1} 条操作格式不正确")
                kind = str(o.get("kind") or "").strip()
                ident = str(o.get("id") or "").strip()
                state = str(o.get("state") or "").strip()
                note = str(o.get("note") or "").strip()
                if not apply_review.KIND_RE.match(kind):
                    raise ValueError(f"第 {i + 1} 条资源类型不合法: {kind!r}")
                if not ident or len(ident) > 500:
                    raise ValueError(f"第 {i + 1} 条 id 不合法")
                if state not in ALLOWED_STATES:
                    raise ValueError(f"第 {i + 1} 条状态不合法: {state!r}")
                if len(note) > 200:
                    note = note[:200]
                rec = {"kind": kind, "id": ident, "state": state, "note": note}
                if "pick" in o:
                    pick = str(o.get("pick") or "").strip()
                    if pick and not apply_review.PICK_RE.match(pick):
                        raise ValueError(f"第 {i + 1} 条图标选择不合法: {pick!r}")
                    rec["pick"] = pick
                meta = kinds.get(kind) or {}
                if "choice" in o:
                    choice = str(o.get("choice") or "").strip()
                    if choice and not kinds:
                        raise ValueError("缺少审核数据清单，无法校验判定")
                    if choice and choice not in (meta.get("choices") or []):
                        raise ValueError(f"第 {i + 1} 条判定不合法: {choice!r}")
                    rec["choice"] = choice
                if "edits" in o:
                    raw_edits = o["edits"]
                    if not isinstance(raw_edits, dict) or len(raw_edits) > 30:
                        raise ValueError(f"第 {i + 1} 条修订格式不正确")
                    if not kinds:
                        raise ValueError("缺少审核数据清单，无法校验修订字段")
                    allowed = {f.get("key") for f in (meta.get("editFields") or [])}
                    clean = {}
                    for fk, fv in raw_edits.items():
                        if fk not in allowed:
                            raise ValueError(f"第 {i + 1} 条字段不可编辑: {fk!r}")
                        clean[str(fk)] = str(fv)[:1000]
                    rec["edits"] = clean
                normalized.append(rec)
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_error_json(400, "bad_request", str(exc))
            return

        with APPLY_LOCK:
            current = apply_review.base_of(self.server.state_path)
            if not self._check_baselines(payload):
                return
            try:
                stats, state, warnings = apply_review.apply_operations(
                    self.server.state_path, normalized, self.server.by
                )
            except Exception as exc:  # noqa: BLE001
                self._send_error_json(500, "apply_error", f"写入失败: {exc}")
                return
            regen_ok, regen_error = self._regen()
            new_base = apply_review.base_of(self.server.state_path)

        summary = (f"已审核 {stats['approved']} / 待补充 {stats['todo']} / 需更换 {stats['replace']} / "
                   f"存疑 {stats['doubt']} / 退回 {stats['reverted']} / 图标选择 {stats['picked']}")
        self._send_json(200, {
            "ok": True,
            "summary": summary,
            "dataBase": self._data_base()[0],
            "base": new_base,
            "updated": state.get("updated", ""),
            "items": state.get("items", {}),
            "warnings": warnings,
            "regen": regen_ok,
            "regenError": regen_error,
        })

    def _post_logo_apply(self, payload) -> None:
        """把 state.json 里已选的候选台标落到 raw/（覆盖文件、改 logoSource、删候选）。"""
        ids = payload.get("ids")
        if ids is not None and (not isinstance(ids, list) or any(not isinstance(x, str) for x in ids)):
            self._send_error_json(400, "bad_request", "ids 必须是字符串数组")
            return
        with APPLY_LOCK:
            current = apply_review.base_of(self.server.state_path)
            if not self._check_baselines(payload):
                return
            try:
                result = apply_logo_alternates.adopt_picks(
                    state_path=self.server.state_path, by=self.server.by, ids=ids, regen=False
                )
            except Exception as exc:  # noqa: BLE001
                self._send_error_json(500, "logo_apply_error", f"采纳候选图失败: {exc}")
                return
            regen_ok, regen_error = self._regen()
            state = apply_review.load_state(self.server.state_path)
            new_base = apply_review.base_of(self.server.state_path)
        self._send_json(200, {
            "ok": True,
            "adopted": len(result["adopted"]),
            "numbers": result["adopted"],
            "skipped": result["skipped"],
            "base": new_base,
            "updated": state.get("updated", ""),
            "items": state.get("items", {}),
            "regen": regen_ok,
            "regenError": regen_error,
        })

    def log_message(self, fmt: str, *args) -> None:  # noqa: A003
        sys.stderr.write("[review-server] " + (fmt % args) + "\n")


def _open_later(url: str) -> None:
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()


def main() -> int:
    ap = argparse.ArgumentParser(description="CNRTINFOS 审核页本地直写服务")
    ap.add_argument("--host", default="127.0.0.1", help="监听地址（默认仅本机）")
    ap.add_argument("--port", type=int, default=8765, help="端口（默认 8765）")
    ap.add_argument("--state", default=str(DEFAULT_STATE), help="状态文件路径")
    ap.add_argument("--by", default="dolacmeo", help="审核人，写进 state.json")
    ap.add_argument("--no-regen", action="store_true", help="写入后不重建 tools/review.html")
    ap.add_argument("--open", action="store_true", help="启动后自动打开浏览器")
    args = ap.parse_args()

    state_path = Path(args.state).resolve()
    url = f"http://{args.host}:{args.port}/tools/review.html"

    try:
        httpd = ThreadingHTTPServer((args.host, args.port), ReviewHandler)
    except OSError as exc:
        if args.open:
            try:
                with urllib.request.urlopen(f"http://{args.host}:{args.port}/api/health", timeout=2) as resp:
                    doc = json.loads(resp.read().decode("utf-8"))
                if doc.get("app") == "cnrt-review":
                    print(f"审核服务已在运行：{url}")
                    webbrowser.open(url)
                    return 0
            except Exception:  # noqa: BLE001
                pass
        print(f"无法启动审核服务（{args.host}:{args.port}）：{exc}", file=sys.stderr)
        return 1

    httpd.daemon_threads = True
    httpd.state_path = state_path
    httpd.by = args.by
    httpd.no_regen = args.no_regen

    print("CNRTINFOS 审核服务已启动")
    print("  页面：", url)
    print("  状态：", state_path)
    print("  直写：标记会写入 state.json 并重建 tools/review.html" if not args.no_regen else "  直写：标记只写 state.json（--no-regen）")
    print("  停止：Ctrl+C")
    if args.open:
        _open_later(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
