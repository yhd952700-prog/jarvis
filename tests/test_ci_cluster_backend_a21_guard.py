"""Backend A21 guard: backup archives bounded before whole read/decompress.

Restore already capped the archive file and its decompressed payload
at 2 GiB, but verify_backup, the CLI metadata listing, the CLI restore
payload reader, the sealed-archive opener and the on-disk sealer all
read and gzip-decompressed archives unbounded -- one gzip bomb in the
backup dir would blow up memory on a plain ``backup list``.  Now one
authority (``MAX_ARCHIVE_BYTES`` + ``bounded_gzip_decompress`` in
backup_manager, multi-member aware) caps every face; the sealed
``.lhbak`` file cap accounts for base64's 4/3 expansion.
"""
import ast
import gzip
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BM = ROOT / "src" / "backup" / "backup_manager.py"
CLI = ROOT / "src" / "cli" / "backup_commands.py"


def _helper():
    tree = ast.parse(BM.read_text(encoding="utf-8"))
    nodes = [n for n in tree.body
             if (isinstance(n, ast.Assign)
                 and getattr(n.targets[0], "id", "") == "MAX_ARCHIVE_BYTES")
             or (isinstance(n, ast.FunctionDef)
                 and n.name == "bounded_gzip_decompress")]
    assert len(nodes) == 2
    ns = {}
    module = ast.fix_missing_locations(ast.Module(
        body=[ast.Import(names=[ast.alias(name="zlib")])] + nodes,
        type_ignores=[]))
    exec(compile(module, "backup_manager", "exec"), ns)  # noqa: S102
    return ns


def test_bounded_gzip_decompress_behavior():
    ns = _helper()
    assert ns["MAX_ARCHIVE_BYTES"] == 2 * 1024**3
    f = ns["bounded_gzip_decompress"]
    assert f(gzip.compress(b"hello")) == b"hello"
    assert f(gzip.compress(b"a") + gzip.compress(b"b")) == b"ab"
    assert f(gzip.compress(b"")) == b""
    bomb = gzip.compress(b"\0" * 100_000)
    try:
        f(bomb, limit=1000)
    except ValueError as exc:
        assert "too large" in str(exc)
    else:
        raise AssertionError("gzip bomb not refused")
    for bad in (gzip.compress(b"x" * 10)[:12], b"not gzip"):
        try:
            f(bad)
        except Exception:
            pass
        else:
            raise AssertionError("corrupt stream accepted")


def test_every_archive_face_capped():
    bm = BM.read_text(encoding="utf-8")
    cli = CLI.read_text(encoding="utf-8")
    assert "gzip.decompress(" not in bm
    assert "gzip.decompress(" not in cli
    # verify + restore both go through the bounded helper
    assert bm.count("bounded_gzip_decompress(raw)") == 2
    assert "filepath.stat().st_size > MAX_ARCHIVE_BYTES" in bm
    # CLI: metadata listing, payload reader, sealer, sealed opener
    assert cli.count("_bounded_gzip_decompress(") == 2
    assert "_MAX_SEALED_BYTES = _MAX_ARCHIVE_BYTES * 4 // 3" in cli
    assert cli.count("st_size > _MAX_ARCHIVE_BYTES") == 2
    assert cli.count("st_size > _MAX_SEALED_BYTES") == 1
    assert "st_size > cap" in cli
