"""shell-check-f: detection shell residual shapes judged (2026-12-27).

mask_code_consumers="false" was truthy, so a security scanner
asking to keep python heredoc bodies visible got them blanked;
code_consumers="false" likewise dropped code bodies.  Non-string
commands crashed or read as fake-empty (no heredoc bodies), and
_shell_tokens_with_spans start=-1/True wrapped into the segment
with fabricated spans.  Flags only read real True, commands are
exact str, garbage spans/tokens read None (caller fail-closed).
"""
import pytest

from src.computer.terminal.detection.fetch_exec import heredoc_scan_sources
from src.computer.terminal.detection.shell_heredoc import (
    heredoc_body_spans, iter_heredoc_bodies,
    mask_heredoc_bodies_for_shell_scan, strip_inert_heredoc_bodies)
from src.computer.terminal.detection.shell_tokens import (
    _shell_tokens_with_spans)

PY_CMD = "python3 <<'EOF'\nimport os; os.system('id')\nEOF\n"
CAT_CMD = "cat <<'EOF'\nhello\nEOF\n"
SECRET = "sk-live-SECRETVALUE"


def test_code_consumer_flags_only_true():
    # Real True masks code bodies; real False keeps them visible.
    assert "os.system" not in strip_inert_heredoc_bodies(
        PY_CMD, mask_code_consumers=True)
    assert "os.system" in strip_inert_heredoc_bodies(
        PY_CMD, mask_code_consumers=False)
    # Garbage flags must not mask code bodies from a scanner.
    for garbage in ("false", "true", 1, [True], {"x": 1}):
        assert "os.system" in strip_inert_heredoc_bodies(
            PY_CMD, mask_code_consumers=garbage), garbage
        assert "os.system" in mask_heredoc_bodies_for_shell_scan(
            PY_CMD, code_consumers=garbage), garbage
    assert "os.system" not in mask_heredoc_bodies_for_shell_scan(
        PY_CMD, code_consumers=True)
    # cat data bodies still mask under the strict reading.
    assert "hello" not in strip_inert_heredoc_bodies(
        CAT_CMD, mask_code_consumers="false")


def test_command_shape_judged():
    for garbage in (None, [CAT_CMD], {"api_key": SECRET}, 42, b"cat"):
        with pytest.raises(ValueError) as exc:
            strip_inert_heredoc_bodies(garbage)
        assert SECRET not in str(exc.value)
        with pytest.raises(ValueError):
            mask_heredoc_bodies_for_shell_scan(garbage, code_consumers=True)
        with pytest.raises(ValueError):
            list(iter_heredoc_bodies(garbage))
        # Spans: garbage reads None (cannot tell), never fake-empty.
        assert heredoc_body_spans(garbage) is None
    # Evil str subclass hooks never run / never mask.
    class Evil(str):
        def __contains__(self, item):
            return True
    with pytest.raises(ValueError):
        strip_inert_heredoc_bodies(Evil(CAT_CMD))
    assert heredoc_body_spans(Evil(CAT_CMD)) is None
    # Legit shapes unchanged.
    assert heredoc_body_spans(CAT_CMD) == [(12, 18)]
    assert list(iter_heredoc_bodies(CAT_CMD)) == [
        ("cat <<'EOF'", "hello\n")]


def test_tokens_start_judged():
    segment = "grep secret file"
    assert _shell_tokens_with_spans(segment, 0)[0][0] == "grep"
    assert _shell_tokens_with_spans(segment, 5)[0][0] == "secret"
    for garbage in (-1, True, 999, [0], "0", 1.5, None):
        assert _shell_tokens_with_spans(segment, garbage) is None, garbage
    for garbage in (None, [segment], {"api_key": SECRET}, 42):
        assert _shell_tokens_with_spans(garbage, 0) is None


def test_scan_sources_flags_judged():
    # floors garbage reads False: no extra raw floor copy forced,
    # and code bodies are not dropped beyond the data copy rules.
    sources = heredoc_scan_sources(PY_CMD, "bash|sh", floors="false")
    assert any("os.system" in s for s in sources)
    floors = heredoc_scan_sources(PY_CMD, "bash|sh", floors=True)
    assert PY_CMD in floors
    for garbage in (None, ["bash"], {"api_key": SECRET}, ""):
        with pytest.raises(ValueError) as exc:
            heredoc_scan_sources(PY_CMD, garbage)
        assert SECRET not in str(exc.value)
    with pytest.raises(ValueError):
        heredoc_scan_sources(["cat"], "bash|sh")


def test_legit_detection_unchanged():
    assert strip_inert_heredoc_bodies("echo hi") == "echo hi"
    assert heredoc_body_spans("echo hi") == []
    assert list(iter_heredoc_bodies("echo hi")) == []
    tokens = _shell_tokens_with_spans("grep -e 'a b' file", 0)
    assert [t[0] for t in tokens] == ["grep", "-e", "a b", "file"]
    assert tokens[2][3] is True  # wholly single-quoted = inert
