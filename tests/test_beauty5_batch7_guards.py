"""Beauty5 batch7 guard: settings deep-search fold anchor must open.

Real-click finding: host onFold recorded state without re-render, so
the hit highlighted but the fold stayed closed. Pin the re-render.
"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/assets/host-settings.js").read_text(
    encoding="utf-8", errors="ignore")
SEC = (ROOT / "ui2-clean/assets/secondary-islands.js").read_text(
    encoding="utf-8", errors="ignore")


def test_onfold_programmatic_open_rerenders():
    assert "details[data-fold-id=" in HOST
    assert "el.open!==open" in HOST
    assert "window.renderSettings" in HOST


def test_search_anchor_still_wired():
    assert "\u641c\u7d22\u8bbe\u7f6e" in SEC
    assert "set-search-hit" in SEC
    assert "\u6ca1\u6709\u5339\u914d\u7684\u8bbe\u7f6e" in SEC
