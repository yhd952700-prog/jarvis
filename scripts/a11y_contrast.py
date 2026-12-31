"""E13 (Wave 3): WCAG 对比度检查（静态口径）。

ui2 是唯一前端权威（FRONTEND-CANON §0），其调色板必查 fail-closed：
  - ui2-clean/index.html :root（ui2 语义令牌唯一源，必查）
  - ui2-clean/index.html html[data-theme="dark"]（深色主题，必查）
旧 console 三面已于 2026-12-24 原子删除（335fdc389），present-only
分支随之退役（2026-12-25 补丁重叠复核 A 片）。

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
UI2 = ROOT / "ui2-clean/index.html"
#: (来源名, 相对路径, 变量块起始串, 是否必查)。ui2 两面均必查。
SOURCES = [
    ("ui2", "ui2-clean/index.html", ":root{", True),
    ("ui2dark", "ui2-clean/index.html", 'html[data-theme="dark"]{', True),
]

#: (前景变量, 背景变量, 门限, 用途) —— 变量名以前缀区分来源文件。
#: ui2 对按实有 color: 用法选（正文/次要/弱化/强调/语义色在
#: paper/panel 主底上；on-ink/on-accent 在其墨/强调底上；焦点非文本）。
UI2_PAIRS = [
    ("ui2:--ink", "ui2:--paper", 4.5, "ui2 正文/纸底"),
    ("ui2:--ink", "ui2:--panel", 4.5, "ui2 正文/面板"),
    ("ui2:--ink", "ui2:--surface-selected", 4.5, "ui2 正文/选中面"),
    ("ui2:--ink2", "ui2:--paper", 4.5, "ui2 次要文字/纸底"),
    ("ui2:--ink2", "ui2:--panel", 4.5, "ui2 次要文字/面板"),
    ("ui2:--ink3", "ui2:--paper", 4.5, "ui2 弱化文字/纸底"),
    ("ui2:--ink3", "ui2:--panel", 4.5, "ui2 弱化文字/面板"),
    ("ui2:--amber", "ui2:--paper", 4.5, "ui2 强调文字/纸底"),
    ("ui2:--amber", "ui2:--panel", 4.5, "ui2 强调文字/面板"),
    ("ui2:--green", "ui2:--paper", 4.5, "ui2 成功文字/纸底"),
    ("ui2:--blue", "ui2:--paper", 4.5, "ui2 信息文字/纸底"),
    ("ui2:--red", "ui2:--paper", 4.5, "ui2 危险文字/纸底"),
    ("ui2:--err-ink", "ui2:--panel", 4.5, "ui2 错误文字/面板"),
    ("ui2:--note-ink", "ui2:--panel", 4.5, "ui2 批注文字/面板"),
    ("ui2:--on-ink", "ui2:--ink", 4.5, "ui2 墨钮文字/墨底"),
    ("ui2:--on-accent", "ui2:--amber", 4.5, "ui2 强调钮文字/强调底"),
    ("ui2:--comp-ink", "ui2:--panel", 4.5, "ui2 电脑区正文/底"),  # comp-bg merged into panel
    ("ui2:--ink3", "ui2:--panel", 4.5, "ui2 电脑区弱化/底"),  # ci5别名合并 comp-muted=ink3; comp-bg merged into panel
    ("ui2:--focus-ring", "ui2:--paper", 3.0, "ui2 焦点描边/纸底（非文本）"),
]

#: 深色可选主题同 19 对口径必查（默认浅色形态不变）。
UI2_DARK_PAIRS = [
    (fg.replace("ui2:", "ui2dark:"), bg.replace("ui2:", "ui2dark:"),
     thr, use.replace("ui2 ", "ui2深色 "))
    for fg, bg, thr, use in UI2_PAIRS
]

PAIRS = UI2_PAIRS + UI2_DARK_PAIRS

#: 声明了但不作文字使用的色（只列出，不进门限）。
NON_TEXT = [
    ("ui2:--line", "分隔线，非文本"),
    ("ui2:--border-strong", "强边框，非文本"),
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


def check(root: Path | None = None) -> dict:
    base = ROOT if root is None else Path(root)
    palette = {}
    surfaces: dict = {}
    for source, rel, block, required in SOURCES:
        path = base / rel
        if not path.is_file():
            raise SystemExit(
                f"a11y_contrast: ui2 主面缺席 {path}（唯一权威必查）")
        surfaces[source] = True
        for name, value in parse_vars(path, block).items():
            palette[f"{source}:{name}"] = value
    report: dict = {"pairs": [], "failures": [], "non_text": [],
                    "surfaces": surfaces}
    for fg_key, bg_key, minimum, label in PAIRS:
        source = fg_key.split(":", 1)[0]
        if fg_key not in palette or bg_key not in palette:
            raise SystemExit(
                f"a11y_contrast: {label} 变量缺失 {fg_key}/{bg_key}"
                "（残缺照报，不弱化）")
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
