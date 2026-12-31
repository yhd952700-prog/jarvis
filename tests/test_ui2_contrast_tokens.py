"""ui2 工作台设计令牌 WCAG-AA 对比度门禁（2026-12-18 CI 线3）。

背景：公开仓 console-readability job 抓到 ui2 欢迎页两簇低对比——
白字/--amber #c9731d = 3.53、--green #2e9e63/--kind-result-bg = 3.17，
均低于正文 AA 4.5。根因是令牌本身，且 applyTheme() 运行时用
ACCENTS[accent][0] 覆盖 --amber，只改 CSS 令牌不够。本测试把
:root 令牌与 ACCENTS 四个强调色主色一起钉在 AA 线上，防回退；
真实渲染审计仍由 scripts/ops/audit_console_readability.py 在 CI 跑。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-workbench" / "index.html"


def _lum(rgb):
    def f(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2])


def _ratio(fg_hex, bg_hex):
    def hx(s):
        s = s.lstrip("#")
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))

    l1, l2 = _lum(hx(fg_hex)), _lum(hx(bg_hex))
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def _tokens():
    html = INDEX.read_text(encoding="utf-8")
    # 浅色 :root 与深色 html[data-theme="dark"] 两块分开解析：
    # 深色强调色配深色 --on-accent，混解析会把深色值盖到浅底上误报。
    root = re.search(r":root\{(.*?)\nhtml\{color-scheme:light\}", html, re.S)
    assert root, "ui2 index.html 缺 :root 令牌块"
    tokens = dict(re.findall(r"(--[\w-]+):(#[0-9a-fA-F]{6})", root.group(1)))
    m = re.search(r"const ACCENTS=\{([^}]+)\}", html)
    accents = {
        name: (primary, focus)
        for name, primary, focus in re.findall(
            r'(\w+):\["(#[0-9a-fA-F]{6})","(#[0-9a-fA-F]{6})"\]',
            m.group(1) if m else "",
        )
    }
    return tokens, accents


def test_ui2_accent_primaries_carry_white_text_aa():
    """强调色主色是 .btn-p/.create-bot-btn/.send 的底、白字在上。"""
    tokens, accents = _tokens()
    if not accents:
        # 清理版无 ACCENTS 运行时覆盖：直接钉 :root 强调令牌本身。
        accents = {n: (tokens[f"--{n}"], tokens[f"--{n}"])
                   for n in ("amber", "blue", "green", "red")}
    for name, (primary, _focus) in accents.items():
        assert _ratio("#ffffff", primary) >= 4.5, (
            f"ACCENTS.{name} 主色 {primary} 白字对比度 "
            f"{_ratio('#ffffff', primary):.2f} < 4.5"
        )


def test_ui2_kind_tokens_on_light_surfaces_aa():
    """kind 卡标签字（11px/700 正文档）与强调色文字在浅底上须 AA。"""
    tokens, _ = _tokens()
    pairs = [
        ("--amber", "--paper"), ("--amber", "--panel"),
        ("--amber", "--kind-approval-bg"),
        ("--green", "--paper"), ("--green", "--kind-result-bg"),
        ("--blue", "--paper"), ("--blue", "--panel"),
        ("--red", "--paper"), ("--red", "--kind-error-bg"),
    ]
    for fg, bg in pairs:
        ratio = _ratio(tokens[fg], tokens[bg])
        assert ratio >= 4.5, f"{fg} {tokens[fg]} on {bg} {tokens[bg]} = {ratio:.2f} < 4.5"
    # 白字在强调令牌底上（与 ACCENTS 默认 amber 一致性一并钉住）
    for bg in ("--amber", "--green", "--blue", "--red"):
        assert _ratio("#ffffff", tokens[bg]) >= 4.5, bg
    # 深色主题：强调底上是 --on-accent 深字（非白字），同 AA 线；
    # kind 标签在深色 kind 底上亦须 AA。
    html = INDEX.read_text(encoding="utf-8")
    dark_m = re.search(
        r'html\[data-theme="dark"\]\{color-scheme:dark;(.*?)\n\*\{',
        html, re.S)
    assert dark_m, "ui2 index.html 缺深色令牌块"
    dark = dict(re.findall(r"(--[\w-]+):(#[0-9a-fA-F]{6})", dark_m.group(1)))
    for bg in ("--amber", "--green", "--blue", "--red"):
        ratio = _ratio(dark["--on-accent"], dark[bg])
        assert ratio >= 4.5, f"dark on-accent on {bg} {dark[bg]} = {ratio:.2f}"
    for fg, bg in pairs:
        ratio = _ratio(dark[fg], dark[bg])
        assert ratio >= 4.5, f"dark {fg} {dark[fg]} on {bg} {dark[bg]} = {ratio:.2f}"
