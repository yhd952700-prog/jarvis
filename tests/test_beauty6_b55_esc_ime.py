"""beauty6-b55 guards: host Escape handlers must not fire while IME
composing.

Hughes uses Chinese IME daily: pressing Escape to cancel a
composition candidate also closed menus/modals/the split-print view
and triggered back-navigation, losing the input context. b54 guarded
Ctrl+K/?/point-chat/tap-card; the three host Escape handlers were
the residual.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
WB = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")


def test_shell_escape_skips_composing():
    i = HOST.index('JarvisClean.on(document,"keydown",e=>{if(e.isComposing||e.repeat)return;')
    s = HOST[i:i + 400]
    assert "e.isComposing" in s


def test_split_print_escape_skips_composing():
    i = HOST.index("window.jcSplitPrint=")
    s = HOST[i:i + 300]
    assert "ev.isComposing" in s


def test_back_nav_escape_skips_composing():
    i = HOST.index('var menu=document.querySelector("#menuPop.on')
    s = HOST[i - 300:i]
    assert "e.isComposing" in s


def test_both_entries_in_sync():
    assert HOST == WB
