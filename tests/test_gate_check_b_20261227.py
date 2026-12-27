"""gate-check-b 20261227 guards: dual-engine sidecar gate residual.

Front batch judged takeover/selfupgrade gates; this batch probes the
Python sidecar gate (src/dual_engine/gate.py): garbage enforce_space
must not disable Space checks, container identities/operations must
not be str()-read as valid, garbage registries must deny not crash,
secret scan must survive cyclic/deep payloads without repr-riding
keys, audit events must not carry container/secret shapes, and the
second-truth source scan must fail closed on unreadable input.
"""
from __future__ import annotations

import pytest

from src.dual_engine.gate import (
    GateContext, SidecarCall, assert_sidecar_no_second_truth,
    evaluate_sidecar_call, find_plaintext_secret, governance_audit_event,
    scan_sidecar_source, sensitive_category_in)

SECRET = "sk-" + "A" * 20
CTX = GateContext("co1", "sp1", "bot1", "hughes")
SC = {"sp1": "co1"}
BS = {"bot1": "sp1"}


def call(**kw):
    kw.setdefault("operation", "read_file")
    return SidecarCall(**kw)


def ev(ctx=CTX, c=None, **kw):
    kw.setdefault("space_company", SC)
    kw.setdefault("bot_space", BS)
    return evaluate_sidecar_call(ctx, c or call(), **kw)


def test_garbage_enforce_space_never_disables_space_layer():
    ctx = GateContext("co1", None, "bot1", "hughes")
    for garbage in (0, "", None, [], "false", 1, {}, object()):
        d = ev(ctx, enforce_space=garbage)
        assert d.status == "denied" and d.reason_code == "missing_identity", garbage
    # explicit False is the only deferred-layer switch (Hughes ruling)
    assert ev(ctx, enforce_space=False).allowed
    assert ev().allowed


def test_container_identity_operation_category_denied_not_repr_read():
    for field, bad in (("company_id", {"api_key": SECRET}),
                       ("space_id", ["sp1"]), ("bot_id", True),
                       ("actor", 123), ("actor", "a\nb")):
        ctx = GateContext(**{**CTX.__dict__, field: bad})
        d = ev(ctx)
        assert d.status == "denied" and d.reason_code == "missing_identity", field
        assert SECRET not in d.detail
    d = ev(c=call(operation={"x": SECRET}))
    assert d.status == "denied" and d.reason_code == "missing_operation"
    d = ev(c=call(category={"note": "publish"}))
    assert d.status == "denied" and not d.allowed
    # wrong-typed context/call deny, never crash
    for ctx, c in ((None, call()), (CTX, None), ("x", call()), (CTX, "x")):
        d = evaluate_sidecar_call(ctx, c)
        assert d.status == "denied" and not d.executed


def test_garbage_registries_deny_without_crash_or_repr():
    for reg in ([], "x", 42, {"sp1": {"api_key": SECRET}}, {"sp1": None}):
        d = ev(space_company=reg)
        assert d.status == "denied" and SECRET not in d.detail, reg
    for reg in ([], "x", {"bot1": ["sp1"]}):
        d = ev(bot_space=reg)
        assert d.status == "denied", reg
    # unknown ids keep their codes, detail never echoes the raw id shape
    d = ev(GateContext("co1", "nope", "bot1", "h"))
    assert d.reason_code == "unknown_space"


def test_secret_scan_cyclic_deep_and_garbage_keys():
    cyc = {}
    cyc["self"] = cyc
    assert find_plaintext_secret(cyc) is not None
    assert ev(c=call(payload=cyc)).reason_code == "plaintext_secret"
    deep = {}
    cur = deep
    for _ in range(500):
        cur["a"] = {}
        cur = cur["a"]
    assert find_plaintext_secret(deep) is not None
    hit = find_plaintext_secret({("api_key", SECRET): "x"})
    assert hit is not None and SECRET not in hit
    # numeric secret-named values are plaintext too (0 is not False here)
    assert find_plaintext_secret({"token": 0}) is not None
    assert find_plaintext_secret({"password": 123456}) is not None
    assert find_plaintext_secret({"api_key": ""}) is None
    assert find_plaintext_secret({"api_key": False}) is None
    assert find_plaintext_secret({"vault_ref": "vault://model/deepseek"}) is None


def test_audit_event_and_sensitive_scan_never_ride_containers():
    ctx = GateContext({"api_key": SECRET}, ["sp1"], True, 123)
    c = SidecarCall(operation={"k": SECRET}, category=["publish"])
    event = governance_audit_event(ctx, c, ev())
    assert SECRET not in str(event)
    assert event["executed"] is False and event["ledger_owner"] == "python"
    for key in ("company_id", "space_id", "bot_id", "actor",
                "operation", "category"):
        assert isinstance(event[key], str), key
    # dict/container text is not repr-scanned for sensitive tokens
    assert sensitive_category_in({"x": "publish"}) is None
    assert sensitive_category_in([{"k": SECRET}]) is None
    assert sensitive_category_in("publish_post") == "publish"


def test_second_truth_scan_fails_closed_on_garbage(tmp_path):
    for garbage in (None, 123, b"import 'sqlite3'", ["sqlite3"]):
        assert scan_sidecar_source(garbage), garbage
    assert scan_sidecar_source("export const x=1") == []
    with pytest.raises(ValueError):
        assert_sidecar_no_second_truth("m.ts")  # bare string is not a path list
    with pytest.raises(ValueError):
        assert_sidecar_no_second_truth([{"path": SECRET}])
    p = tmp_path / "m.ts"
    p.write_text("export const x=1")
    assert_sidecar_no_second_truth([p])
