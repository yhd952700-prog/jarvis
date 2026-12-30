"""repay4-next40: blueprint traceability must not point at deleted modules.

src/identity/ and src/security/audit_policy.py were truly deleted, but
blueprint-traceability.yaml still listed them as the code location for
REQ-Identity-112 / REQ-Audit-112.  Live authorities are
src/kernels/identity/ and src/kernels/audit/.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELETED = ("src/identity/", "src/security/audit_policy.py")


def _quoted_src_paths():
    text = (ROOT / "blueprint-traceability.yaml").read_text(encoding="utf-8")
    return sorted(set(re.findall(r'"(src/[^"]+)"', text)))


def test_blueprint_code_paths_exist():
    dead = [p for p in _quoted_src_paths() if not (ROOT / p).exists()]
    assert dead == [], f"blueprint points at deleted paths: {dead}"


def test_blueprint_does_not_promise_deleted_modules():
    paths = _quoted_src_paths()
    offenders = [p for p in paths if p in DELETED]
    assert offenders == [], f"deleted modules still promised: {offenders}"
