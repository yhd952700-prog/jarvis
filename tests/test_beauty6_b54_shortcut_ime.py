"""beauty6-b54 guards: global shortcuts must not fire while IME
composing or on key auto-repeat.

Hughes uses Chinese IME daily: Ctrl+K / ? / point-chat combo /
tap-card Enter-Space handlers had no isComposing or repeat guard,
so composing keystrokes or holding a key re-opened search /
shortcuts / point-chat and re-activated cards repeatedly.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
WB = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")


def seg(marker, n=700):
    i = HOST.index(marker)
    return HOST[i:i + n]


def test_ctrlk_and_question_skip_composing_and_repeat():
    s = seg('JarvisClean.on(document,"keydown",function(ev){')
    assert "ev.isComposing" in s
    assert "ev.repeat" in s


def test_point_chat_combo_skips_composing_and_repeat():
    i = HOST.index('jarvis-point-chat')
    s = HOST[i-300:i+300]
    assert "e.isComposing" in s
    assert "e.repeat" in s


def test_tap_card_activate_skips_composing_and_repeat():
    i = HOST.index('activate(t)}')
    s = HOST[i-400:i]
    assert "e.isComposing" in s
    assert "e.repeat" in s


def test_both_entries_in_sync():
    assert HOST == WB
