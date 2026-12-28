"""E12 语言覆盖检查：ui2 核心面中文文案是否都有 EN。

ui2 是唯一前端权威（FRONTEND-CANON §0）：ui2-clean/index.html 必查
fail-closed。宿主可读段（islands bundle 是 frontend/src 生成物不
重复扫）+ 懒加载宿主设置 chunk ui2-clean/assets/host-settings.js
（present-only，在位才查、缺席跳过）+ frontend/src 字面量/JSX
文本 + HTML 文本/属性，对照 frontend/src/workbench/locales/en.json
设门——静态串必须有词条、动态模板参数化后必须有词条、词条值不得
含中文。旧 console 两树已于 2026-12-24 原子删除（335fdc389），其
present-only 覆盖分支随之退役（2026-12-25 补丁重叠复核 A 片）。

用法：venv-v6/bin/python scripts/i18n_coverage.py [--json]
退出码 0 = ui2 核心面零缺失。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UI2_INDEX = "ui2-clean/index.html"
#: JSX 文本子节点里疑似代码的片段，不作翻译候选。
_JSX_NOISE = (";", "//", "=>", "&&", "||", "==", "!=", ">=", "<=", "(", ")",
              "[", "]", "`", "$", "+", "*", "?", "=", "\n", "function", "return",
              "const ", "let ", "var ", "import ", "export ")
CJK = re.compile(r"[\u4e00-\u9fff]")

#: --- ui2 English 守卫（global29 分片D） ---
#: 唯一权威 ui2-clean/index.html 的 islands bundle 是 frontend/src 的
#: 生成物（重复面不扫）；宿主可读段（JarvisClean 地基起）+ 懒加载
#: 宿主设置 chunk（host-settings.js，手写宿主面非生成物，present-only
#: 在位才查）+ frontend/src 字面量/JSX 文本 + HTML 文本/属性，对照
#: locales/en.json 设门：静态串必须有词条，动态模板参数化
#: （${}→{{vN}}）后必须有词条。压缩包/依赖里的假字面量（代码残片）
#: 按 _CODEISH 排除并计数登记。
EN_JSON = "frontend/src/workbench/locales/en.json"
HOST_SETTINGS_JS = "ui2-clean/assets/host-settings.js"
_CODEISH = ("function", "=>", "const ", "return ", ".jsx(", "children:",
            "querySelector", "addEventListener",
            # ci26: CSS selector fragments (img[alt*=..] /
            # [aria-label='..']), not UI text; the labelled text
            # itself is scanned and gated separately.
            "img[", "[aria-label=")
# ci26: generated bilingual catalog data (name/category/en-desc/
# zh-name/zh-one-liner columns). EN mode renders the en columns
# (skills-island skillLangEn branch), so the zh columns are data,
# not untranslated UI literals; parity is gated by b13/b14.
_GENERATED_CATALOGS = ("skill-catalog.ts",)


def _scan_strings(src: str) -> set:
    """字符扫描提取字符串字面量（跳注释，模板串保留 ${} 原样）。"""
    out = set()
    i, n = 0, len(src)
    while i < n:
        if src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if src.startswith("<!--", i):
            j = src.find("-->", i + 4)
            i = n if j < 0 else j + 3
            continue
        c = src[i]
        if c in "\"'`":
            j, buf = i + 1, []
            while j < n:
                ch = src[j]
                if ch == "\\":
                    buf.append(src[j:j + 2])
                    j += 2
                    continue
                if c == "`" and src.startswith("${", j):
                    depth, k = 1, j + 2
                    while k < n and depth:
                        if src[k] == "{":
                            depth += 1
                        elif src[k] == "}":
                            depth -= 1
                        k += 1
                    buf.append(src[j:k])
                    j = k
                    continue
                if ch == c or (c != "`" and ch == "\n"):
                    break
                buf.append(ch)
                j += 1
            text = "".join(buf).strip()
            if text and CJK.search(text):
                out.add(text)
            i = j + 1
            continue
        i += 1
    return out


def _parameterize(template: str) -> str:
    out, i, num = [], 0, 0
    while i < len(template):
        if template.startswith("${", i):
            depth, j = 1, i + 2
            while j < len(template) and depth:
                if template[j] == "{":
                    depth += 1
                elif template[j] == "}":
                    depth -= 1
                j += 1
            num += 1
            out.append("{{v%d}}" % num)
            i = j
        else:
            out.append(template[i])
            i += 1
    return "".join(out)


def check_ui2_english(base: Path) -> dict:
    en_path = base / EN_JSON
    if not en_path.is_file():
        raise SystemExit(f"i18n_coverage: en 词典缺席 {en_path}（必查）")
    en = json.loads(en_path.read_text(encoding="utf-8"))
    literals = set()
    host = (base / UI2_INDEX).read_text(encoding="utf-8")
    marker = host.find("JarvisClean 地基")
    host_src = host[marker:] if marker >= 0 else host
    literals |= _scan_strings(host_src)
    # 懒加载宿主设置 chunk：present-only（稀疏检出缺席不挡门），
    # 在位则其 CJK 字面量与宿主可读段同一 EN 门槛。
    host_settings = base / HOST_SETTINGS_JS
    if host_settings.is_file():
        literals |= _scan_strings(
            host_settings.read_text(encoding="utf-8"))
    fe_root = base / "frontend" / "src"
    for path in sorted(fe_root.rglob("*")):
        if path.suffix not in (".ts", ".tsx") or "locales" in path.parts:
            continue
        if path.name in _GENERATED_CATALOGS:
            continue
        literals |= _scan_strings(path.read_text(encoding="utf-8"))
        if path.suffix == ".tsx":
            src = path.read_text(encoding="utf-8")
            for m in re.finditer(r">([^<>{}]+)[<{]|\}([^<>{}]+)<", src):
                text = " ".join((m.group(1) or m.group(2)).split())
                if (text and CJK.search(text)
                        and not any(x in text for x in _JSX_NOISE)):
                    literals.add(text)
    body = re.sub(r"<script.*?</script>", "", host, flags=re.S)
    body = re.sub(r"<style.*?</style>", "", body, flags=re.S)
    for m in re.finditer(r">([^<>]+)<", body):
        text = " ".join(m.group(1).split())
        if text and CJK.search(text):
            literals.add(text)
    for m in re.finditer(r'(?:title|placeholder|aria-label)="([^"]*)"', body):
        if CJK.search(m.group(1)):
            literals.add(m.group(1).strip())
    missing_static, missing_dynamic, codeish = [], [], 0
    for literal in sorted(literals):
        if literal in en:
            continue
        if any(x in literal for x in _CODEISH) or (
                # ci26: HTML markup fragments; inner text nodes are
                # scanned and gated separately.
                "<" in literal and (">" in literal or ";" in literal
                                    or "}" in literal)):
            codeish += 1
            continue
        if "${" in literal:
            parameterized = _parameterize(literal)
            # 静态部无中文（如 {{v1}} · {{v2}}）：值是数据/标签，
            # 在源头翻译，不设参数化词条（恒等模式会挡碎片组合）。
            if CJK.search(parameterized) and parameterized not in en:
                missing_dynamic.append(literal)
        else:
            missing_static.append(literal)
    return {
        "en_entries": len(en),
        "en_values_cjk": sum(1 for v in en.values() if CJK.search(v)),
        "ui2_literals": len(literals),
        "ui2_missing_static": missing_static,
        "ui2_missing_dynamic": missing_dynamic,
        "ui2_codeish_excluded": codeish,
        "ui2_pattern_entries": sum(1 for k in en if "{{" in k),
    }


def check(root: Path | None = None) -> dict:
    base = ROOT if root is None else Path(root)
    ui2_path = base / UI2_INDEX
    if not ui2_path.is_file():
        raise SystemExit(
            f"i18n_coverage: ui2 主面缺席 {ui2_path}（唯一权威必查）")
    report: dict = {
        "surfaces": {"ui2": True},
        # ui2 English 守卫：宿主可读段+host-settings chunk（present-only）
        # +frontend/src 对 en.json 设门。
        **check_ui2_english(base),
    }
    report["ui2_cjk_literals"] = report["ui2_literals"]
    return report


def main(argv: list) -> int:
    report = check()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print(f"ui2 English 守卫：en 词条 {report['en_entries']}（参数化 "
              f"{report['ui2_pattern_entries']}，值含中文 {report['en_values_cjk']}）"
              f"· CJK 字面量 {report['ui2_literals']} · 静态缺失 "
              f"{len(report['ui2_missing_static'])} · 动态缺失 "
              f"{len(report['ui2_missing_dynamic'])} · 代码残片排除 "
              f"{report['ui2_codeish_excluded']}")
        for item in report["ui2_missing_static"]:
            print(f"  ui2 缺失静态串：{item!r}")
        for item in report["ui2_missing_dynamic"]:
            print(f"  ui2 缺失动态串：{item!r}")
    ui2_ok = (not report["ui2_missing_static"]
              and not report["ui2_missing_dynamic"]
              and report["en_values_cjk"] == 0)
    return 0 if ui2_ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
