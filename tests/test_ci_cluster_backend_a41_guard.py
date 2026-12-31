"""Backend A41 guard: seek-then-bare-read tail faces bounded.

A32-A40 capped whole-file reads (``read_bytes``/``read_text``/bare
``read()``) and stat-first TOCTOU faces. The same TOCTOU spelling
lived on in tail readers that seek to ``size - cap`` and then call
bare ``read()``: the seek bounds where reading starts, not how much
is read -- a log still being appended (or swapped) between the
seek-end size probe and the read loads unbounded past the cap.
Faces: desktop shutdown-log tail (4MiB), audit failure-alert
truncate + alert tail (cap/2, 4MiB), death-report log tail
(LOG_TAIL_MAX_BYTES), selfmod sandbox output tail (max_bytes),
selfupgrade journal chain-head tail (64KiB), startup-probe child
log capture (1MiB). All now pass the cap to ``read(cap)`` itself,
the shape bootstrap_log/atomic_write/diagnostics_value already had.

Registered bare-``read()`` exclusions (not file tails): http_client
caller-stream contract, browser/deep-research session reads,
restricted-python stdin, startup-probe StringIO capture.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATCHED = {
    "src/desktop/service.py": "handle.read(4 * 1024 * 1024)",
    "src/kernels/audit/__init__.py": "fh.read(_AUDIT_FAILURE_ALERT_MAX_BYTES // 2)",
    "src/observability/death_report.py": "fh.read(LOG_TAIL_MAX_BYTES)",
    "src/selfmod/sandbox.py": "handle.read(max_bytes)",
    "src/selfupgrade/state.py": "handle.read(65536)",
    "src/upgrade/startup_probe.py": "handle.read(1024 * 1024)",
}
ALLOWLIST = {
    "src/ai/deep_research.py": 1,
    "src/common/http_client.py": 5,
    "src/computer/backends/browser.py": 1,
    "src/plugins/sandbox/backends/restricted_python_backend.py": 1,
    "src/upgrade/startup_probe.py": 2,
}


def _bare_reads(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return sum(
        1 for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "read"
        and not node.args and not node.keywords
    )


def test_patched_faces_read_with_cap():
    for rel, form in PATCHED.items():
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert form in text, rel
    audit = (ROOT / "src/kernels/audit/__init__.py").read_text(encoding="utf-8")
    assert "fh.read(4 * 1024 * 1024)" in audit


def test_bare_read_census_only_registered():
    found = {}
    for path in (ROOT / "src").rglob("*.py"):
        count = _bare_reads(path)
        if count:
            found[path.relative_to(ROOT).as_posix()] = count
    for rel, count in found.items():
        assert rel in ALLOWLIST, f"unregistered bare read(): {rel} x{count}"
        assert count == ALLOWLIST[rel], f"{rel}: {count} != {ALLOWLIST[rel]}"
    for rel, count in ALLOWLIST.items():
        if (ROOT / rel).exists():
            assert found.get(rel, 0) == count, rel
