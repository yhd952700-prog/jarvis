"""Guard: hashing a file never whole-reads it into memory.

A18 streamed the documents inventory jobs, but the same
``hashlib.sha256(path.read_bytes())`` shape survived outside
common/documents: startup migration manifest (rglob over a whole
tree), queue file_digest, selfmod rollback payload check, secret
store copy check, restic restore reconciliation, upgrade drill,
release preflight tree fingerprint and frontend baseline check.
A multi-GB restored/migrated file was loaded whole just to hash
it. All eight now stream via ``hashlib.file_digest``.
"""
import ast
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_HASH_CALLS = {"sha256", "sha1", "md5", "sha512", "update"}


def _offenders():
    bad = []
    for base in ("src", "scripts"):
        for path in sorted((ROOT / base).rglob("*.py")):
            rel = path.relative_to(ROOT).as_posix()
            if rel.startswith("scripts/acceptance/"):
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                name = func.attr if isinstance(func, ast.Attribute) else None
                if name not in _HASH_CALLS:
                    continue
                for arg in node.args:
                    for sub in ast.walk(arg):
                        if (isinstance(sub, ast.Call)
                                and isinstance(sub.func, ast.Attribute)
                                and sub.func.attr == "read_bytes"):
                            bad.append(f"{rel}:{node.lineno}")
    return bad


def test_no_whole_read_hashing_in_src_or_scripts():
    assert _offenders() == []


def test_streamed_digests_match_whole_read(tmp_path):
    payload = (b"jarvis-a27-" * 300000) + b"tail"
    target = tmp_path / "big.bin"
    target.write_bytes(payload)
    expected = hashlib.sha256(payload).hexdigest()

    from src.tasks._queue_paths import file_digest
    from src.upgrade.startup_migration import manifest

    assert file_digest(target) == expected
    entry = manifest(tmp_path)["big.bin"]
    assert entry == {"size": len(payload), "sha256": expected}
