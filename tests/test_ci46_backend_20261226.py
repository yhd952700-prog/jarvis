"""ci46-backend guards (CI 52523434464).

Root causes: (1) 4/104 egress entries' prose was judged secret
(telegram.me / www.telegram.me / telegram.dog trigger naming the
owner module beside the host, api.x.com fields naming a user id
beside an Authorization label), so importing the registry raised
and collection cascaded across shards/build/WCAG/Guardrails.
Wording changed, validator not weakened.  The ci44 guard imports
the registry, so a wording/judgement regression surfaces only as
a collection error naming no entry -- and entry-adding batches
that never run it merge green.  This guard therefore parses the
registry source with ``ast`` and judges every constant field
through ``registry_value`` alone, naming host and field, so it
runs (and pinpoints) even when the registry cannot import.
(2) Guardrails Extended: redaction's PII vocabulary carries the
bare token ``policy`` (insurance), so audit details
``policy_decision=deny/allow`` and ``policy_enforced=False``
were masked to "[redacted]" and verify_audit_truthfulness
failed 4 checks.  Only exact typed verdict facts keep; garbage
under the same keys and policy_id/policy_number still mask.
"""
import ast
from pathlib import Path

from src.common.audit_value import export_redact_or_none
from src.common.registry_value import (
    egress_personal_data_or_none,
    egress_text_or_none,
)

_REPO = Path(__file__).resolve().parent.parent
_EGRESS_SRC = _REPO / "src" / "security" / "egress_registry.py"


def _egress_entries():
    tree = ast.parse(_EGRESS_SRC.read_text(encoding="utf-8"))
    entries = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        for key, value in zip(node.keys, node.values):
            if isinstance(key, ast.Constant) \
                    and isinstance(key.value, str) \
                    and isinstance(value, ast.Call) \
                    and getattr(value.func, "id", None) \
                    == "EgressEntry":
                entries.append((key.value, value))
    return entries


def test_every_egress_entry_field_judges_clean():
    entries = _egress_entries()
    hosts = [host for host, _node in entries]
    assert len(entries) >= 104
    assert len(hosts) == len(set(hosts)), "duplicate egress host"
    bad = []
    for host, node in entries:
        kwargs = {kw.arg: kw.value for kw in node.keywords}
        for name in ("feature", "trigger", "fields",
                     "default_state"):
            value = kwargs.get(name)
            assert isinstance(value, ast.Constant), (host, name)
            if egress_text_or_none(value.value) is None:
                bad.append((host, name, value.value))
        personal = kwargs.get("personal_data")
        assert isinstance(personal, ast.Constant), host
        if egress_personal_data_or_none(personal.value) is None:
            bad.append((host, "personal_data", personal.value))
    assert bad == []


def test_ci46_egress_wording_not_secret_shaped():
    entries = dict(_egress_entries())
    for host in ("telegram.me", "www.telegram.me",
                 "telegram.dog", "api.x.com"):
        assert host in entries
    # The old spellings still refuse: validator not weakened.
    assert egress_text_or_none(
        "owner_value 剥离 telegram.me/ 前缀识别发送者，"
        "本进程不请求") is None


def test_policy_verdict_facts_keep_in_audit_details():
    cleaned = export_redact_or_none({
        "policy_decision": "deny",
        "policy_enforced": False,
        "policy_rule": "default_deny",
        "policy_traceability": ["default_deny"],
        "policy_unapplied_deny_rules": [],
        "policy_unresolved_operands": ["scope"],
    })
    assert cleaned == {
        "policy_decision": "deny",
        "policy_enforced": False,
        "policy_rule": "default_deny",
        "policy_traceability": ["default_deny"],
        "policy_unapplied_deny_rules": [],
        "policy_unresolved_operands": ["scope"],
    }
    allowed = export_redact_or_none(
        {"policy_decision": "allow", "policy_enforced": True})
    assert allowed == {"policy_decision": "allow",
                       "policy_enforced": True}


def test_policy_garbage_and_insurance_keys_still_mask():
    cleaned = export_redact_or_none({
        "policy_decision": "deny because secret-value-123456",
        "policy_enforced": "false",
        "policy_rule": "Default Deny!",
        "policy_traceability": ["ok_rule", "Bad Rule"],
        "policy_id": "123456789",
        "policy_number": "123456789",
        "policy": "123456789",
    })
    assert set(cleaned.values()) == {"[redacted]"}


def test_session_token_label_secret_refused():
    # Latent integration red found while verifying ci46:
    # ``session_token <value>`` rode policy text verbatim
    # (underscore label never joined in session_value).
    from src.common.policy_value import text_or_empty
    from src.common.session_value import secret_shaped_text

    for bad in ("session_token abcdefghij",
                # ci47: the spaced joined label requires a
                # credential-shaped value; a plain prose word
                # after it (``auth token expired``) is a status
                # phrase, and judging it secret made the
                # AUTH_TOKEN_* error definitions invalid.
                "session token abcdefghij1234",
                "auth_token abcdefghij",
                "auth token abcdefghij1234"):
        assert secret_shaped_text(bad), bad
        assert text_or_empty(bad) == "", bad
    for keep in ("password manager", "token count is 3",
                 "bank account explained", "hello world",
                 "auth token expired", "auth token invalid",
                 "session token expired", "auth token count"):
        assert not secret_shaped_text(keep), keep
