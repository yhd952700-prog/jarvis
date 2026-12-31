"""Redteam-check-c guards: confidential-egress residual shapes.

Shadow/homoglyph/separator/camel sensitivity keys and values,
punctuated and numeric-string level marks, local-only vocabulary,
evil container/str subclasses, bytes declarations, and audit-log
secret keys in separator spellings must never read non-sensitive
(or leak into the audit log) and reroute private data to cloud.
Predecessor shapes (deep burial / padding) re-attacked too.
"""
from src.common.router_value import (
    audit_event,
    sensitivity_from_mapping as sfm,
    sensitivity_mark as sm,
)


class _EvilList(list):
    def __iter__(self):  # pragma: no cover - must never run
        raise RuntimeError("evil iter")


class _EvilStr(str):
    pass


class _EvilTuple(tuple):
    pass


def test_shadow_sensitivity_keys_hold_local():
    assert sfm({"s\u0435nsitivity": "confidential"}) is True
    assert sfm({"data-sensitivity": "confidential"}) is True
    assert sfm({"data.sensitivity": "confidential"}) is True
    assert sfm({"dataSensitivity": "confidential"}) is True
    assert sfm({"isSensitive": True}) is True
    assert sfm({"sensitiveData": True}) is True
    assert sfm({"sensitivity": "c\u043enfidential"}) is True


def test_mark_spellings_and_local_vocabulary_hold_local():
    assert sm("confidential!") is True
    assert sm("(confidential)") is True
    assert sfm({"sensitivity_level": "2"}) is True
    assert sm("local-only") is True
    assert sm("no_cloud") is True
    assert sm("高敏感") is True
    assert sm("敏感数据") is True
    assert sm("仅本地") is True
    # Proven non-sensitive spellings stay non-sensitive.
    assert sm("public") is False
    assert sfm({"sensitivity": "low"}) is False
    assert sfm({"sensitivity": "false"}) is False
    assert sfm({"sensitivity": None}) is False


def test_evil_subclasses_and_bytes_hold_local():
    assert sm(_EvilList(["confidential"])) is True
    assert sm(_EvilStr("confidential")) is True
    assert sfm({"sensitivity": _EvilTuple(["confidential"])}) is True
    assert sfm({"x": _EvilList([{"sensitivity": "confidential"}])}) is True
    assert sm(b"confidential") is True
    assert sfm({"sensitivity": b"confidential"}) is True


def test_audit_secret_keys_never_reach_log():
    out = audit_event({
        "api-key": "x", "passwd": "x", "private_key": "x",
        "bearer": "x", "access-key": "x", "pass_word": "x",
        "cookie": "x", "ok": 1,
    })
    assert out == {"ok": 1}


def test_predecessor_shapes_still_hold_local():
    deep = {"sensitivity": "confidential"}
    for _ in range(8):
        deep = {"a": deep}
    assert sfm(deep) is True
    padded = {f"k{i}": i for i in range(300)}
    padded["sensitivity"] = "confidential"
    assert sfm(padded) is True
