"""ci-check-a21: evil-subclass faces outside src/common.

Probe of public Any/object/unannotated faces in src/* outside
common (744 modules): isinstance/str()/eq-before-exact-type let
evil str/list/dict/int subclasses crash security/gateway/office/
workbench/tasks/ai judgement faces. Exact-type first, fail-closed;
benign exact values unchanged. Store/path/label-identity faces are
excluded by design (duck-typed collaborators, not judgement).
"""
import pytest


def _boom(*args, **kwargs):
    raise RuntimeError("evil")


class EvilStr(str):
    __eq__ = __bool__ = __len__ = __hash__ = _boom
    strip = lower = upper = split = replace = _boom
    startswith = endswith = join = encode = _boom

    def __iter__(self):
        raise RuntimeError("evil")


class EvilList(list):
    __eq__ = __bool__ = __len__ = __contains__ = __getitem__ = _boom

    def __iter__(self):
        raise RuntimeError("evil")


class EvilDict(dict):
    __eq__ = __bool__ = __len__ = __contains__ = __getitem__ = _boom
    get = keys = values = items = _boom

    def __iter__(self):
        raise RuntimeError("evil")


class EvilInt(int):
    __eq__ = __bool__ = __hash__ = _boom
    __lt__ = __le__ = __gt__ = __ge__ = _boom


def test_evil_faces_outside_common_fail_closed():
    from src.ai.correction_rules import (CorrectionRuleError,
                                        correction_rules_block,
                                        normalise_scope)
    from src.ai.host_command.allowlist import validate_allowlist_entry
    from src.ai.llm_support import task_output_facts
    from src.common.open_value import judged_text
    from src.common.show_value import (display_text, mapping_or_empty,
                                       redacted_payload, trace_id_text)
    from src.gateway.display import (contains_exception_leak,
                                     is_public_5xx_detail_safe,
                                     status_label, user_facing_detail)
    from src.gateway.idempotency import (redact_secret_fields,
                                         request_fingerprint)
    from src.gateway.skill_draft_auto import (evidence_fingerprints,
                                              evidence_shingles)
    from src.gateway.skill_manifest import (SkillManifestError,
                                            normalize_permission_manifest)
    from src.permission_center.store import (args_fingerprint,
                                             target_summary)
    from src.security.phishing import _url_facts
    from src.security.platform20 import (fetch_decision,
                                         intrusion_detection, parse_robots,
                                         sandbox_policy_check)
    from src.tasks.routines import e6_of, resolve_agent_bot_id
    from src.tasks.teach import is_redaction, validate_event
    from src.workbench.advanced_config import (collaboration_allowed,
                                               notification_allowed,
                                               validate_advanced_config)

    assert _url_facts(EvilStr("https://example.com"), ())[0]["is_str"] is False
    assert sandbox_policy_check(EvilDict(), {})["allowed"] is False
    assert sandbox_policy_check(
        {"network": "deny", "timeout_seconds": EvilInt(60),
         "memory_mb": 128}, {})["allowed"] is False
    assert parse_robots(EvilStr("User-agent: *"), "JarvisBot") == {
        "disallow": [], "crawl_delay": None}
    assert fetch_decision(EvilStr("https://example.com"), "")["allowed"] is False
    assert intrusion_detection(EvilList(), space_id="s") == []
    assert intrusion_detection(
        [{"space_id": "s", "status": EvilInt(404)}], space_id="s") == []
    assert isinstance(request_fingerprint("GET", "/x", EvilList()), str)
    assert redact_secret_fields(EvilDict()) is not None
    assert redact_secret_fields({"token": EvilStr("abc")})["token"] != "abc"
    with pytest.raises(SkillManifestError):
        normalize_permission_manifest(EvilStr("x"))
    with pytest.raises(SkillManifestError):
        normalize_permission_manifest({"actions": EvilList()})
    assert evidence_fingerprints(EvilList()) == []
    assert evidence_shingles([EvilStr("hello world evidence")]) == []
    assert isinstance(args_fingerprint(EvilDict()), str)
    assert target_summary(EvilDict()) == ""
    assert is_redaction(EvilDict()) is False
    with pytest.raises(Exception):
        validate_event(EvilDict())
    assert collaboration_allowed(EvilDict(), "peer", same_space=True) is False
    assert notification_allowed(EvilDict(), "completed") is True
    with pytest.raises(Exception):
        validate_advanced_config(EvilDict())
    assert status_label(EvilStr("healthy")) == "未知状态"
    assert is_public_5xx_detail_safe(EvilStr("ok")) is False
    assert contains_exception_leak(EvilStr("ok")) is False
    assert user_facing_detail(EvilStr("ok")) is not None
    assert judged_text(EvilStr("x")) == ""
    assert display_text(EvilStr("x")) == ""
    assert mapping_or_empty(EvilDict()) == {}
    assert trace_id_text(EvilStr("abc")) == ""
    assert redacted_payload(EvilDict()) == "<EvilDict>"
    assert e6_of(EvilDict()) == {}
    assert resolve_agent_bot_id(EvilStr("bot"), "owner") == ""
    assert validate_allowlist_entry(EvilDict())[0] is None
    assert task_output_facts(EvilInt(1)) == (False, [])
    with pytest.raises(CorrectionRuleError):
        normalise_scope(EvilStr("bot"))
    assert correction_rules_block(EvilDict()) == ""


def test_benign_exact_values_unchanged():
    from src.gateway.display import status_label, user_facing_detail
    from src.gateway.idempotency import (redact_secret_fields,
                                         request_fingerprint)
    from src.gateway.skill_draft_auto import evidence_fingerprints
    from src.permission_center.store import target_summary
    from src.security.platform20 import (fetch_decision, parse_robots,
                                         sandbox_policy_check)
    from src.tasks.teach import validate_event
    from src.workbench.advanced_config import collaboration_allowed

    assert sandbox_policy_check(
        {"network": "deny", "timeout_seconds": 60, "memory_mb": 128},
        {"network": False}) == {"allowed": True, "reasons": []}
    assert parse_robots("User-agent: *\nDisallow: /x\n", "JarvisBot") == {
        "disallow": ["/x"], "crawl_delay": None}
    assert fetch_decision("http://127.0.0.1/a", "")["reason"] == "private_host"
    assert request_fingerprint("GET", "/x", {"a": 1}) == \
        request_fingerprint("GET", "/x", {"a": 1})
    assert redact_secret_fields({"a": [1]}) == {"a": [1]}
    assert len(evidence_fingerprints(["hello world evidence text"])) == 1
    assert "path=/x" in target_summary({"token": "abc", "path": "/x"})
    assert "abc" not in target_summary({"token": "abc", "path": "/x"})
    event = validate_event(
        {"kind": "key_text", "params": {"text": "hi"}, "ts": 1})
    assert event["params"]["text"]["redacted"] is True
    assert collaboration_allowed({}, "peer", same_space=True) is True
    assert status_label("healthy") == "正常"
    assert user_facing_detail({"message": "ok"}) == {"message": "ok"}
