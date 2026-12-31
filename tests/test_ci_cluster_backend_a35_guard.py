"""Backend A35 guard: remaining unbounded read_bytes faces bounded/streamed.

A32/A33/A34 capped documents/small-file/log-tail whole reads; the same
``Path.read_bytes()`` spelling survived in extractors (stat-checked then
whole-read, TOCTOU), voice wav (25MiB cap existed, read ignored it),
generated-image copy, blob get (declared size in index), queue migration
copy (two whole payloads), signature verify (stat cap then whole read)
and stamped-manifest reads. Census pins zero ``read_bytes()`` calls in
those files; queue copy must stream (file_digest), not materialise.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "src/knowledge/extractors.py",
    "src/voice/stt.py",
    "src/voice/wake.py",
    "src/ai/tools/media_tools.py",
    "src/common/backend_suggest_a.py",
    "src/tasks/_queue_paths.py",
    "src/upgrade/downloader.py",
    "src/selfupgrade/manifest.py",
]


def _calls(tree, attr):
    return [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == attr
    ]


def test_no_unbounded_read_bytes_faces():
    bounded = 0
    for rel in FILES:
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        assert _calls(tree, "read_bytes") == [], rel
        bounded += sum(
            1 for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "read_bounded_bytes"
        )
    # extractors1 + stt1 + wake1 + media1 + blob1 + downloader1 + manifest2
    assert bounded >= 8


def test_queue_copy_streams():
    tree = ast.parse((ROOT / "src/tasks/_queue_paths.py").read_text(encoding="utf-8"))
    assert _calls(tree, "file_digest"), "queue copy must hash-stream the staging file"


def test_bounded_reader_behavior(tmp_path):
    from src.common.atomic_write import read_bounded_bytes

    small = tmp_path / "small.bin"
    small.write_bytes(b"abc")
    assert read_bounded_bytes(small, 3) == b"abc"
    try:
        read_bounded_bytes(small, 2)
    except OSError:
        pass
    else:  # pragma: no cover
        raise AssertionError("oversize read must raise OSError")
