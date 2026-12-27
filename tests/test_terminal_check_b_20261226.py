"""Terminal check b guards: detection entries fail closed on garbage."""
from src.computer.terminal.detection import (
    detect_dangerous_command, detect_hardline_command, hardline_scan_incomplete)
from src.computer.terminal.detection.patterns import detect_content_rule_keys
from src.computer.terminal.detection.remote_vcs import detect_remote_writes
from src.computer.terminal.path_utils import sanitize_task_id_for_path
from src.computer.terminal.risk import assess_command

BAD = [None, 123, True, b"rm -rf /", ["rm -rf /"], {"x": 1},
       "echo \ud800", "rm -rf /\x00", "x" * 100_001]


def test_detection_entries_fail_closed_not_crash():
    for bad in BAD:
        hard, desc = detect_hardline_command(bad)
        assert hard is True and desc
        danger, key, desc2 = detect_dangerous_command(bad)
        assert danger is True and key and desc2
        assert hardline_scan_incomplete(bad) is True
        assert detect_remote_writes(bad)  # non-empty: human approval
        assert detect_content_rule_keys(bad) == []


def test_detection_valid_commands_unchanged():
    assert detect_hardline_command("echo hi") == (False, None)
    assert detect_dangerous_command("echo hi") == (False, None, None)
    assert hardline_scan_incomplete("echo hi") is False
    assert detect_remote_writes("echo hi") == []
    assert detect_hardline_command("rm -rf /")[0] is True
    assert assess_command("echo \ud800").risk == "dangerous"


def test_sanitize_surrogate_never_crashes():
    out = sanitize_task_id_for_path("a\ud800b")
    assert out and "/" not in out and "\ud800" not in out
    assert sanitize_task_id_for_path("task-1") == "task-1"
    assert sanitize_task_id_for_path("..") not in {".", ".."}
