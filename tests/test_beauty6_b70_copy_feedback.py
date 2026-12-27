"""beauty6-b70 guards: modal copy buttons must answer the click.

Logic items 072 (a click must visibly react) and 077 (never fake
success): the staged-result webhook-secret copy and the vault-reveal
copy buttons called a fire-and-forget clipboard write -- promise
rejections were swallowed, a missing Clipboard API (non-secure
context) was silent, and the button never changed, so Hughes could
not tell whether a one-time secret was actually copied. The session
island already routes through the sole clipboard authority
(assist chunk copy-to-clipboard) with honest ok/fail wording; the
modal now does the same. Shape unchanged.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend/src/workbench/modal-island.tsx"
HOST = ROOT / "ui2-clean/index.html"
DOC = ROOT / "docs/MASTER-186-CHECKLIST-20261227.md"


def _src():
    return SRC.read_text(encoding="utf-8")


def test_modal_copy_uses_sole_clipboard_authority():
    src = _src()
    assert "navigator.clipboard" not in src  # old silent path deleted
    assert "loadAssist" in src
    assert ".copyText(" in src


def test_copy_button_reports_ok_and_failure():
    src = _src()
    assert "已复制" in src
    assert "复制失败" in src


def test_both_copy_sites_use_feedback_button():
    src = _src()
    assert src.count("<CopyButton") >= 2
    assert "复制密钥" in src


def test_host_built_and_checklist_recorded():
    host = HOST.read_text(encoding="utf-8")
    assert "beauty6-b70" in host
    text = DOC.read_text(encoding="utf-8")
    assert "b70" in text
    assert "- [ ] 072" in text  # partial, not claimed done
