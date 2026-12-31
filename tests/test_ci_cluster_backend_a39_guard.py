"""Backend A39 guard: stat-first / uncapped ``read_text()`` bounded.

A32-A38 capped ``read_bytes()`` and bare ``f.read()`` faces; the same
whole-file spelling lived on as ``Path.read_text()`` in JSON manifest /
store / registry readers (no cap at all) and in stat-first faces whose
size check was only a TOCTOU check, not a read bound (fulltext meta,
tray state, integrity registry, app.env, keyformat, supervisor state,
backup manifests). All now read through the new public
``read_bounded_text`` authority at each face's existing cap (default
64MiB where none existed); sync conflicts tail-reads instead of
loading the whole jsonl to keep the last lines. Oversize raises
``StorageWriteError`` (OSError) into existing handlers; strict decode
still raises ``UnicodeDecodeError`` unchanged.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    ROOT / "src" / "common" / "backend_suggest_a.py",
    ROOT / "src" / "common" / "fulltext_search.py",
    ROOT / "src" / "common" / "hyperframes_status.py",
    ROOT / "src" / "common" / "install_manifest.py",
    ROOT / "src" / "mcp_client" / "store.py",
    ROOT / "src" / "integrations" / "activepieces" / "adapter.py",
    ROOT / "src" / "upgrade" / "backups.py",
    ROOT / "src" / "desktop" / "tray_state.py",
    ROOT / "src" / "common" / "integrity_key.py",
    ROOT / "src" / "dual_engine" / "manifest.py",
    ROOT / "src" / "gateway" / "approvals_center.py",
    ROOT / "src" / "security" / "app_env_secrets.py",
    ROOT / "src" / "security" / "jwt_handler.py",
    ROOT / "src" / "upgrade" / "keyformat.py",
    ROOT / "src" / "selfmod" / "service.py",
    ROOT / "src" / "upgrade" / "versioning.py",
    ROOT / "src" / "selfupgrade" / "install.py",
    ROOT / "src" / "selfupgrade" / "manifest.py",
    ROOT / "src" / "sync" / "state.py",
    ROOT / "src" / "workers" / "process_supervisor.py",
]


def _read_text_calls(tree):
    out = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "read_text"):
            continue
        # /proc status is kernel-sized, not a user file.
        if "/proc/" in ast.unparse(node.func.value):
            continue
        out.append(node.lineno)
    return out


def _named_calls(tree, name):
    return sum(
        1 for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == name
    )


def test_no_read_text_left_and_bounded_authority_used():
    bounded = 0
    tail = 0
    for path in FILES:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert _read_text_calls(tree) == [], (
            path.name, _read_text_calls(tree))
        bounded += _named_calls(tree, "read_bounded_text")
        tail += _named_calls(tree, "read_tail_bytes")
    assert bounded >= 24
    assert tail >= 1


def test_read_bounded_text_semantics(tmp_path):
    from src.common.atomic_write import read_bounded_text

    small = tmp_path / "small.txt"
    small.write_text("hello", encoding="utf-8")
    assert read_bounded_text(small, 16) == "hello"

    grown = tmp_path / "grown.txt"
    grown.write_text("x" * 64, encoding="utf-8")
    try:
        read_bounded_text(grown, 16)
    except OSError:
        pass
    else:
        raise AssertionError("oversize read must raise OSError")

    try:
        read_bounded_text(tmp_path / "missing.txt", 16)
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("missing read must raise FileNotFoundError")

    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"\xff\xfe")
    try:
        read_bounded_text(bad, 16)
    except UnicodeDecodeError:
        pass
    else:
        raise AssertionError("strict decode must raise UnicodeDecodeError")
    assert read_bounded_text(bad, 16, errors="replace")

    bom = tmp_path / "bom.txt"
    bom.write_bytes(b"\xef\xbb\xbfhi")
    assert read_bounded_text(bom, 16, encoding="utf-8-sig") == "hi"
