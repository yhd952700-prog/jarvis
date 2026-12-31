"""Backend A37 guard: plugin/config whole-file reads bounded.

A32-A36 capped documents and small-file ``read_bytes()`` faces; the
same whole-read spelling lived on as bare ``f.read()`` in the base64
plugin's ``file_to_base64`` and the pdf plugin's basic extract/info
fallbacks (no cap at all), and as stat-first TOCTOU reads in
``config_manager`` (.env + configs/*, 1MiB stat check then unbounded
read). All five faces now read through ``read_bounded_bytes`` (config
at its existing 1MiB cap, plugins at the 64MiB authority default);
oversize raises ``StorageWriteError`` (OSError) into each face's
existing error handling. Census pins zero bare ``.read()`` calls in
the three files.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    ROOT / "plugins" / "base64" / "base64_plugin.py",
    ROOT / "plugins" / "pdf" / "pdf_plugin.py",
    ROOT / "src" / "config_manager.py",
]


def _calls(tree, attr):
    return [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == attr
    ]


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
        assert _calls(tree, "read") == [], path.name
        bounded += _named_calls(tree, "read_bounded_bytes")
    # base64 1 + pdf 2 + config 2
    assert bounded >= 5
    pdf = ast.parse(FILES[1].read_text(encoding="utf-8"))
    assert _named_calls(pdf, "read_prefix_bytes") >= 1


def test_bounded_reader_refuses_oversize_and_reads_small(tmp_path):
    from src.common.atomic_write import read_bounded_bytes

    small = tmp_path / "small.bin"
    small.write_bytes(b"hello")
    assert read_bounded_bytes(small, 16) == b"hello"
    big = tmp_path / "big.bin"
    big.write_bytes(b"x" * 64)
    try:
        read_bounded_bytes(big, 16)
    except OSError:
        pass
    else:
        raise AssertionError("oversize read must raise OSError")
