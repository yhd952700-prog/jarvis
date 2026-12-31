"""Backend A29: remaining bare .read() whole-file faces bounded.

A16/A17 capped network bodies, A19/A20 document jobs, A27/A28 line
reads.  The bare ``handle.read()`` spelling survived outside
common/documents: plugin source, skill manifest, RoT/TSA/key PEMs,
identity registry, desktop/startup/audit log tails, artifact verify
hashing.  Every remaining bare read in src/ (outside dual_engine and
common) is allowlisted below with its bound; a new one fails here.
Census shrunk 2026-12-31: the other faces migrated to bounded
reads, so their allowlist entries are deleted, not kept as slack.
"""
import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

# file -> (count, bound)
ALLOW = {
    "src/upgrade/startup_probe.py": (2, "_LogCapture tail-seek bounded + its API"),
    "src/computer/backends/browser.py": (1, "browser session API, not a file"),
    "src/ai/deep_research.py": (1, "browser session API, not a file"),
}


def test_no_unbounded_bare_read_outside_allowlist():
    found = {}
    for path in sorted((ROOT / "src").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(("src/dual_engine/", "src/common/")):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "read"
                    and not node.args and not node.keywords):
                found[rel] = found.get(rel, 0) + 1
    assert found == {k: v[0] for k, v in ALLOW.items()}, found


def test_plugin_source_cap(tmp_path):
    from src.gateway.plugin_migration import _read_plugin_source, inventory
    big = tmp_path / "big_plugin.py"
    big.write_text("x = 1\n" + "# pad\n" * (2 * 1024 * 1024))
    try:
        _read_plugin_source(str(big))
        raise AssertionError("oversized plugin source accepted")
    except ValueError:
        pass
    plug = tmp_path / "plugins" / "big"
    plug.mkdir(parents=True)
    (plug / "big_plugin.py").write_text(big.read_text())
    rows = inventory(str(tmp_path / "plugins"))
    assert rows[0]["status"] == "blocked_unparseable"


def test_desktop_log_tail_cap(tmp_path):
    from src.desktop.service import _read_log_since
    log = tmp_path / "gw.log"
    log.write_bytes(b"x" * (5 * 1024 * 1024) + b"SHUTDOWN-MARKER\n")
    text = _read_log_since(log, 0)
    assert "SHUTDOWN-MARKER" in text
    assert len(text) <= 4 * 1024 * 1024 + 64


def test_rot_key_cap(tmp_path):
    from src.kernels.audit.root_of_trust import load_rot_private_key
    key = tmp_path / "k.pem"
    key.write_bytes(b"x" * (1024 * 1024 + 1))
    try:
        load_rot_private_key(str(key))
        raise AssertionError("oversized RoT key accepted")
    except ValueError:
        pass


def test_verify_artifact_streamed(tmp_path):
    from src.ai.tools_local import _verify_written_artifact
    f = tmp_path / "a.txt"
    f.write_text("hello\n")
    assert _verify_written_artifact(str(f), "hello\n")["ok"] is True
    f.write_bytes(b"y" * (3 * 1024 * 1024))
    assert _verify_written_artifact(str(f), "hello\n")["ok"] is False
