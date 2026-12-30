"""Five-pages dual-end screenshot comparison (Hughes 2026-12-30).

Desktop + mobile, light + dark, all five pages; 定版 workbench
untouched, host switch waits for Hughes's nod. No fake screenshots:
when no browser is available the comparison page says so honestly
and the capture script fails closed instead of inventing images.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/five_pages_screenshots.py"
PAGE = ROOT / "docs/five-pages-comparison-20261230.html"
DOC = ROOT / "docs/FIVE-PAGES-20261230.md"
PAGES = ("apps", "skills", "tools", "channels", "memory")


def test_capture_script_dual_end_themes_five_pages():
    src = SCRIPT.read_text(encoding="utf-8")
    for page in PAGES:
        assert page in src, page
    # desktop + mobile viewports, light + dark themes
    assert "1440" in src and "390" in src
    assert "light" in src and "dark" in src
    # real CLI only (doc-audit lesson: no fake parameters)
    assert "--url" in src and "--out" in src and "--check" in src
    # fail closed without a browser, never invent a screenshot
    assert "playwright" in src.lower()
    assert "SystemExit" in src


def test_comparison_page_honest_and_shape_unchanged():
    html = PAGE.read_text(encoding="utf-8")
    for title in ("连接应用", "技能", "工具", "聊天渠道", "记忆·知识"):
        assert title in html, title
    assert "桌面" in html and "手机" in html
    assert "定版" in html and "点头" in html
    # honest about screenshot state, no pinned catalogue counts
    assert "未截图" in html or "five-pages-shots/" in html
    assert "668" not in html and "796" not in html


def test_doc_registers_comparison_batch():
    doc = DOC.read_text(encoding="utf-8")
    assert "five-pages-comparison-20261230.html" in doc
    assert "five_pages_screenshots.py" in doc
    assert "Hughes" in doc and "点头" in doc


def test_batch8_system_chrome_and_real_shots_honest():
    src = SCRIPT.read_text(encoding="utf-8")
    # system Chrome instead of downloading a browser (quota lesson)
    assert "--executable" in src
    assert "executable_path" in src
    html = PAGE.read_text(encoding="utf-8")
    # batch8 was no-shot; batch9 landed real shots (see below)
    assert "five-pages-shots/" in html
    assert "非宿主实机" in html
    assert "data-jc-five-page" in html
    doc = DOC.read_text(encoding="utf-8")
    assert "batch8" in doc


def test_batch9_real_shots_landed():
    shots = ROOT / "docs/five-pages-shots"
    names = [f"{p}-{e}-{t}.png" for p in PAGES
             for e in ("desktop", "mobile") for t in ("light", "dark")]
    assert len(names) == 20
    for name in names:
        data = (shots / name).read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n", name
        assert len(data) > 2000, name
    html = PAGE.read_text(encoding="utf-8")
    assert "batch9" in html and "20 张" in html
    assert "非宿主实机" in html
    doc = DOC.read_text(encoding="utf-8")
    assert "batch9" in doc
