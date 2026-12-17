"""E13 (Wave 3): WCAG 对比度检查（静态口径）。

解析三处声明的调色板并计算文本对比度（WCAG 2.1 AA）：
  - console-src/src/styles/tokens.css（浅色设计 token 基准）
  - console/theme/jarvis-theme.css :root（经典 espresso，默认主题）
  - console/theme/jarvis-future-theme.css body.jf-on（未来主题）

只查声明的文本对（前景色在背景色上的真实用法）；装饰色（品牌冰川蓝、
分隔线）与未在源码中作文字使用的 token 不进门限，只列出供复核。
门限：正文/小字 4.5:1，大字（>=18pt 或 >=14pt 加粗）3:1，焦点描边（非文本）3:1。
用法：python scripts/a11y_contrast.py [--json]
exit 0 iff 全部文本对达标。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = ROOT / "console-src/src/styles/tokens.css"
CLASSIC = ROOT / "console/theme/jarvis-theme.css"
FUTURE = ROOT / "console/theme/jarvis-future-theme.css"

#: (前景变量, 背景变量, 门限, 用途) —— 变量名以前缀区分来源文件。
PAIRS = [
    # tokens.css 浅色基准（小字正文）。
    ("tokens:--jarvis-ink", "tokens:--jarvis-bg", 4.5, "token 正文/白底"),
    ("tokens:--jarvis-ink-2", "tokens:--jarvis-bg", 4.5, "token 次要文字/白底"),
    ("tokens:--jarvis-ink-2", "tokens:--jarvis-card", 4.5, "token 次要文字/浅灰卡"),
    ("tokens:--jarvis-accent-ink", "tokens:--jarvis-bg", 4.5, "token 强调文字/白底"),
    ("tokens:--jarvis-accent-ink", "tokens:--jarvis-card", 4.5, "token 强调文字/浅灰卡"),
    # 经典主题（默认）：正文/次要/弱化文字在底色与面板色上。
    ("classic:--os-text", "classic:--os-bg", 4.5, "经典 正文/底色"),
    ("classic:--os-text", "classic:--os-panel", 4.5, "经典 正文/面板"),
    ("classic:--os-text", "classic:--os-panel-2", 4.5, "经典 正文/面板2"),
    ("classic:--os-text-dim", "classic:--os-bg", 4.5, "经典 次要文字/底色"),
    ("classic:--os-text-dim", "classic:--os-panel", 4.5, "经典 次要文字/面板"),
    ("classic:--os-text-faint", "classic:--os-bg", 4.5, "经典 弱化文字/底色"),
    ("classic:--os-text-faint", "classic:--os-panel", 4.5, "经典 弱化文字/面板"),
    ("classic:--os-accent-text", "classic:--os-bg", 4.5, "经典 强调文字/底色"),
    ("classic:--os-accent-text", "classic:--os-panel", 4.5, "经典 强调文字/面板"),
    ("classic:--os-on-accent", "classic:--os-accent", 4.5, "经典 强调钮文字/强调底"),
    ("classic:--os-focus", "classic:--os-bg", 3.0, "经典 焦点描边/底色（非文本）"),
    # 未来主题：同上。
    ("future:--os-text", "future:--os-bg", 4.5, "未来 正文/底色"),
    ("future:--os-text", "future:--os-panel", 4.5, "未来 正文/面板"),
    ("future:--os-text", "future:--os-panel-2", 4.5, "未来 正文/面板2"),
    ("future:--os-text-dim", "future:--os-bg", 4.5, "未来 次要文字/底色"),
    ("future:--os-text-dim", "future:--os-panel", 4.5, "未来 次要文字/面板"),
    ("future:--os-text-faint", "future:--os-bg", 4.5, "未来 弱化文字/底色"),
    ("future:--os-text-faint", "future:--os-panel", 4.5, "未来 弱化文字/面板"),
    ("future:--os-accent-text", "future:--os-bg", 4.5, "未来 强调文字/底色"),
    ("future:--os-accent-text", "future:--os-panel", 4.5, "未来 强调文字/面板"),
    ("future:--os-on-accent", "future:--os-accent", 4.5, "未来 强调钮文字/强调底"),
    ("future:--os-focus", "future:--os-bg", 3.0, "未来 焦点描边/底色（非文本）"),
]

#: 声明了但不作文字使用的色（只列出，不进门限）。
NON_TEXT = [
    ("tokens:--jarvis-accent", "仅作装饰/焦点底色，不作正文"),
    ("tokens:--jarvis-glacier", "品牌标志冰川蓝，装饰"),
    ("tokens:--jarvis-line", "分隔线，非文本"),
    ("classic:--os-border", "边框，非文本"),
    ("future:--os-border", "边框，非文本"),
]

_VAR = re.compile(r"(--[\w-]+)\s*:\s*(#[0-9A-Fa-f]{3,6})\b")


def parse_vars(path: Path, block_start: str) -> dict:
    text = path.read_text(encoding="utf-8")
    idx = text.find(block_start)
    if idx < 0:
        raise SystemExit(f"a11y_contrast: {path} 找不到 {block_start!r}")
    end = text.find("}", idx)
    return dict(_VAR.findall(text[idx:end]))


def _channel(c: int) -> float:
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hexcolor: str) -> float:
    h = hexcolor.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast(fg: str, bg: str) -> float:
    la, lb = luminance(fg), luminance(bg)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def check() -> dict:
    palette = {}
    for source, path, block in [
        ("tokens", TOKENS, ":root{"),
        ("classic", CLASSIC, ":root,"),
        ("future", FUTURE, "body.jf-on {"),
    ]:
        for name, value in parse_vars(path, block).items():
            palette[f"{source}:{name}"] = value
    report: dict = {"pairs": [], "failures": [], "non_text": []}
    for fg_key, bg_key, minimum, label in PAIRS:
        fg, bg = palette[fg_key], palette[bg_key]
        ratio = contrast(fg, bg)
        row = {"label": label, "fg": fg, "bg": bg,
               "ratio": round(ratio, 2), "min": minimum,
               "ok": ratio >= minimum}
        report["pairs"].append(row)
        if not row["ok"]:
            report["failures"].append(row)
    for key, note in NON_TEXT:
        report["non_text"].append({"key": key, "value": palette.get(key),
                                   "note": note})
    return report


def main(argv) -> int:
    report = check()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if not report["failures"] else 1
    for row in report["pairs"]:
        mark = "PASS" if row["ok"] else "FAIL"
        print(f"[{mark}] {row['label']}: {row['fg']} on {row['bg']} "
              f"= {row['ratio']:.2f} (min {row['min']})")
    for item in report["non_text"]:
        print(f"[info] {item['key']} = {item['value']}（{item['note']}）")
    if report["failures"]:
        print(f"对比度检查：{len(report['failures'])} 对未达标")
        return 1
    print(f"对比度检查：{len(report['pairs'])} 对全部达标")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
