"""Five-pages shell (Hughes 2026-12-30): mascot family + dark/mobile
full-state header shared by all five islands; host switch waits for
Hughes, 定版 untouched. Registry is sole authority, count never pinned."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
ISLANDS = {
    "apps-island.tsx": "连接应用",
    "skill-run-island.tsx": "技能",
    "tools-run-island.tsx": "工具",
    "channels-island.tsx": "聊天渠道",
    "memory-island.tsx": "记忆·知识",
}

def test_shell_reads_mascot_registry_not_hardcoded():
    src = (WB / "five-pages-shell.tsx").read_text(encoding="utf-8")
    assert "__JARVIS_MASCOT_FAMILY__" in src
    assert "MASCOT_FAMILY_GLOBAL" in src
    # family size comes from the registry, never a pinned literal
    assert ".slice(0, 14)" not in src and "length === 14" not in src
    assert 'data-jc-five-page' in src
    # no second style channel / no HTML-string channel in the shell
    assert "<style" not in src and "dangerouslySetInnerHTML" not in src

def test_all_five_islands_mount_inside_shell():
    for name, title in ISLANDS.items():
        src = (WB / name).read_text(encoding="utf-8")
        assert "FivePageShell" in src, name
        assert title in src, (name, title)

def test_shell_css_dark_mobile_states():
    html = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    assert ".jc-five-head" in html
    assert ".jc-five-family" in html
    # themed through host variables (dark follows host), not hard colours
    block = html[html.index(".jc-five-head"):html.index(".jc-five-head") + 1600]
    assert "var(--" in block
    assert "@media(max-width:760px)" in html[html.index(".jc-five-head"):]
