"""Backend A34: remaining whole-read faces bounded + log tail read.

A32/A33 bounded documents jobs and small key/cert/store faces; the
same whole-read spelling lived on in archive/avatar/bundle faces
whose caps were checked only after (avatar) or before via stat with
a TOCTOU gap (archive/bundle/runs), plus the gateway log tail that
materialised the whole log to keep 80 lines.  Those now read through
read_bounded_bytes with each face's existing cap, and the log tail
through the new read_tail_bytes single authority.
"""
import ast
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]

BOUNDED_FILES = [
    "src/gateway/account_backup.py",
    "src/backup/backup_manager.py",
    "src/cli/backup_commands.py",
    "src/gateway/cloud_backup.py",
    "src/data_retention.py",
    "src/observability/death_report.py",
    "src/gateway/auth.py",
    "src/security/jwt_handler.py",
    "src/desktop/gateway_failure.py",
]


def test_remaining_faces_no_whole_read_bytes():
    found, bounded = [], 0
    for rel in BOUNDED_FILES:
        text = (ROOT / rel).read_text(encoding="utf-8", errors="ignore")
        for node in ast.walk(ast.parse(text)):
            if not isinstance(node, ast.Call):
                continue
            if isinstance(node.func, ast.Attribute) and node.func.attr == "read_bytes":
                found.append(f"{rel}:{node.lineno}")
            if isinstance(node.func, ast.Name) and node.func.id in (
                    "read_bounded_bytes", "read_prefix_bytes",
                    "read_tail_bytes"):
                bounded += 1
    assert found == [], found
    assert bounded >= 15, bounded


def test_read_tail_bytes(tmp_path):
    from src.common.atomic_write import read_tail_bytes

    log = tmp_path / "gw.log"
    log.write_bytes(b"a" * 100 + b"\nlast line\n")
    assert read_tail_bytes(log, 10) == b"last line\n"[-10:]
    assert read_tail_bytes(log, 100000) == log.read_bytes()
    empty = tmp_path / "empty.log"
    empty.write_bytes(b"")
    assert read_tail_bytes(empty, 10) == b""
    with pytest.raises(FileNotFoundError):
        read_tail_bytes(tmp_path / "missing.log", 10)
