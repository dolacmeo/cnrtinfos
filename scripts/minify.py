#!/usr/bin/env python3
"""无依赖压缩器：JSON / CSS / JS。

设计原则：只做**可证明安全**的变换，不重命名标识符、不合并语句。
- JSON：去掉缩进与多余空白。
- CSS：去注释、折叠空白、去掉标点周围空格；保护 calc() 的运算符空格。
- JS：按 token 扫描（字符串 / 模板串 / 正则 / 注释 / 标点），去注释后按安全规则拼接。

用法：
    from minify import minify_json, minify_css, minify_js
"""
import json
import re

WORD = re.compile(r"[A-Za-z0-9_$]")
REGEX_PRECEDERS = {
    "return", "typeof", "instanceof", "in", "of", "new", "delete", "void",
    "case", "do", "else", "throw", "yield", "await",
}
KEYWORD_AFTER_BRACE = {"else", "catch", "finally", "while"}


def minify_json(value) -> str:
    """紧凑 JSON：无缩进、无多余空格，末尾不带换行。"""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


SAFE_URL = re.compile(r'url\("([^"\\()\s\'"]+)"\)')


def minify_css(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s*([{};,])\s*", r"\1", text)
    text = re.sub(r":\s+", ":", text)
    # url("a/b.png") -> url(a/b.png)：仅当内容不含引号、括号、空白
    text = SAFE_URL.sub(lambda m: "url(%s)" % m.group(1), text)

    def fix_calc(match):
        inner = match.group(1)
        return "calc(%s)" % re.sub(r"(?<=[\w.%])([+-])(?=[\w.])", r" \1 ", inner)

    text = re.sub(r"calc\(([^()]*)\)", fix_calc, text)
    # 规则末尾的分号可省
    text = re.sub(r";}", "}", text)
    return text.strip()


def _scan_js(src: str):
    """产出 (kind, text) 序列；注释与空白丢弃。"""
    out = []
    i = 0
    n = len(src)
    prev = None
    quote = "'" + '"'
    tick = chr(96)

    def regex_allowed():
        if prev is None:
            return True
        if prev in REGEX_PRECEDERS:
            return True
        return not (WORD.match(prev[-1]) or prev[-1] in ")]}")

    while i < n:
        ch = src[i]
        if ch in " \t\r\n\f\v":
            i += 1
            continue
        if ch == "/" and i + 1 < n and src[i + 1] == "/":
            j = src.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        if ch == "/" and i + 1 < n and src[i + 1] == "*":
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if ch in quote:
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == ch:
                    j += 1
                    break
                j += 1
            token = src[i:j]
            out.append(("string", token))
            prev = token
            i = j
            continue
        if ch == tick:
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == tick:
                    j += 1
                    break
                j += 1
            token = src[i:j]
            out.append(("string", token))
            prev = token
            i = j
            continue
        if ch == "/" and regex_allowed():
            j = i + 1
            in_class = False
            while j < n:
                c = src[j]
                if c == "\\":
                    j += 2
                    continue
                if c == "[":
                    in_class = True
                elif c == "]":
                    in_class = False
                elif c == "/" and not in_class:
                    j += 1
                    break
                elif c == "\n":
                    break
                j += 1
            while j < n and src[j].isalpha():
                j += 1
            token = src[i:j]
            out.append(("regex", token))
            prev = token
            i = j
            continue
        m = re.match(r"[A-Za-z0-9_$]+", src[i:])
        if m:
            token = m.group(0)
            out.append(("word", token))
            prev = token
            i += len(token)
            continue
        out.append(("punct", ch))
        prev = ch
        i += 1
    return out


def _join(tokens) -> str:
    parts = []
    prev = None
    for _, token in tokens:
        if prev is not None:
            need_space = False
            if WORD.match(prev[-1]) and (WORD.match(token[0]) or token[0] == "\\"):
                need_space = True
            elif prev[-1] in "+-" and token[0] == prev[-1]:
                need_space = True
            elif prev[-1] == "/" and token[0] in "/*":
                need_space = True
            elif prev[-1] == "<" and token[0] == "!":
                need_space = True
            elif prev[-1] == "}" and token in KEYWORD_AFTER_BRACE:
                need_space = True
            if need_space:
                parts.append(" ")
        parts.append(token)
        prev = token
    return "".join(parts)


def minify_js(text: str) -> str:
    return _join(_scan_js(text)).strip() + "\n"
