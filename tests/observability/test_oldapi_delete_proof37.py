"""proof37: formal auth surfaces must not be marked deprecated.

Router-level deprecated=True on auth/device_sessions falsely marked
daily formal ops (local-session/me/logout/device) as deletion
candidates. proof43: retain ops migrated to formal /v1/me/session/*,
old /v1/auth faces deleted, deprecated total 0.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FORMAL = [
    ("post", "/v1/auth/local-session"),
    ("get", "/v1/auth/me"),
    ("post", "/v1/auth/logout"),
    ("post", "/v1/auth/device"),
]
RETAIN = [
    ("post", "/v1/me/session/refresh"),
    ("post", "/v1/me/session/lock"),
    ("post", "/v1/me/session/unlock"),
    ("get", "/v1/me/session/idle-lock"),
    ("put", "/v1/me/session/idle-lock/settings"),
]


def _deprecated_ops():
    txt = (ROOT / "openapi.yaml").read_text(encoding="utf-8")
    assert txt.strip(), "openapi.yaml empty (sparse fake-green guard)"
    dep = set()
    for path, body in re.findall(
        r"^  (/v1/\S+):\n(.*?)(?=^  /v1/|\Z)", txt, re.M | re.S
    ):
        for m in re.finditer(
            r"^    (get|post|put|delete|patch):\n(.*?)(?=^    (?:get|post|put|delete|patch):|\Z)",
            body, re.M | re.S,
        ):
            if "deprecated: true" in m.group(2):
                dep.add((m.group(1), path))
    return dep


def test_formal_auth_ops_not_deprecated():
    dep = _deprecated_ops()
    for op in FORMAL:
        assert op not in dep, f"formal op falsely deprecated: {op}"


def test_retain_auth_ops_formal_not_deprecated():
    dep = _deprecated_ops()
    for op in RETAIN:
        assert op not in dep, f"formal session op deprecated: {op}"


def test_deprecated_total_is_0():
    assert len(_deprecated_ops()) == 0
