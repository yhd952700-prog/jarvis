"""Beauty5 batch12 guard: nochange/notfound deep-dive anchors.

Batch12 re-probed every batch11 sweep no-visible-change / not-found
item (desktop 30, mobile 19) in a fresh context with a real click
and rich before/after state. Classification: skip-link (keyboard
focus+hash), already-selected bot/tab, suggestion chips and task
entries (batch11 not-found was sweep-order consumption, fresh
clicks all work), attach (file chooser), voice (honest toast),
right-zone six keys (toast queued behind the creation toast),
React Flow zoom/fit (viewport transform) + attribution (external
popup, target=_blank), org/connect comboboxes (aria-expanded +
options), connect folds (details open/close), model fetch/connect
(honest toast). One true defect: the crawl visibility rule counted
closed-<details> descendants as visible (Chrome gives them a rect),
so fold-hidden selects (协议 / 自动选模型开关, both ends) were swept
by JS click through the closed fold; fixed in the programme crawl
(enum-3) with a synthetic regression. Pin the surfaces that
classification rests on so they cannot silently vanish.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(
    encoding="utf-8", errors="ignore")
CONNECT = (ROOT / "frontend/src/workbench/connect-island.tsx").read_text(
    encoding="utf-8")
VOICE = (ROOT / "frontend/src/workbench/voice-island.tsx").read_text(
    encoding="utf-8")


def test_skip_link_target_focusable():
    assert 'class="jc-skip" href="#view-chat"' in INDEX
    assert 'id="view-chat" tabindex="-1"' in INDEX


def test_connect_folds_and_hidden_selects_present():
    # The two fold-hidden selects batch12 classified: they live inside
    # closed-by-default <details> folds and open only via the summary.
    assert "<summary>高级设置（一般不用改）</summary>" in CONNECT
    assert "<summary>员工模型绑定与自动选模型</summary>" in CONNECT
    assert 'aria-label="协议"' in CONNECT
    assert 'aria-label="自动选模型开关"' in CONNECT


def test_voice_off_honest_disabled_with_toast_path():
    assert "aria-disabled={off || undefined}" in VOICE
    assert "语音未连接后端，连接后才能用语音输入" in INDEX
