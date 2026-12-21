"""E13 (Wave 3): WCAG 对比度检查（静态口径）。

ui2 是唯一前端权威（FRONTEND-CANON §0），其调色板必查 fail-closed；
旧 console 三面只作回滚面、在位才查（present-only），删除批落定后
缺席只标注跳过，不挡 ui2 齐全的树（console 退役步3）：
  - ui2-clean/index.html :root（ui2 语义令牌唯一源，必查）
  - console-src/src/styles/tokens.css（旧浅色 token，在位才查）
  - console/theme/jarvis-theme.css :root（旧经典主题，在位才查）
  - console/theme/jarvis-future-theme.css body.jf-on（旧未来主题，在位才查）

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
TOKENS = ROOT / "console-src/src/styles/tokens.css"
CLASSIC = ROOT / "console/theme/jarvis-theme.css"
FUTURE = ROOT / "console/theme/jarvis-future-theme.css"

#: (来源名, 相对路径, 变量块起始串, 是否必查)。ui2 必查；旧三面
#: present-only：在位（含残缺）照查照报，整文件缺席才跳过。
SOURCES = [
    ("ui2", "ui2-clean/index.html", ":root{", True),
    ("ui2dark", "ui2-clean/index.html", 'html[data-theme="dark"]{', True),
    ("tokens", "console-src/src/styles/tokens.css", ":root{", False),
    ("classic", "console/theme/jarvis-theme.css", ":root,", False),
    ("future", "console/theme/jarvis-future-theme.css", "body.jf-on {", False),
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
    ("ui2:--comp-ink", "ui2:--comp-bg", 4.5, "ui2 电脑区正文/底"),
    ("ui2:--comp-muted", "ui2:--comp-bg", 4.5, "ui2 电脑区弱化/底"),
    ("ui2:--focus-ring", "ui2:--paper", 3.0, "ui2 焦点描边/纸底（非文本）"),
]

#: 深色可选主题同 19 对口径必查（默认浅色形态不变）。
UI2_DARK_PAIRS = [
    (fg.replace("ui2:", "ui2dark:"), bg.replace("ui2:", "ui2dark:"),
     thr, use.replace("ui2 ", "ui2深色 "))
    for fg, bg, thr, use in UI2_PAIRS
]

PAIRS = UI2_PAIRS + UI2_DARK_PAIRS + [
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
    ("ui2:--line", "分隔线，非文本"),
    ("ui2:--border-strong", "强边框，非文本"),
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


def check(root: Path | None = None) -> dict:
    base = ROOT if root is None else Path(root)
    palette = {}
    surfaces: dict = {}
    for source, rel, block, required in SOURCES:
        path = base / rel
        if not path.is_file():
            if required:
                raise SystemExit(
                    f"a11y_contrast: ui2 主面缺席 {path}（唯一权威必查）")
            surfaces[source] = False
            continue
        surfaces[source] = True
        for name, value in parse_vars(path, block).items():
            palette[f"{source}:{name}"] = value
    report: dict = {"pairs": [], "failures": [], "non_text": [],
                    "surfaces": surfaces}
    for fg_key, bg_key, minimum, label in PAIRS:
        source = fg_key.split(":", 1)[0]
        if not surfaces.get(source):
            continue  # 旧面整文件缺席：present-only 跳过，不计失败
        if fg_key not in palette or bg_key not in palette:
            raise SystemExit(
                f"a11y_contrast: {label} 变量缺失 {fg_key}/{bg_key}"
                "（在位残缺照报，不弱化）")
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
    for source, present in report["surfaces"].items():
        if not present:
            print(f"[skip] 旧面 {source} 缺席（present-only，不挡 ui2）")
    if report["failures"]:
        print(f"对比度检查：{len(report['failures'])} 对未达标")
        return 1
    print(f"对比度检查：{len(report['pairs'])} 对全部达标")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
