"""Backend A38 guard: stat-first TOCTOU whole-file reads bounded.

A32-A37 capped documents/small-file/plugin/config reads; the same
stat-check-then-unbounded-read spelling lived on in the video
subtitle tmp file, account-backup/data-portability export collectors,
gateway file search/read/save, log scrubbing, MSG ole streams and
tar upload scanning (declared size checked, stream read unbounded),
plus two no-cap faces: /proc stat and identity rollback backup.
All now read through ``read_bounded_bytes`` at each face's existing
cap (stream faces read cap+1 and judge), oversize raising
``StorageWriteError`` (OSError) into existing error handling.
Census pins zero bare ``.read()``/``read_bytes()`` in the nine files
(cv2 ``cap.read()`` frame grabs excepted).
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    ROOT / "plugins" / "video" / "video_plugin.py",
    ROOT / "src" / "gateway" / "account_backup.py",
    ROOT / "src" / "gateway" / "data_portability.py",
    ROOT / "src" / "gateway" / "files.py",
    ROOT / "src" / "logging_config.py",
    ROOT / "src" / "knowledge" / "extractors.py",
    ROOT / "src" / "security" / "upload_scan.py",
    ROOT / "src" / "dual_engine" / "supervisor.py",
    ROOT / "src" / "workbench" / "agent_identity.py",
]


def _bare_reads(tree):
    out = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("read", "read_bytes", "read_text")
                and not node.args):
            continue
        recv = node.func.value
        if isinstance(recv, ast.Name) and recv.id == "cap":
            continue  # cv2 VideoCapture frame grab, not a file read
        out.append(node.lineno)
    return out


def _named_calls(tree, name):
    return sum(
        1 for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == name
    )


def test_no_bare_read_left_and_bounded_authority_used():
    bounded = 0
    for path in FILES:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert _bare_reads(tree) == [], (path.name, _bare_reads(tree))
        bounded += _named_calls(tree, "read_bounded_bytes")
    # video 1 + account_backup 4 + data_portability 1 + files 3
    # + logging 1 + extractors 1 + agent_identity 1
    assert bounded >= 12


def test_bounded_reader_refuses_grown_file_and_reads_small(tmp_path):
    from src.common.atomic_write import read_bounded_bytes

    small = tmp_path / "small.bin"
    small.write_bytes(b"hello")
    assert read_bounded_bytes(small, 16) == b"hello"
    grown = tmp_path / "grown.bin"
    grown.write_bytes(b"x" * 64)
    try:
        read_bounded_bytes(grown, 16)
    except OSError:
        pass
    else:
        raise AssertionError("oversize read must raise OSError")
