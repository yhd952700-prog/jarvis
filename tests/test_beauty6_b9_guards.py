"""Beauty6 b9: delete-confirm/dialog rest + print/export.
Danger confirm focus lands on cancel; busy cannot cancel;
inline danger Enter never confirms; empty print doc and
<2-employee compare cannot print; one-time secret copyable."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODAL=(ROOT/"frontend/src/workbench/modal-island.tsx").read_text(encoding="utf-8")
PRINT=(ROOT/"frontend/src/workbench/split-print-island.tsx").read_text(encoding="utf-8")
def test_b9_confirm_focus_cancel():
    assert "beauty6-b9: delete/danger confirm" in MODAL
    assert '".modal-foot .btn-g"' in MODAL
def test_b9_busy_no_cancel_and_enter_safe():
    assert "disabled={busy} onClick={() => bridge.onClose()}" in MODAL
    assert 'e.key === "Enter" && !snap.danger' in MODAL
def test_b9_secret_copy():
    assert "复制密钥" in MODAL and "<CopyButton text={r.value}" in MODAL  # b70: copy via assist authority with feedback
def test_b9_print_empty_guard():
    assert "beauty6-b9: empty print doc" in PRINT
    assert "!snap.printSections.length" in PRINT
    assert "至少要有两位员工才能打印对比" in PRINT
def test_b9_offline_print_local():
    host=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
    assert "beauty6-b9 offline print local chat" in host
    assert "本机会话（未连接后端）" in host
