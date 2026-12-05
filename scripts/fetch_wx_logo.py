
# -*- coding: utf-8 -*-
"""公众号头像下载器（抓取链路见 docs/wechat-avatars.md）。

发现账号这一步必须在浏览器侧完成（百度 www 会触发安全验证、搜狗微信返回空壳、
mp.weixin 正文页需要 JS 渲染），本脚本只负责：拿到头像直链后下载、校验、出证据。

用法：
  python scripts/fetch_wx_logo.py --urls tmp/wx-urls.tsv --out tmp/wx-logos --evidence tmp/wx-logos.tsv

urls.tsv 列（制表符）：number<TAB>name<TAB>account<TAB>articleUrl<TAB>avatarUrl
输出：<out>/<台号>.png|jpg；证据表列 number name account articleUrl avatarUrl file bytes width height decision reason
"""
import argparse, re, urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
PNG = b"\x89PNG\r\n\x1a\n"

def dimensions(data):
    if data[:8] == PNG:
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big"), ".png"
    if data[:2] == b"\xff\xd8":
        i = 2
        while i < len(data) - 9:
            if data[i] == 0xFF and data[i + 1] in (0xC0, 0xC1, 0xC2):
                h = int.from_bytes(data[i + 5:i + 7], "big"); w = int.from_bytes(data[i + 7:i + 9], "big")
                return w, h, ".jpg"
            i += 1
        return 0, 0, ".jpg"
    return 0, 0, ""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--urls", required=True)
    ap.add_argument("--out", default="tmp/wx-logos")
    ap.add_argument("--evidence", default="tmp/wx-logos.tsv")
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    rows = [l.rstrip("\n").split("\t") for l in open(args.urls, encoding="utf-8") if l.strip() and not l.startswith("#")]
    with open(args.evidence, "w", encoding="utf-8", newline="\n") as f:
        f.write("number\tname\taccount\tarticleUrl\tavatarUrl\tfile\tbytes\twidth\theight\tdecision\treason\n")
        for r in rows:
            num, name, acc, art, av = (r + [""] * 5)[:5]
            try:
                req = urllib.request.Request(av, headers={"User-Agent": UA, "Referer": "https://mp.weixin.qq.com/"})
                data = urllib.request.urlopen(req, timeout=30).read()
            except Exception as e:
                f.write(f"{num}\t{name}\t{acc}\t{art}\t{av}\t\t0\t0\t0\treject\tdownload:{type(e).__name__}\n")
                continue
            w, h, ext = dimensions(data)
            if not ext:
                f.write(f"{num}\t{name}\t{acc}\t{art}\t{av}\t\t{len(data)}\t0\t0\treject\tnot-png-jpeg\n")
                continue
            p = out / (num + ext); p.write_bytes(data)
            ok = w >= 100 and h >= 100
            f.write(f"{num}\t{name}\t{acc}\t{art}\t{av}\t{p}\t{len(data)}\t{w}\t{h}\t{'accept' if ok else 'reject'}\t{'ok' if ok else 'small'}\n")
    print("done ->", args.evidence)

if __name__ == "__main__":
    main()
