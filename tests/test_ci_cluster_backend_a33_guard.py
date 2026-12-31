"""Backend A33: key/cert/manifest/store read_bytes() faces bounded.

A32 bounded the 45 documents jobs; the same whole-read spelling lived
on in 36 small-file faces (keys, certs, manifests, markers, stores,
icons) plus 4 read_bytes()[:n] prefix faces that materialised the
whole file to keep a head slice.  Those now read through
read_bounded_bytes / read_prefix_bytes with each face's own cap
(existing MAX_* constants where they existed), so a tampered or
corrupt giant key/cert/manifest raises OSError into the handlers
that already catch it instead of OOMing first.
"""
import ast
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]

BOUNDED_FILES = [
    "src/common/cert_value.py",
    "src/kernels/audit/chain_key.py",
    "src/kernels/audit/root_of_trust.py",
    "src/kernels/audit/trusted_timestamp.py",
    "src/voice/voiceprint.py",
    "src/backup/auto_backup.py",
    "src/ai/desktop_control/approval_store.py",
    "src/common/packaging_value.py",
    "src/selfupgrade/manifest.py",
    "src/upgrade/manager.py",
    "src/upgrade/keyformat.py",
    "src/upgrade/sources.py",
    "src/security/encryption.py",
    "src/ai/model_config.py",
    "src/desktop/window_icon.py",
    "src/gateway/recovery_handoff.py",
    "src/integrations/hermes/skills_guard.py",
    "src/upgrade/compat.py",
    "src/upgrade/cli.py",
    "src/security/secret_store.py",
    "src/desktop/about.py",
    "src/gateway/system_health.py",
]


def test_small_file_faces_no_whole_read_bytes():
    found, bounded = [], 0
    for rel in BOUNDED_FILES:
        text = (ROOT / rel).read_text(encoding="utf-8", errors="ignore")
        for node in ast.walk(ast.parse(text)):
            if not isinstance(node, ast.Call):
                continue
            if isinstance(node.func, ast.Attribute) and node.func.attr == "read_bytes":
                found.append(f"{rel}:{node.lineno}")
            if isinstance(node.func, ast.Name) and node.func.id in (
                    "read_bounded_bytes", "read_prefix_bytes"):
                bounded += 1
    # Registered exclusions: stamped/source verify faces and
    # encrypt_file take arbitrary-size user files by API contract.
    # manifest.py faces migrated to bounded reads since; only the
    # encrypt_file arbitrary-size face remains.
    assert sorted(f.rsplit(":", 1)[0] for f in found) == [
        "src/security/encryption.py",
    ], found
    assert bounded >= 36, bounded


def test_read_prefix_and_bounded_caps(tmp_path):
    from src.common.atomic_write import read_bounded_bytes, read_prefix_bytes

    ok = tmp_path / "ok.bin"
    ok.write_bytes(b"abcdef")
    assert read_prefix_bytes(ok, 3) == b"abc"
    assert read_prefix_bytes(ok, 64) == b"abcdef"
    assert read_bounded_bytes(ok, 6) == b"abcdef"
    with pytest.raises(OSError):
        read_bounded_bytes(ok, 5)
    with pytest.raises(FileNotFoundError):
        read_prefix_bytes(tmp_path / "missing.bin", 3)
